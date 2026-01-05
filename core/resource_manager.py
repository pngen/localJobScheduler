import psutil
from typing import Dict, Any
from .job import Job

class ResourceManager:
    def __init__(self):
        self.system_cpu_count = psutil.cpu_count(logical=True)
        self.system_memory_total = psutil.virtual_memory().total // (1024 * 1024)  # MB

    def can_schedule(self, job: Job) -> bool:
        """Check if a job can be scheduled based on system resources."""
        # Check CPU
        cpu_load = psutil.cpu_percent(interval=1)
        if cpu_load > 80:  # Conservative threshold
            return False
            
        # Check memory
        memory_usage = psutil.virtual_memory().percent
        if memory_usage > 85:  # Conservative threshold
            return False
            
        # Check if job would exceed system limits
        if job.cpu_budget > self.system_cpu_count:
            return False
            
        # Simplified memory check - assume we can allocate the requested memory
        # In a real system, this would be more complex
        return True

    def get_system_info(self) -> Dict[str, Any]:
        """Get current system resource usage."""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "cpu_count": self.system_cpu_count,
            "memory_total_mb": self.system_memory_total
        }