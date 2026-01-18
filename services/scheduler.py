"""
Scheduler service for automated tasks.
"""

import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot

from database.repository import repo
from database.models import SubscriberStatus
from services.access_control import revoke_subscriber_access
from services.notification import NotificationService

logger = logging.getLogger(__name__)


async def check_expired_subscriptions(bot: Bot):
    """Check for expired subscriptions and revoke access."""
    logger.info("Running expired subscriptions check...")
    
    expired_subscribers = repo.get_expired_subscribers()
    notification_service = NotificationService(bot)
    
    for subscriber in expired_subscribers:
        try:
            # Revoke access
            revoked_resources = await revoke_subscriber_access(subscriber, bot)
            
            # Update status
            repo.update_subscriber(
                subscriber.id,
                status=SubscriberStatus.EXPIRED.value
            )
            
            # Notify subscriber
            await notification_service.send_expiry_notification(subscriber, revoked_resources)
            
            logger.info(f"Revoked access for subscriber {subscriber.user_id}")
            
        except Exception as e:
            logger.error(f"Error processing expired subscriber {subscriber.user_id}: {e}")


async def send_renewal_reminders(bot: Bot):
    """Send renewal reminders to expiring subscribers."""
    logger.info("Sending renewal reminders...")
    
    notification_service = NotificationService(bot)
    
    # 7-day reminder
    for subscriber in repo.get_expiring_subscribers(days=7):
        days_left = (subscriber.subscription_expiry - datetime.utcnow()).days
        if days_left == 7:
            await notification_service.send_renewal_reminder(subscriber, 7)
    
    # 3-day reminder
    for subscriber in repo.get_expiring_subscribers(days=3):
        days_left = (subscriber.subscription_expiry - datetime.utcnow()).days
        if days_left == 3:
            await notification_service.send_renewal_reminder(subscriber, 3)
    
    # 1-day reminder
    for subscriber in repo.get_expiring_subscribers(days=1):
        days_left = (subscriber.subscription_expiry - datetime.utcnow()).days
        if days_left == 1:
            await notification_service.send_renewal_reminder(subscriber, 1)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    """
    Set up the scheduler with all automated tasks.
    
    Tasks:
    - Check expired subscriptions (every hour)
    - Send renewal reminders (daily at 10:00 UTC)
    """
    scheduler = AsyncIOScheduler()
    
    # Check expired subscriptions every hour
    scheduler.add_job(
        check_expired_subscriptions,
        'interval',
        hours=1,
        args=[bot],
        id='check_expired',
        name='Check Expired Subscriptions',
        replace_existing=True
    )
    
    # Send renewal reminders daily at 10:00 UTC
    scheduler.add_job(
        send_renewal_reminders,
        'cron',
        hour=10,
        minute=0,
        args=[bot],
        id='renewal_reminders',
        name='Send Renewal Reminders',
        replace_existing=True
    )
    
    logger.info("Scheduler configured with automated tasks")
    
    return scheduler
