"""
Notification service for sending messages to subscribers.
"""

from typing import List
from telegram import Bot
from telegram.error import TelegramError

from database.models import Subscriber
from utils.messages import Messages


class NotificationService:
    """Service for sending notifications to subscribers."""
    
    def __init__(self, bot: Bot):
        self.bot = bot
    
    async def send_renewal_reminder(self, subscriber: Subscriber, days_left: int) -> bool:
        """Send renewal reminder to subscriber."""
        try:
            message = Messages.renewal_reminder(days_left, subscriber.subscription_expiry)
            
            from utils.keyboards import Keyboards
            await self.bot.send_message(
                chat_id=subscriber.user_id,
                text=message,
                reply_markup=Keyboards.renew_reminder(),
                parse_mode="Markdown"
            )
            return True
        except TelegramError:
            return False
    
    async def send_expiry_notification(self, subscriber: Subscriber, resources: List[str]) -> bool:
        """Send expiry notification to subscriber."""
        try:
            message = Messages.expiry_notification(subscriber.subscription_expiry, resources)
            
            from utils.keyboards import Keyboards
            await self.bot.send_message(
                chat_id=subscriber.user_id,
                text=message,
                reply_markup=Keyboards.status_expired(),
                parse_mode="Markdown"
            )
            return True
        except TelegramError:
            return False
    
    async def send_payment_reminder(self, subscriber: Subscriber) -> bool:
        """Send payment status reminder."""
        try:
            await self.bot.send_message(
                chat_id=subscriber.user_id,
                text="⏳ **Payment Status Update**\n\n"
                     "Your payment is still under review.\n"
                     "We typically verify payments within 24 hours.\n\n"
                     "Check /status for updates or contact /support if needed.",
                parse_mode="Markdown"
            )
            return True
        except TelegramError:
            return False
    
    async def send_broadcast(self, subscribers: List[Subscriber], message: str) -> dict:
        """
        Send broadcast message to multiple subscribers.
        Returns dict with success/failure counts.
        """
        results = {"delivered": 0, "failed": 0, "blocked": 0}
        
        for subscriber in subscribers:
            try:
                await self.bot.send_message(
                    chat_id=subscriber.user_id,
                    text=message,
                    parse_mode="Markdown"
                )
                results["delivered"] += 1
            except TelegramError as e:
                if "blocked" in str(e).lower():
                    results["blocked"] += 1
                else:
                    results["failed"] += 1
        
        return results
