import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from app.config import Config
import logging

def send_email(to_email, subject, body, html_body=None):
    """Send email notification"""
    try:
        if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
            print("Email configuration not set, skipping email notification")
            return False

        msg = MIMEMultipart('alternative')
        msg['From'] = Config.MAIL_DEFAULT_SENDER or Config.MAIL_USERNAME
        msg['To'] = to_email
        msg['Subject'] = subject

        # Add plain text part
        text_part = MIMEText(body, 'plain')
        msg.attach(text_part)

        # Add HTML part if provided
        if html_body:
            html_part = MIMEText(html_body, 'html')
            msg.attach(html_part)

        # Connect to server and send email
        server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
        if Config.MAIL_USE_TLS:
            server.starttls()

        server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        server.send_message(msg)
        server.quit()

        print(f"Email sent successfully to {to_email}")
        return True

    except Exception as e:
        print(f"Failed to send email to {to_email}: {str(e)}")
        return False

def send_expiry_notification(user_email, inventory_item, days_until_expiry):
    """Send expiry notification email"""
    if days_until_expiry == 0:
        subject = f"🚨 {inventory_item.name} expires TODAY!"
        urgency = "urgent"
    elif days_until_expiry == 1:
        subject = f"⚠️ {inventory_item.name} expires tomorrow"
        urgency = "high"
    else:
        subject = f"📅 {inventory_item.name} expires in {days_until_expiry} days"
        urgency = "medium"

    body = f"""Hi there!

This is a friendly reminder from your Smart Grocery App:

Item: {inventory_item.name}
Quantity: {inventory_item.quantity} {inventory_item.unit}
Expiry Date: {inventory_item.expiry_date.strftime('%Y-%m-%d')}
{"Expires: TODAY! 🚨" if days_until_expiry == 0 else f"Expires in: {days_until_expiry} day(s)"}

{"Don't let it go to waste! Use it today." if days_until_expiry == 0 else "Consider using this item soon or adding it to your shopping list if you need more."}

Best regards,
Smart Grocery App Team
"""

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                <h2 style="color: #2c5530;">🥬 Smart Grocery Expiry Alert</h2>

                <div style="background-color: white; padding: 20px; border-radius: 8px; border-left: 4px solid #22c55e;">
                    <h3 style="margin-top: 0; color: {'#dc2626' if days_until_expiry <= 1 else '#d97706'};">
                        {inventory_item.name}
                    </h3>

                    <p><strong>Quantity:</strong> {inventory_item.quantity} {inventory_item.unit}</p>
                    <p><strong>Expiry Date:</strong> {inventory_item.expiry_date.strftime('%Y-%m-%d')}</p>
                    <p><strong>Status:</strong> 
                        <span style="color: {'#dc2626' if days_until_expiry == 0 else '#d97706'}; font-weight: bold;">
                            {"Expires TODAY! 🚨" if days_until_expiry == 0 else f"Expires in {days_until_expiry} day(s)"}
                        </span>
                    </p>

                    <div style="margin: 20px 0; padding: 15px; background-color: #f3f4f6; border-radius: 6px;">
                        <p style="margin: 0; font-style: italic;">
                            {"⚡ Don't let it go to waste! Use it today." if days_until_expiry == 0 
                             else "💡 Consider using this item soon or adding it to your shopping list if you need more."}
                        </p>
                    </div>
                </div>

                <p style="text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px;">
                    Smart Grocery App - Helping you reduce food waste! 🌱
                </p>
            </div>
        </body>
    </html>
    """

    return send_email(user_email, subject, body, html_body)

def send_meal_reminder(user_email, meal_plan):
    """Send meal planning reminder email"""
    subject = f"🍽️ Meal Reminder: {meal_plan.recipe.name}"

    body = f"""Hi there!

Don't forget about your planned meal for today:

Meal: {meal_plan.recipe.name}
Type: {meal_plan.meal_type.title()}
Servings: {meal_plan.servings_planned}
Prep Time: {meal_plan.recipe.prep_time} minutes
Cook Time: {meal_plan.recipe.cook_time} minutes

Happy cooking!

Best regards,
Smart Grocery App Team
"""

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                <h2 style="color: #2c5530;">🍽️ Meal Reminder</h2>

                <div style="background-color: white; padding: 20px; border-radius: 8px; border-left: 4px solid #22c55e;">
                    <h3 style="margin-top: 0; color: #16a34a;">{meal_plan.recipe.name}</h3>

                    <p><strong>Meal Type:</strong> {meal_plan.meal_type.title()}</p>
                    <p><strong>Servings:</strong> {meal_plan.servings_planned}</p>
                    <p><strong>Prep Time:</strong> {meal_plan.recipe.prep_time} minutes</p>
                    <p><strong>Cook Time:</strong> {meal_plan.recipe.cook_time} minutes</p>

                    {f'<p><strong>Estimated Cost:</strong> ${meal_plan.estimated_cost:.2f}</p>' if meal_plan.estimated_cost > 0 else ''}

                    <div style="margin: 20px 0; padding: 15px; background-color: #f0fdf4; border-radius: 6px;">
                        <p style="margin: 0; color: #16a34a;">
                            👨‍🍳 Time to start cooking! Check your app for the full recipe and instructions.
                        </p>
                    </div>
                </div>

                <p style="text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px;">
                    Smart Grocery App - Making meal planning effortless! 🥘
                </p>
            </div>
        </body>
    </html>
    """

    return send_email(user_email, subject, body, html_body)

def send_weekly_summary(user_email, user, summary_data):
    """Send weekly summary email with meal plans, expenses, etc."""
    subject = "📊 Your Weekly Smart Grocery Summary"

    total_meals = summary_data.get('total_meals', 0)
    total_cost = summary_data.get('total_cost', 0.0)
    expiring_items = summary_data.get('expiring_items', 0)

    body = f"""Hi {user.first_name or user.username}!

Here's your weekly Smart Grocery summary:

📅 Meals Planned: {total_meals}
💰 Estimated Cost: ${total_cost:.2f}
⚠️ Items Expiring Soon: {expiring_items}

Keep up the great work with your meal planning!

Best regards,
Smart Grocery App Team
"""

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #f9f9f9;">
                <h2 style="color: #2c5530;">📊 Weekly Summary</h2>

                <div style="background-color: white; padding: 20px; border-radius: 8px;">
                    <h3 style="margin-top: 0; color: #16a34a;">Hi {user.first_name or user.username}!</h3>

                    <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 15px; margin: 20px 0;">
                        <div style="text-align: center; padding: 15px; background-color: #f0fdf4; border-radius: 6px;">
                            <h4 style="margin: 0; color: #16a34a; font-size: 24px;">{total_meals}</h4>
                            <p style="margin: 5px 0 0 0; color: #16a34a;">Meals Planned</p>
                        </div>
                        <div style="text-align: center; padding: 15px; background-color: #fef3c7; border-radius: 6px;">
                            <h4 style="margin: 0; color: #d97706; font-size: 24px;">${total_cost:.2f}</h4>
                            <p style="margin: 5px 0 0 0; color: #d97706;">Estimated Cost</p>
                        </div>
                        <div style="text-align: center; padding: 15px; background-color: #fee2e2; border-radius: 6px;">
                            <h4 style="margin: 0; color: #dc2626; font-size: 24px;">{expiring_items}</h4>
                            <p style="margin: 5px 0 0 0; color: #dc2626;">Expiring Soon</p>
                        </div>
                    </div>

                    <p style="color: #16a34a; font-weight: bold;">Keep up the great work with your meal planning! 🎉</p>
                </div>

                <p style="text-align: center; margin-top: 30px; color: #6b7280; font-size: 14px;">
                    Smart Grocery App - Your personal kitchen assistant! 👨‍🍳
                </p>
            </div>
        </body>
    </html>
    """

    return send_email(user_email, subject, body, html_body)
