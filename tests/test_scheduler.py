import unittest
import tempfile
import os
from datetime import datetime, timezone

from local_scheduler.core.scheduler import Scheduler
from local_scheduler.core.job import Job, JobStatus, RetryPolicy

class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.scheduler = Scheduler(state_dir=self.temp_dir)

    def tearDown(self):
        # Clean up temp directory
        for root, dirs, files in os.walk(self.temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.temp_dir)

    def test_submit_job(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.scheduler.submit_job(job)
        self.assertIn("test-job", self.scheduler.jobs)
        loaded_job = self.scheduler.state_manager.load_job("test-job")
        self.assertEqual(loaded_job.id, "test-job")

    def test_plan_empty(self):
        decisions = self.scheduler.plan()
        self.assertEqual(len(decisions), 0)

    def test_plan_with_jobs(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.scheduler.submit_job(job)
        decisions = self.scheduler.plan()
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0].job_id, "test-job")

    def test_list_jobs(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.scheduler.submit_job(job)
        jobs = self.scheduler.list_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["id"], "test-job")
        self.assertEqual(jobs[0]["status"], "pending")

    def test_inspect_job(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.scheduler.submit_job(job)
        job_data = self.scheduler.inspect_job("test-job")
        self.assertEqual(job_data["id"], "test-job")
        self.assertEqual(job_data["status"], "pending")

    def test_cancel_job(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.scheduler.submit_job(job)
        self.scheduler.cancel_job("test-job")
        job_data = self.scheduler.inspect_job("test-job")
        self.assertEqual(job_data["status"], "cancelled")

    def test_retry_policy(self):
        retry_policy = RetryPolicy(max_retries=3, backoff_seconds=10)
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128,
            retry_policy=retry_policy
        )
        
        self.scheduler.submit_job(job)
        job_data = self.scheduler.inspect_job("test-job")
        self.assertEqual(job_data["retry_policy"]["max_retries"], 3)

if __name__ == '__main__':
    unittest.main()