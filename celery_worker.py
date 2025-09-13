#!/usr/bin/env python3
"""
Celery Worker Script for Background Tasks
Run this alongside the Flask app for expiry notifications
"""

from app.celery_config.celery_app import celery
from app import create_app

# Create Flask app context for Celery tasks
app = create_app()
app.app_context().push()

if __name__ == '__main__':
    print("🔄 Starting Celery Worker with Beat Scheduler...")
    print("📧 Expiry notifications will run daily at 8:00 AM")
    celery.start()
