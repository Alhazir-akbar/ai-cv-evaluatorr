"""
Celery application configuration for background task processing.
"""
from celery import Celery
from celery.signals import worker_process_init
from app.core.config import settings
from app.core.log_handler import setup_redis_logging

# Initialize Celery app
celery_app = Celery(
    "cv_screening",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    result_expires=3600,  # 1 hour
    # Auto-discover tasks
    imports=("app.workers.tasks",),
)

# Setup Redis logging for each worker process
@worker_process_init.connect
def init_worker_process(**kwargs):
    """Initialize Redis logging when worker process starts."""
    setup_redis_logging()

# Import tasks to register them (must be after celery_app creation)
from app.workers import tasks  # noqa: F401, E402
