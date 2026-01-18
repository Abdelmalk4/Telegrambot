"""
Admin handler for Stripe Connect integration.
Allows admins to connect their Stripe account to the bot.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import urllib.parse

from config import settings
from utils.admin import is_admin
from utils.keyboards import Keyboards

async def connect_stripe_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Send the Stripe Connect OAuth link to the admin.
    """
    user = update.effective_user
    if not is_admin(user.id):
        return

    if not settings.stripe_client_id:
        await update.message.reply_text(
            "⚠️ **Stripe Not Configured**\n\n"
            "The `STRIPE_CLIENT_ID` environment variable is missing.",
            parse_mode="Markdown"
        )
        return

    # specific redirect uri
    redirect_uri = f"{settings.base_url}/stripe/callback"
    
    # Construct OAuth URL
    params = {
        "response_type": "code",
        "client_id": settings.stripe_client_id,
        "scope": "read_write",
        "redirect_uri": redirect_uri,
        "state": f"admin_{user.id}"  # Optional CSRF protection
    }
    
    auth_url = f"https://connect.stripe.com/oauth/authorize?{urllib.parse.urlencode(params)}"
    
    keyboard = [
        [InlineKeyboardButton("🔗 Connect Stripe Account", url=auth_url)],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]
    ]
    
    await update.message.reply_text(
        "💳 **Connect Stripe Payments**\n\n"
        "Click the button below to link your Stripe account.\n"
        "This will allow you to accept payments directly and automatically.\n\n"
        "1. You will be redirected to Stripe.\n"
        "2. Log in or create a new account.\n"
        "3. You will be redirected back here upon success.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def connect_stripe_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle callback for connect stripe button."""
    query = update.callback_query
    await query.answer()
    
    # Same logic as command, but editing message
    if not settings.stripe_client_id:
        await query.edit_message_text(
            "⚠️ **Stripe Not Configured**\n\n"
            "The `STRIPE_CLIENT_ID` environment variable is missing.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        return

    redirect_uri = f"{settings.base_url}/stripe/callback"
    
    params = {
        "response_type": "code",
        "client_id": settings.stripe_client_id,
        "scope": "read_write",
        "redirect_uri": redirect_uri,
        "state": f"admin_{update.effective_user.id}"
    }
    
    auth_url = f"https://connect.stripe.com/oauth/authorize?{urllib.parse.urlencode(params)}"
    
    keyboard = [
        [InlineKeyboardButton("🔗 Connect Stripe Account", url=auth_url)],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_panel")]
    ]
    
    await query.edit_message_text(
        "💳 **Connect Stripe Payments**\n\n"
        "Click the button below to link your Stripe account.\n"
        "This will allow you to accept payments directly and automatically.\n\n"
        "1. You will be redirected to Stripe.\n"
        "2. Log in or create a new account.\n"
        "3. You will be redirected back here upon success.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
