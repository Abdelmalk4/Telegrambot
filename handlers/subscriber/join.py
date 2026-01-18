"""
Handler for /join command - get access links.
"""

import json
from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from services.access_control import refresh_access_links
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def join_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /join command."""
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
    
    if not subscriber or subscriber.status != SubscriberStatus.ACTIVE:
        await update.message.reply_text(
            Messages.access_denied(),
            reply_markup=Keyboards.welcome(),
            parse_mode="Markdown"
        )
        return
    
    await _send_access_links(update.message.reply_text, subscriber, context.bot)


async def get_access_links_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle get_access_links callback."""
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
    
    if not subscriber or subscriber.status != SubscriberStatus.ACTIVE:
        await query.edit_message_text(
            Messages.access_denied(),
            reply_markup=Keyboards.welcome(),
            parse_mode="Markdown"
        )
        return
    
    await _send_access_links(query.edit_message_text, subscriber, context.bot)


async def _send_access_links(send_func, subscriber, bot):
    """Generate and send access links."""
    # Use centralized service to get/refresh links (includes membership check)
    links = await refresh_access_links(subscriber, bot)
    
    if not links:
        await send_func(
            "🔗 **Access Links**\n\n"
            "No channels or groups are configured yet or available.\n"
            "Please contact support if you believe this is an error.",
            reply_markup=Keyboards.support(),
            parse_mode="Markdown"
        )
        return
    
    message = Messages.access_links(links, subscriber.subscription_expiry)
    
    # Only include actual links in the keyboard (exclude #ALREADY_MEMBER)
    actual_links = [(name, link) for name, link in links if link != "#ALREADY_MEMBER"]
    keyboard = Keyboards.access_links(actual_links)
    
    await send_func(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown",
        disable_web_page_preview=True
    )
