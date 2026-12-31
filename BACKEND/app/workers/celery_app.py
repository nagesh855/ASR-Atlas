from app.config import get_settings

try:
    from celery import Celery
except ImportError:
    Celery = None

settings = get_settings()
celery_app = None
if Celery is not None:
    celery_app = Celery(
        "asr_atlas",
        broker=settings.celery_broker_url,
        backend=settings.celery_result_backend,
        include=["app.workers.tasks"],
    )
    celery_app.conf.update(
        task_track_started=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        task_always_eager=settings.celery_task_always_eager,
    )
