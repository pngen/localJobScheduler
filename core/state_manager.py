import os
import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Any
from dataclasses import asdict

from .job import Job, JobStatus

class StateManager:
    def __init__(self, state_dir: str = "./state"):
        self.state_dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        self.jobs_dir = os.path.join(state_dir, "jobs")
        os.makedirs(self.jobs_dir, exist_ok=True)
        self.history_dir = os.path.join(state_dir, "history")
        os.makedirs(self.history_dir, exist_ok=True)

    def save_job(self, job: Job):
        """Save job metadata to disk."""
        job_file = os.path.join(self.jobs_dir, f"{job.id}.json")
        
        # Create a copy for serialization
        job_dict = asdict(job)
        job_dict['last_run'] = job.last_run.isoformat() if job.last_run else None
        
        with open(job_file, 'w') as f:
            json.dump(job_dict, f, indent=2)

    def load_job(self, job_id: str) -> Job:
        """Load a job from disk."""
        job_file = os.path.join(self.jobs_dir, f"{job_id}.json")
        
        if not os.path.exists(job_file):
            raise FileNotFoundError(f"Job {job_id} not found")
            
        with open(job_file, 'r') as f:
            data = json.load(f)
            
        # Convert last_run back to datetime
        if data['last_run']:
            data['last_run'] = datetime.fromisoformat(data['last_run'])
            
        # Convert status enum
        data['status'] = JobStatus(data['status'])
        
        # Convert retry policy
        if data['retry_policy']:
            from .job import RetryPolicy
            data['retry_policy'] = RetryPolicy(**data['retry_policy'])
            
        return Job(**data)

    def get_job_history(self, job_id: str) -> List[Dict[str, Any]]:
        """Get the history of a job."""
        history_file = os.path.join(self.history_dir, f"{job_id}.json")
        
        if not os.path.exists(history_file):
            return []
            
        with open(history_file, 'r') as f:
            return json.load(f)

    def save_job_history(self, job_id: str, status_change: Dict[str, Any]):
        """Save a job status change to history."""
        history_file = os.path.join(self.history_dir, f"{job_id}.json")
        
        # Load existing history
        try:
            with open(history_file, 'r') as f:
                history = json.load(f)
        except FileNotFoundError:
            history = []
            
        # Add new entry
        history.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **status_change
        })
        
        # Save back to file
        with open(history_file, 'w') as f:
            json.dump(history, f, indent=2)