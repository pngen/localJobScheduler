import logging
import os

def get_logger(name: str) -> logging.Logger:
    """Get a configured logger."""
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        
    return logger

def validate_job_definition(job_data: dict) -> None:
    """Validate job definition."""
    required_fields = ['id', 'command', 'cpu_budget', 'memory_budget']
    
    for field in required_fields:
        if field not in job_data:
            raise ValueError(f"Missing required field: {field}")
            
    # Validate types
    if not isinstance(job_data['cpu_budget'], (int, float)):
        raise ValueError("cpu_budget must be a number")
        
    if not isinstance(job_data['memory_budget'], int):
        raise ValueError("memory_budget must be an integer")
        
    if 'timeout' in job_data and not isinstance(job_data['timeout'], int):
        raise ValueError("timeout must be an integer")