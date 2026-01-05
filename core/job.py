from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from enum import Enum

class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"

@dataclass
class RetryPolicy:
    max_retries: Optional[int] = None
    backoff_seconds: int = 10

@dataclass
class Job:
    id: str
    command: str
    cpu_budget: float  # CPU cores (e.g., 0.5 for half a core)
    memory_budget: int  # Memory in MB
    timeout: int = 300  # Timeout in seconds
    retry_policy: Optional[RetryPolicy] = None
    schedule: Optional[Dict[str, Any]] = None
    status: JobStatus = JobStatus.PENDING
    last_run: Optional[datetime] = None
    retry_count: int = 0
    stdout: str = ""
    stderr: str = ""