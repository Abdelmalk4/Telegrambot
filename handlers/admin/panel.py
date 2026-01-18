"""
Handler for /admin command and main admin panel.
"""

from telegram import Update
from telegram.ext import ContextTypes

from config import settings
from database.repository import repo
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /admin command."""
    user = update.effective_user
    
    # Silently ignore non-admins (command appears to not exist)
    if not is_admin(user.id):
        return
    
    # Get stats
    stats = repo.get_stats()
    
    message = Messages.admin_panel(stats)
    keyboard = Keyboards.admin_panel(
        pending_payments=stats.get("pending_payments_only", 0),
        pending_broker=stats.get("pending_broker_requests", 0)
    )
    
    await update.message.reply_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle admin_panel callback - return to main admin panel."""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    
    if not is_admin(user.id):
        await query.edit_message_text("⚠️ Access denied.")
        return
    
    stats = repo.get_stats()
    
    message = Messages.admin_panel(stats)
    keyboard = Keyboards.admin_panel(
        pending_payments=stats.get("pending_payments_only", 0),
        pending_broker=stats.get("pending_broker_requests", 0)
    )
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
