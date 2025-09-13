from celery import Celery
from celery.schedules import crontab
from app.config import Config

def make_celery(app_name=__name__):
    celery = Celery(
        app_name,
        broker=Config.CELERY_BROKER_URL,
        backend=Config.CELERY_RESULT_BACKEND,
        include=['app.tasks']
    )

    # Configure beat schedule for periodic tasks
    celery.conf.beat_schedule = {
        'check-expiry-notifications': {
            'task': 'app.tasks.check_expiry_notifications',
            'schedule': crontab(hour=Config.NOTIFICATION_TIME_HOUR, minute=0),  # Daily at 8 AM
        },
        'cleanup-old-notifications': {
            'task': 'app.tasks.cleanup_old_data',
            'schedule': crontab(hour=2, minute=0, day_of_week=1),  # Weekly cleanup on Monday 2 AM
        },
    }

    celery.conf.timezone = 'UTC'
    celery.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        result_expires=3600,
    )

    return celery

# Create the celery instance
celery = make_celery()
