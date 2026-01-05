import os
import json
import time
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import subprocess
import signal
import psutil

from .job import Job, JobStatus, RetryPolicy
from .state_manager import StateManager
from .resource_manager import ResourceManager
from .utils import get_logger

logger = get_logger(__name__)

class ScheduleDecision:
    def __init__(self, job_id: str, reason: str, scheduled_at: datetime):
        self.job_id = job_id
        self.reason = reason
        self.scheduled_at = scheduled_at

    def to_dict(self):
        return {
            "job_id": self.job_id,
            "reason": self.reason,
            "scheduled_at": self.scheduled_at.isoformat()
        }

class Scheduler:
    def __init__(self, state_dir: str = "./state"):
        self.state_manager = StateManager(state_dir)
        self.resource_manager = ResourceManager()
        self.jobs: Dict[str, Job] = {}
        self.running_jobs: Dict[str, subprocess.Popen] = {}
        self.logger = logger

    def submit_job(self, job: Job):
        """Submit a new job to the scheduler."""
        if job.id in self.jobs:
            raise ValueError(f"Job {job.id} already exists")
        
        self.jobs[job.id] = job
        self.state_manager.save_job(job)
        self.logger.info(f"Submitted job {job.id}")

    def plan(self) -> List[ScheduleDecision]:
        """Generate a deterministic execution plan."""
        decisions = []
        now = datetime.now(timezone.utc)

        # Sort jobs deterministically by ID for consistent scheduling
        sorted_job_ids = sorted(self.jobs.keys())
        
        for job_id in sorted_job_ids:
            job = self.jobs[job_id]
            
            if job.status != JobStatus.PENDING:
                continue
                
            # Check if job is due to run (periodic or one-time)
            if not self._is_job_due(job, now):
                continue

            # Check resource availability
            if not self.resource_manager.can_schedule(job):
                continue

            decisions.append(ScheduleDecision(
                job_id=job.id,
                reason=f"Resource available and job due",
                scheduled_at=now
            ))

        return decisions

    def _is_job_due(self, job: Job, now: datetime) -> bool:
        """Check if a job is due to run."""
        if not job.schedule:
            # One-time job
            return job.status == JobStatus.PENDING
        
        # Periodic job - check cron-like schedule
        # Simplified: for now, just check if it's time to run based on last_run
        if job.last_run:
            # Simple periodic logic (every N seconds)
            interval = job.schedule.get('interval_seconds', 3600)  # Default 1 hour
            return (now - job.last_run).total_seconds() >= interval
        else:
            # First run
            return True

    def run(self) -> List[ScheduleDecision]:
        """Execute the next batch of scheduled jobs."""
        decisions = self.plan()
        
        for decision in decisions:
            job = self.jobs[decision.job_id]
            
            try:
                self._execute_job(job)
                self.logger.info(f"Executed job {job.id}")
            except Exception as e:
                self.logger.error(f"Failed to execute job {job.id}: {e}")
                # Update job status
                job.status = JobStatus.FAILED
                self.state_manager.save_job(job)

        return decisions

    def _execute_job(self, job: Job):
        """Execute a single job in a subprocess."""
        if job.status != JobStatus.PENDING:
            raise ValueError(f"Job {job.id} is not pending")

        # Update status to running
        job.status = JobStatus.RUNNING
        self.state_manager.save_job(job)

        try:
            # Start the subprocess
            process = subprocess.Popen(
                job.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                shell=isinstance(job.command, str),
                preexec_fn=os.setsid if os.name != 'nt' else None
            )

            self.running_jobs[job.id] = process

            # Wait for completion with timeout
            try:
                stdout, stderr = process.communicate(timeout=job.timeout)
            except subprocess.TimeoutExpired:
                # Kill the process group
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                else:
                    process.terminate()
                
                # Wait for termination or force kill
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name != 'nt':
                        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                    else:
                        process.kill()
                
                raise TimeoutError(f"Job {job.id} timed out after {job.timeout}s")

            # Check exit code
            if process.returncode != 0:
                self._handle_job_failure(job, process.returncode, stdout, stderr)
            else:
                self._handle_job_success(job, stdout, stderr)

        except Exception as e:
            self._handle_job_failure(job, -1, b"", str(e).encode())

    def _handle_job_success(self, job: Job, stdout: bytes, stderr: bytes):
        """Handle successful job completion."""
        job.status = JobStatus.SUCCEEDED
        job.last_run = datetime.now(timezone.utc)
        job.stdout = stdout.decode()
        job.stderr = stderr.decode()
        
        # Reset retry count on success
        job.retry_count = 0
        
        self.state_manager.save_job(job)
        self.logger.info(f"Job {job.id} succeeded")

    def _handle_job_failure(self, job: Job, exit_code: int, stdout: bytes, stderr: bytes):
        """Handle job failure with retry logic."""
        job.stdout = stdout.decode()
        job.stderr = stderr.decode()
        
        # Increment retry count
        job.retry_count += 1
        
        if self._should_retry(job):
            job.status = JobStatus.RETRYING
            self.logger.info(f"Job {job.id} failed, retrying (attempt {job.retry_count})")
        else:
            job.status = JobStatus.FAILED
            self.logger.error(f"Job {job.id} failed after {job.retry_count} retries")

        self.state_manager.save_job(job)

    def _should_retry(self, job: Job) -> bool:
        """Determine if a job should be retried."""
        if not job.retry_policy:
            return False
            
        if job.retry_policy.max_retries is None:
            return True
            
        return job.retry_count < job.retry_policy.max_retries

    def cancel_job(self, job_id: str):
        """Cancel a running or pending job."""
        if job_id not in self.jobs:
            raise ValueError(f"Job {job_id} not found")
            
        job = self.jobs[job_id]
        
        if job.status == JobStatus.RUNNING and job_id in self.running_jobs:
            process = self.running_jobs[job_id]
            try:
                if os.name != 'nt':
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                else:
                    process.terminate()
                
                # Wait for termination or force kill
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name != 'nt':
                        os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                    else:
                        process.kill()
                        
            except Exception as e:
                self.logger.warning(f"Failed to terminate job {job_id}: {e}")
                
            job.status = JobStatus.CANCELLED
        elif job.status in [JobStatus.PENDING, JobStatus.RETRYING]:
            job.status = JobStatus.CANCELLED
            
        self.state_manager.save_job(job)
        self.logger.info(f"Cancelled job {job_id}")

    def list_jobs(self) -> List[Dict[str, Any]]:
        """List all jobs with their status."""
        result = []
        for job in self.jobs.values():
            result.append({
                "id": job.id,
                "status": job.status.value,
                "command": job.command,
                "last_run": job.last_run.isoformat() if job.last_run else None
            })
        return result

    def inspect_job(self, job_id: str) -> Dict[str, Any]:
        """Inspect a specific job."""
        if job_id not in self.jobs:
            raise ValueError(f"Job {job_id} not found")
            
        job = self.jobs[job_id]
        return {
            "id": job.id,
            "status": job.status.value,
            "command": job.command,
            "cpu_budget": job.cpu_budget,
            "memory_budget": job.memory_budget,
            "timeout": job.timeout,
            "retry_policy": asdict(job.retry_policy) if job.retry_policy else None,
            "schedule": job.schedule,
            "last_run": job.last_run.isoformat() if job.last_run else None,
            "retry_count": job.retry_count,
            "stdout": job.stdout,
            "stderr": job.stderr
        }

    def get_job_history(self, job_id: str) -> List[Dict[str, Any]]:
        """Get the history of a specific job."""
        return self.state_manager.get_job_history(job_id)