"""
Handler for /status command.
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /status command."""
    user = update.effective_user
    if is_admin(user.id):
        stats = repo.get_stats()
        await update.message.reply_text(
            Messages.admin_panel(stats),
            reply_markup=Keyboards.admin_panel(stats.get("pending_payments", 0)),
            parse_mode="Markdown"
        )
        return

    subscriber = repo.get_subscriber_by_user_id(user.id)
    
    if not subscriber:
        await update.message.reply_text(
            Messages.status_inactive(),
            reply_markup=Keyboards.welcome(),
            parse_mode="Markdown"
        )
        return
    
    await _send_status(update.message.reply_text, subscriber)


async def check_status_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle check_status callback."""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    if is_admin(user.id):
        stats = repo.get_stats()
        await query.edit_message_text(
            Messages.admin_panel(stats),
            reply_markup=Keyboards.admin_panel(stats.get("pending_payments", 0)),
            parse_mode="Markdown"
        )
        return

    subscriber = repo.get_subscriber_by_user_id(user.id)
    
    if not subscriber:
        await query.edit_message_text(
            Messages.status_inactive(),
            reply_markup=Keyboards.welcome(),
            parse_mode="Markdown"
        )
        return
    
    await _send_status(query.edit_message_text, subscriber)


async def _send_status(send_func, subscriber):
    """Send status message based on subscriber state."""
    if subscriber.status == SubscriberStatus.PENDING:
        # Get pending payment
        pending_payment = repo.get_subscriber_pending_payment(subscriber.id)
        if pending_payment:
            message = Messages.status_pending(pending_payment)
            keyboard = Keyboards.status_pending()
        else:
            message = Messages.status_inactive()
            keyboard = Keyboards.welcome()
    
    elif subscriber.status == SubscriberStatus.ACTIVE:
        plan = None
        if subscriber.current_plan_id:
            plan = repo.get_plan_by_id(subscriber.current_plan_id)
        message = Messages.status_active(subscriber, plan)
        keyboard = Keyboards.status_active()
    
    elif subscriber.status == SubscriberStatus.EXPIRED:
        message = Messages.status_expired(subscriber)
        keyboard = Keyboards.status_expired()
    
    else:
        message = Messages.status_inactive()
        keyboard = Keyboards.welcome()
    
    await send_func(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
