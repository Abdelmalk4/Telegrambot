"""
Handler for /start command.
"""

from telegram import Update
from telegram.ext import ContextTypes

from config import settings
from database.repository import repo
from database.models import SubscriberStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user = update.effective_user
    
    # If admin, redirect to admin panel
    if is_admin(user.id):
        stats = repo.get_stats()
        message = Messages.admin_panel(stats)
        keyboard = Keyboards.admin_panel(stats.get("pending_payments", 0))
        
        await update.message.reply_text(
            message,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        return
    
    # Regular subscriber flow
    subscriber = repo.get_or_create_subscriber(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    # Check subscriber status and show appropriate message
    if subscriber.status == SubscriberStatus.ACTIVE:
        message = Messages.welcome_returning(subscriber)
        keyboard = Keyboards.status_active()
    elif subscriber.status == SubscriberStatus.PENDING:
        message = Messages.welcome_returning(subscriber)
        keyboard = Keyboards.status_pending()
    elif subscriber.status == SubscriberStatus.EXPIRED:
        message = Messages.welcome_returning(subscriber)
        keyboard = Keyboards.status_expired()
    else:
        # New or inactive user
        message = Messages.welcome()
        keyboard = Keyboards.welcome()
    
    await update.message.reply_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def callback_back_to_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle back to start callback."""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    
    # If admin, go back to admin panel
    if is_admin(user.id):
        stats = repo.get_stats()
        message = Messages.admin_panel(stats)
        keyboard = Keyboards.admin_panel(stats.get("pending_payments", 0))
        
        await query.edit_message_text(
            message,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        return
    
    subscriber = repo.get_subscriber_by_user_id(user.id)
    
    if subscriber and subscriber.status in [SubscriberStatus.ACTIVE, SubscriberStatus.PENDING, SubscriberStatus.EXPIRED]:
        message = Messages.welcome_returning(subscriber)
        if subscriber.status == SubscriberStatus.ACTIVE:
            keyboard = Keyboards.status_active()
        elif subscriber.status == SubscriberStatus.PENDING:
            keyboard = Keyboards.status_pending()
        else:
            keyboard = Keyboards.status_expired()
    else:
        message = Messages.welcome()
        keyboard = Keyboards.welcome()
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
