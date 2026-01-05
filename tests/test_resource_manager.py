import unittest

from local_scheduler.core.resource_manager import ResourceManager

class TestResourceManager(unittest.TestCase):
    def test_can_schedule(self):
        rm = ResourceManager()
        
        # This should pass since we're not actually running anything
        self.assertTrue(rm.can_schedule(
            type('Job', (), {
                'cpu_budget': 0.5,
                'memory_budget': 128
            })()
        ))

    def test_get_system_info(self):
        rm = ResourceManager()
        info = rm.get_system_info()
        
        self.assertIn("cpu_percent", info)
        self.assertIn("memory_percent", info)
        self.assertIn("cpu_count", info)
        self.assertIn("memory_total_mb", info)

if __name__ == '__main__':
    unittest.main()