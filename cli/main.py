import argparse
import json
import sys
from pathlib import Path

from local_scheduler.core.scheduler import Scheduler
from local_scheduler.core.job import Job, RetryPolicy
from local_scheduler.core.utils import validate_job_definition

def load_job_from_file(file_path: str) -> Job:
    """Load job definition from JSON file."""
    with open(file_path, 'r') as f:
        data = json.load(f)
        
    validate_job_definition(data)
    
    # Handle optional fields
    retry_policy_data = data.get('retry_policy')
    retry_policy = RetryPolicy(**retry_policy_data) if retry_policy_data else None
    
    schedule = data.get('schedule')
    
    return Job(
        id=data['id'],
        command=data['command'],
        cpu_budget=data['cpu_budget'],
        memory_budget=data['memory_budget'],
        timeout=data.get('timeout', 300),
        retry_policy=retry_policy,
        schedule=schedule
    )

def main():
    parser = argparse.ArgumentParser(description="Local Job Scheduler")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # submit command
    submit_parser = subparsers.add_parser('submit', help='Submit a job')
    submit_parser.add_argument('job_file', help='Path to job JSON file')

    # run command
    run_parser = subparsers.add_parser('run', help='Run scheduled jobs')

    # plan command
    plan_parser = subparsers.add_parser('plan', help='Show execution plan')

    # inspect command
    inspect_parser = subparsers.add_parser('inspect', help='Inspect a job')
    inspect_parser.add_argument('job_id', help='Job ID to inspect')

    # cancel command
    cancel_parser = subparsers.add_parser('cancel', help='Cancel a job')
    cancel_parser.add_argument('job_id', help='Job ID to cancel')

    # history command
    history_parser = subparsers.add_parser('history', help='Show job history')
    history_parser.add_argument('job_id', help='Job ID to show history for')

    # list command
    list_parser = subparsers.add_parser('list', help='List all jobs')

    args = parser.parse_args()

    scheduler = Scheduler()

    if args.command == 'submit':
        try:
            job = load_job_from_file(args.job_file)
            scheduler.submit_job(job)
            print(f"Job {job.id} submitted successfully")
        except Exception as e:
            print(f"Error submitting job: {e}")
            sys.exit(1)

    elif args.command == 'run':
        try:
            decisions = scheduler.run()
            if decisions:
                print("Executed jobs:")
                for decision in decisions:
                    print(f"  - {decision.job_id}: {decision.reason}")
            else:
                print("No jobs to run")
        except Exception as e:
            print(f"Error running jobs: {e}")
            sys.exit(1)

    elif args.command == 'plan':
        try:
            decisions = scheduler.plan()
            if decisions:
                print("Execution plan:")
                for decision in decisions:
                    print(f"  - {decision.job_id}: {decision.reason}")
            else:
                print("No jobs scheduled")
        except Exception as e:
            print(f"Error generating plan: {e}")
            sys.exit(1)

    elif args.command == 'inspect':
        try:
            job_data = scheduler.inspect_job(args.job_id)
            print(json.dumps(job_data, indent=2))
        except Exception as e:
            print(f"Error inspecting job: {e}")
            sys.exit(1)

    elif args.command == 'cancel':
        try:
            scheduler.cancel_job(args.job_id)
            print(f"Job {args.job_id} cancelled")
        except Exception as e:
            print(f"Error cancelling job: {e}")
            sys.exit(1)

    elif args.command == 'history':
        try:
            history = scheduler.get_job_history(args.job_id)
            print(json.dumps(history, indent=2))
        except Exception as e:
            print(f"Error retrieving history: {e}")
            sys.exit(1)

    elif args.command == 'list':
        try:
            jobs = scheduler.list_jobs()
            print(json.dumps(jobs, indent=2))
        except Exception as e:
            print(f"Error listing jobs: {e}")
            sys.exit(1)

    else:
        parser.print_help()

if __name__ == "__main__":
    main()