from celery import Celery
from datetime import datetime, timedelta
from app.models import db, User, InventoryItem, Notification, MealPlan
from app.notifications import send_expiry_notification, send_meal_reminder
from app.config import Config
import logging

# Get celery instance (will be configured when app starts)
from app.celery_config.celery_app import celery

@celery.task(name='app.tasks.check_expiry_notifications')
def check_expiry_notifications():
    """Check for items expiring soon and send notifications"""
    try:
        current_time = datetime.utcnow()
        warning_date = current_time + timedelta(days=Config.EXPIRY_WARNING_DAYS)

        # Find all users with notification enabled
        users = User.query.filter(User.notification_enabled == True).all()

        notifications_sent = 0

        for user in users:
            # Get items expiring within warning period for this user
            expiring_items = InventoryItem.query.filter(
                InventoryItem.user_id == user.id,
                InventoryItem.expiry_date <= warning_date,
                InventoryItem.expiry_date >= current_time,
                InventoryItem.is_available == True
            ).all()

            if expiring_items:
                # Create notifications for each expiring item
                for item in expiring_items:
                    # Check if notification already exists for this item
                    existing_notification = Notification.query.filter(
                        Notification.user_id == user.id,
                        Notification.inventory_item_id == item.id,
                        Notification.notification_type == 'expiry',
                        Notification.date_created >= current_time.replace(hour=0, minute=0, second=0)
                    ).first()

                    if not existing_notification:
                        days_until_expiry = (item.expiry_date - current_time).days

                        if days_until_expiry == 0:
                            title = f"{item.name} expires TODAY!"
                            message = f"Your {item.name} ({item.quantity} {item.unit}) expires today. Use it soon!"
                        elif days_until_expiry == 1:
                            title = f"{item.name} expires tomorrow"
                            message = f"Your {item.name} ({item.quantity} {item.unit}) expires tomorrow."
                        else:
                            title = f"{item.name} expires in {days_until_expiry} days"
                            message = f"Your {item.name} ({item.quantity} {item.unit}) expires in {days_until_expiry} days."

                        # Create in-app notification
                        notification = Notification(
                            user_id=user.id,
                            inventory_item_id=item.id,
                            title=title,
                            message=message,
                            notification_type='expiry'
                        )
                        db.session.add(notification)

                        # Send email notification if configured
                        if user.email and Config.MAIL_USERNAME:
                            send_expiry_notification(user.email, item, days_until_expiry)
                            notification.mark_as_sent()

                        notifications_sent += 1

                db.session.commit()

        print(f"Expiry check completed: {notifications_sent} notifications created")
        return f"Sent {notifications_sent} expiry notifications"

    except Exception as e:
        db.session.rollback()
        print(f"Error in expiry check: {str(e)}")
        return f"Error: {str(e)}"

@celery.task(name='app.tasks.check_low_stock')
def check_low_stock():
    """Check for items running low and create notifications"""
    try:
        users = User.query.filter(User.notification_enabled == True).all()
        notifications_sent = 0

        for user in users:
            # Find items that are running low
            low_stock_items = InventoryItem.query.filter(
                InventoryItem.user_id == user.id,
                InventoryItem.quantity <= InventoryItem.min_quantity,
                InventoryItem.is_available == True
            ).all()

            for item in low_stock_items:
                # Mark item as running low
                item.is_running_low = True

                # Check if notification already exists today
                today = datetime.utcnow().replace(hour=0, minute=0, second=0)
                existing_notification = Notification.query.filter(
                    Notification.user_id == user.id,
                    Notification.inventory_item_id == item.id,
                    Notification.notification_type == 'low_stock',
                    Notification.date_created >= today
                ).first()

                if not existing_notification:
                    notification = Notification(
                        user_id=user.id,
                        inventory_item_id=item.id,
                        title=f"Running low on {item.name}",
                        message=f"You only have {item.quantity} {item.unit} of {item.name} left.",
                        notification_type='low_stock'
                    )
                    db.session.add(notification)
                    notifications_sent += 1

        db.session.commit()
        return f"Created {notifications_sent} low stock notifications"

    except Exception as e:
        db.session.rollback()
        return f"Error: {str(e)}"

@celery.task(name='app.tasks.send_meal_reminders')
def send_meal_reminders():
    """Send reminders for today's meal plans"""
    try:
        today = datetime.utcnow().date()
        meal_plans = MealPlan.query.filter(
            MealPlan.planned_date == today,
            MealPlan.is_cooked == False
        ).all()

        reminders_sent = 0

        for meal_plan in meal_plans:
            user = meal_plan.user
            if user.notification_enabled:
                # Create in-app notification
                notification = Notification(
                    user_id=user.id,
                    meal_plan_id=meal_plan.id,
                    title=f"Meal reminder: {meal_plan.recipe.name}",
                    message=f"Don't forget to prepare {meal_plan.recipe.name} for {meal_plan.meal_type} today!",
                    notification_type='meal_reminder'
                )
                db.session.add(notification)

                # Send email if configured
                if user.email and Config.MAIL_USERNAME:
                    send_meal_reminder(user.email, meal_plan)
                    notification.mark_as_sent()

                reminders_sent += 1

        db.session.commit()
        return f"Sent {reminders_sent} meal reminders"

    except Exception as e:
        db.session.rollback()
        return f"Error: {str(e)}"

@celery.task(name='app.tasks.cleanup_old_data')
def cleanup_old_data():
    """Clean up old notifications and other temporary data"""
    try:
        # Delete old notifications (older than 30 days)
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        old_notifications = Notification.query.filter(
            Notification.date_created < cutoff_date
        ).delete()

        # Clean up old meal plans (older than 90 days)
        old_meal_plans_date = datetime.utcnow().date() - timedelta(days=90)
        old_meal_plans = MealPlan.query.filter(
            MealPlan.planned_date < old_meal_plans_date
        ).delete()

        db.session.commit()
        return f"Cleaned up {old_notifications} notifications and {old_meal_plans} old meal plans"

    except Exception as e:
        db.session.rollback()
        return f"Error: {str(e)}"

@celery.task(name='app.tasks.update_recipe_costs')
def update_recipe_costs():
    """Update recipe cost estimates based on current inventory prices"""
    try:
        from app.models import Recipe
        recipes = Recipe.query.all()
        updated = 0

        for recipe in recipes:
            # This could integrate with external APIs to get current prices
            # For now, just ensure cost_per_serving is calculated
            if recipe.cost_estimate > 0 and recipe.servings > 0:
                recipe.update_cost_per_serving()
                updated += 1

        db.session.commit()
        return f"Updated {updated} recipe costs"

    except Exception as e:
        db.session.rollback()
        return f"Error: {str(e)}"
