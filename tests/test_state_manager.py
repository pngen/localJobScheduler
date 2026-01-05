import unittest
import tempfile
import os

from local_scheduler.core.state_manager import StateManager
from local_scheduler.core.job import Job

class TestStateManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.state_manager = StateManager(state_dir=self.temp_dir)

    def tearDown(self):
        # Clean up temp directory
        for root, dirs, files in os.walk(self.temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
        os.rmdir(self.temp_dir)

    def test_save_and_load_job(self):
        job = Job(
            id="test-job",
            command="echo hello",
            cpu_budget=0.5,
            memory_budget=128
        )
        
        self.state_manager.save_job(job)
        loaded_job = self.state_manager.load_job("test-job")
        
        self.assertEqual(loaded_job.id, "test-job")
        self.assertEqual(loaded_job.command, "echo hello")

    def test_get_job_history(self):
        history = self.state_manager.get_job_history("nonexistent")
        self.assertEqual(history, [])

if __name__ == '__main__':
    unittest.main()