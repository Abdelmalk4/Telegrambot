"""
Handler for bot settings.
"""

import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database.repository import repo
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def admin_settings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle settings menu display."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    await query.edit_message_text(
        "⚙️ **Bot Settings & Configuration**\n\n"
        "Select a category to configure:",
        reply_markup=Keyboards.admin_settings_menu(),
        parse_mode="Markdown"
    )


async def settings_channels_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle channels/groups settings."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    channels_json = repo.get_setting("channels_groups")
    
    try:
        channels = json.loads(channels_json) if channels_json else []
    except json.JSONDecodeError:
        channels = []
    
    message = "📺 **Channels & Groups Access Control**\n\n"
    
    if channels:
        message += f"**Configured Resources ({len(channels)}):**\n\n"
        for ch in channels:
            status = "🟢 Enabled" if ch.get("enabled", True) else "🔴 Disabled"
            name = Messages._escape(ch.get('name', 'Unknown'))
            message += f"• **{name}**\n"
            message += f"  ID: {ch.get('id', 'N/A')}\n"
            message += f"  Status: {status}\n\n"
    else:
        message += "No channels or groups configured.\n\n"
        message += "To add a channel/group, send its Chat ID (e.g., -100...) or @username."
    
    buttons = [
        [InlineKeyboardButton("➕ Add Channel/Group", callback_data="add_channel")],
        [InlineKeyboardButton("⬅️ Back to Settings", callback_data="admin_settings")],
    ]
    
    await query.edit_message_text(
        message,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )


async def settings_admins_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle authorized admins settings."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    from config import settings
    
    admin_ids = settings.admin_ids
    
    message = "🔐 **Authorized Admins**\n\n"
    message += f"**Current Admins ({len(admin_ids)}):**\n\n"
    
    for i, admin_id in enumerate(admin_ids, 1):
        message += f"{i}. Admin #{i}\n"
    
    message += "\n📝 To add or remove admins, contact your developer."
    
    await query.edit_message_text(
        message,
        reply_markup=Keyboards.back_to_admin(),
        parse_mode="Markdown"
    )


async def settings_payments_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment methods settings."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    payment_info = repo.get_setting("payment_methods")
    
    message = "💳 **Payment Methods & Accounts**\n\n"
    
    if payment_info:
        try:
            info = json.loads(payment_info)
            message += "**Configured Payment Methods:**\n\n"
            for method, details in info.items():
                message += f"• **{method}:** {details}\n"
        except json.JSONDecodeError:
            message += payment_info
    else:
        message += "No payment methods configured.\n\n"
        message += "Payment instructions are shown to users when they select a plan."
    
    message += "\n\n📝 To update payment methods, contact your developer."
    
    message += "\n\n📝 To update payment methods, contact your developer."

    # Check for connected Stripe account
    stripe_account = repo.get_setting("stripe_connect_account_id")
    
    if stripe_account:
        message += f"\n\n✅ **Stripe Connected**\nAccount ID: `{stripe_account}`"
        connect_btn_text = "🔄 Reconnect Stripe Account"
    else:
        message += "\n\n⚠️ **Stripe Not Connected**"
        connect_btn_text = "🔗 Connect Stripe Account"

    buttons = [
        [InlineKeyboardButton(connect_btn_text, callback_data="connect_stripe")],
        [InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data="admin_panel")]
    ]
    
    await query.edit_message_text(
        message,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
