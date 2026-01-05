import unittest

from local_scheduler.core.job import Job, JobStatus, RetryPolicy

class TestJob(unittest.TestCase):
    def test_job_creation(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.assertEqual(job.id, "test-job")
        self.assertEqual(job.command, "echo hello")
        self.assertEqual(job.cpu_budget, 0.5)
        self.assertEqual(job.memory_budget, 128)
        self.assertEqual(job.status, JobStatus.PENDING)

    def test_retry_policy(self):
        retry_policy = RetryPolicy(max_retries=3, backoff_seconds=10)
        
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128,
            retry_policy=retry_policy
        )
        
        self.assertEqual(job.retry_policy.max_retries, 3)
        self.assertEqual(job.retry_policy.backoff_seconds, 10)

if __name__ == '__main__':
    unittest.main()