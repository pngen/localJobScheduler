# LocalJobScheduler

A lightweight, deterministic job execution runtime designed for local-first infrastructure.

## Overview

LocalJobScheduler is a production-grade job scheduler that runs entirely on a single machine without any cloud dependencies. It provides deterministic scheduling, resource management, and auditability while maintaining the core concepts of distributed systems at scale.

## Architecture diagram

<pre>
┌─────────────────┐    ┌──────────────────┐    ┌────────────────────┐
│  CLI Interface  │───▶│  Scheduler Core  │───▶│   Job Execution    │
└─────────────────┘    └──────────────────┘    │   (Subprocesses)   │
                                               └────────────────────┘
                                                         ▲
                                                         │
                                               ┌────────────────────┐
                                               │  Resource Manager  │
                                               └────────────────────┘
                                                         ▲
                                                         │
                                               ┌────────────────────┐
                                               │   State Manager    │
                                               └────────────────────┘
                                                         ▲
                                                         │
                                               ┌────────────────────┐
                                               │  Persistent Store  │
                                               │ (Local Disk Files) │
                                               └────────────────────┘
</pre>

## Core Components

- **Scheduler Core**: Manages job lifecycle, scheduling decisions, and execution
- **Job Execution Engine**: Runs jobs in isolated subprocesses with resource constraints
- **Resource Manager**: Monitors system resources and enforces budgets
- **State Manager**: Persists job metadata and history to local disk
- **CLI Interface**: Command-line interface for job management

## Usage

```bash
# Submit a job
scheduler submit job.json

# Run scheduled jobs
scheduler run

# Show execution plan
scheduler plan

# Inspect a job
scheduler inspect <job-id>

# Cancel a job
scheduler cancel <job-id>

# List all jobs
scheduler list

# View job history
scheduler history <job-id>
```

## Design Principles
- Deterministic: Scheduling decisions are predictable and auditable
- Auditable: All actions are logged with timestamps and rationale
- Explicit Failure Semantics: Clear error messages and failure paths
- No Hidden Concurrency: Single-threaded execution model
- Subprocess Isolation: Jobs run in isolated processes for safety
- Minimal Dependencies: Only uses standard library and psutil
- Zero Cloud APIs: Runs entirely locally

## Requirements
- Python 3.7+
- psutil (for system resource monitoring)

## License

MIT License

## Author

Paul Ngen
