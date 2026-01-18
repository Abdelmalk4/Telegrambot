"""
Handler for Broker ID submission flow.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

from database.repository import repo
from database.models import BrokerRequestCreate, PaymentStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin

logger = logging.getLogger(__name__)

# Conversation states
AWAITING_BROKER_ID = "AWAITING_BROKER_ID"


async def broker_intro_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show instructions for joining via broker."""
    query = update.callback_query
    await query.answer()

    # Redirect admin
    if is_admin(query.from_user.id):
        await query.message.edit_text(Messages.admin_panel(repo.get_stats()), reply_markup=Keyboards.admin_panel())
        return

    await query.message.edit_text(
        text=Messages.broker_intro(),
        reply_markup=Keyboards.broker_submission(),
        parse_mode="Markdown"
    )


async def submit_broker_id_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ask user to enter their Trader ID."""
    query = update.callback_query
    await query.answer()
    
    # Check if user already has a pending request
    subscriber = repo.get_or_create_subscriber(query.from_user.id)
    existing_request = repo.get_subscriber_broker_request(subscriber.id)
    
    if existing_request and existing_request.status == PaymentStatus.PENDING:
        await query.message.edit_text(
            text="⚠️ **Request already pending**\n\nYou already have a Trader ID submission under review. Please wait for our team to verify it.",
            reply_markup=Keyboards.status_pending(),
            parse_mode="Markdown"
        )
        return

    await query.message.edit_text(
        text="📝 **Submit Trader ID**\n\nPlease send your **numeric Trader ID** now.\n\n_Example: 12345678_",
        reply_markup=Keyboards.back_to_admin() if is_admin(query.from_user.id) else None, # Not really needed for admin but for safety
        parse_mode="Markdown"
    )
    
    # Set state
    context.user_data["state"] = AWAITING_BROKER_ID


async def handle_broker_id_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Process the submitted Trader ID."""
    user = update.effective_user
    text = update.message.text.strip()
    
    if context.user_data.get("state") != AWAITING_BROKER_ID:
        return False
        
    # Basic validation (numeric ID)
    if not text.isdigit():
        await update.message.reply_text(
            text=Messages.broker_error("Invalid Trader ID. Please enter numbers only."),
            parse_mode="Markdown"
        )
        return True
        
    try:
        subscriber = repo.get_or_create_subscriber(user.id)
        
        # Create request
        request_data = BrokerRequestCreate(
            subscriber_id=subscriber.id,
            broker_trader_id=text
        )
        new_request = repo.create_broker_request(request_data)
        
        # Clear state
        context.user_data["state"] = None
        
        # Success response
        await update.message.reply_text(
            text=Messages.broker_request_received(new_request.id),
            reply_markup=Keyboards.payment_submitted(),
            parse_mode="Markdown"
        )
        
        logger.info(f"Broker ID {text} submitted by {user.id}")
        return True
        
    except Exception as e:
        logger.error(f"Error submitting broker ID: {e}")
        await update.message.reply_text(Messages.error_generic(), parse_mode="Markdown")
        return True
