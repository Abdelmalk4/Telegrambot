"""
Handler for /help and /support commands.
"""

from telegram import Update
from telegram.ext import ContextTypes

from config import settings
from database.repository import repo
from database.models import SubscriberStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    user = update.effective_user
    if is_admin(user.id):
        stats = repo.get_stats()
        await update.message.reply_text(
            Messages.admin_panel(stats),
            reply_markup=Keyboards.admin_panel(stats.get("pending_payments", 0)),
            parse_mode="Markdown"
        )
        return

    await update.message.reply_text(
        Messages.help_message(),
        reply_markup=Keyboards.support(),
        parse_mode="Markdown"
    )


async def support_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /support command."""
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
    
    status = "Not Subscribed"
    payment_id = None
    
    if subscriber:
        status = subscriber.status.value.title()
        pending_payment = repo.get_subscriber_pending_payment(subscriber.id)
        if pending_payment:
            payment_id = pending_payment.id
    
    message = Messages.support_message(user.id, status, payment_id)
    
    await update.message.reply_text(
        message,
        reply_markup=Keyboards.support(),
        parse_mode="Markdown"
    )


async def support_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle support callback."""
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
    
    status = "Not Subscribed"
    payment_id = None
    
    if subscriber:
        status = subscriber.status.value.title()
        pending_payment = repo.get_subscriber_pending_payment(subscriber.id)
        if pending_payment:
            payment_id = pending_payment.id
    
    message = Messages.support_message(user.id, status, payment_id)
    
    await query.edit_message_text(
        message,
        reply_markup=Keyboards.support(),
        parse_mode="Markdown"
    )
