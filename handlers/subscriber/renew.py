"""
Handler for /renew command.
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def renew_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /renew command."""
    user = update.effective_user
    if is_admin(user.id):
        stats = repo.get_stats()
        await update.message.reply_text(
            Messages.admin_panel(stats),
            reply_markup=Keyboards.admin_panel(stats.get("pending_payments", 0)),
            parse_mode="Markdown"
        )
        return

    # Show plans for renewal
    plans = repo.get_active_plans()
    
    message = "🔄 **Renew Your Subscription**\n\n"
    message += Messages.plans_list(plans)
    
    keyboard = Keyboards.plans(plans) if plans else Keyboards.welcome()
    
    await update.message.reply_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def renew_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle renew callback."""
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

    plans = repo.get_active_plans()
    
    message = "🔄 **Renew Your Subscription**\n\n"
    message += Messages.plans_list(plans)
    
    keyboard = Keyboards.plans(plans) if plans else Keyboards.welcome()
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
