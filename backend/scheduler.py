"""APScheduler configuration for nightly model retraining."""

import logging
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED, JobExecutionEvent
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import settings

# Configure logging
logger = logging.getLogger(__name__)

# Global scheduler instance
_scheduler: Optional[BackgroundScheduler] = None

# Track last job execution
_last_run_time: Optional[datetime] = None
_last_run_success: Optional[bool] = None
_last_run_message: Optional[str] = None


def get_scheduler() -> Optional[BackgroundScheduler]:
    """Get the global scheduler instance."""
    return _scheduler


def run_training_job() -> None:
    """Execute the training script as a subprocess."""
    global _last_run_time, _last_run_success, _last_run_message

    _last_run_time = datetime.now(timezone.utc)
    script_path = Path(__file__).parent / "train_model.py"

    logger.info("Starting scheduled model retraining...")

    if not script_path.exists():
        _last_run_success = False
        _last_run_message = "Training script not found"
        logger.error(_last_run_message)
        return

    try:
        result = subprocess.run(
            [sys.executable, str(script_path)],
            capture_output=True,
            text=True,
            timeout=settings.retrain_timeout_seconds,
        )

        if result.returncode == 0:
            _last_run_success = True
            _last_run_message = "Training completed successfully"
            logger.info(_last_run_message)
            logger.debug(f"Training output: {result.stdout}")
        else:
            _last_run_success = False
            _last_run_message = f"Training failed: {result.stderr}"
            logger.error(_last_run_message)

    except subprocess.TimeoutExpired:
        _last_run_success = False
        _last_run_message = "Training timed out"
        logger.error(_last_run_message)
    except Exception as e:
        _last_run_success = False
        _last_run_message = f"Unexpected error: {str(e)}"
        logger.exception(_last_run_message)


def _job_listener(event: JobExecutionEvent) -> None:
    """Handle scheduler job events for logging."""
    if event.exception:
        logger.error(f"Scheduled job failed with exception: {event.exception}")
    else:
        logger.info(f"Scheduled job completed at {event.scheduled_run_time}")


def start_scheduler() -> Optional[BackgroundScheduler]:
    """Initialize and start the scheduler."""
    global _scheduler

    if not settings.retrain_enabled:
        logger.info("Scheduler is disabled via configuration")
        return None

    _scheduler = BackgroundScheduler(
        timezone=settings.retrain_timezone,
        job_defaults={
            "coalesce": True,  # Combine missed runs into one
            "max_instances": 1,  # Only one instance of the job at a time
            "misfire_grace_time": 3600,  # Allow 1 hour grace for missed jobs
        },
    )

    # Add the nightly retraining job
    trigger = CronTrigger(
        hour=settings.retrain_schedule_hour,
        minute=settings.retrain_schedule_minute,
        timezone=settings.retrain_timezone,
    )

    _scheduler.add_job(
        run_training_job,
        trigger=trigger,
        id="nightly_retrain",
        name="Nightly Model Retraining",
        replace_existing=True,
    )

    # Add event listener for logging
    _scheduler.add_listener(_job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    _scheduler.start()

    job = _scheduler.get_job("nightly_retrain")
    next_run = job.next_run_time if job else None
    logger.info(f"Scheduler started. Next run at: {next_run}")

    return _scheduler


def stop_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    global _scheduler

    if _scheduler is not None:
        logger.info("Shutting down scheduler...")
        _scheduler.shutdown(wait=True)  # Wait for running jobs to complete
        _scheduler = None
        logger.info("Scheduler shut down successfully")


def get_scheduler_status() -> dict[str, Any]:
    """Get current scheduler status and job information."""
    schedule_info = {
        "hour": settings.retrain_schedule_hour,
        "minute": settings.retrain_schedule_minute,
        "timezone": settings.retrain_timezone,
    }

    if _scheduler is None or not _scheduler.running:
        return {
            "running": False,
            "enabled": settings.retrain_enabled,
            "next_run_time": None,
            "last_run_time": _last_run_time.isoformat() if _last_run_time else None,
            "last_run_success": _last_run_success,
            "last_run_message": _last_run_message,
            "schedule": schedule_info,
        }

    job = _scheduler.get_job("nightly_retrain")
    next_run = job.next_run_time if job else None

    return {
        "running": True,
        "enabled": settings.retrain_enabled,
        "next_run_time": next_run.isoformat() if next_run else None,
        "last_run_time": _last_run_time.isoformat() if _last_run_time else None,
        "last_run_success": _last_run_success,
        "last_run_message": _last_run_message,
        "schedule": schedule_info,
    }
