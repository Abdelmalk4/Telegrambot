"""
Gatekeeper handler for ChatJoinRequests.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from utils.messages import Messages
from utils.keyboards import Keyboards

logger = logging.getLogger(__name__)


async def chat_join_request_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle incoming join requests to channels/groups."""
    request = update.chat_join_request
    user = request.from_user
    chat = request.chat
    
    logger.info(f"Join request from {user.id} (@{user.username}) for chat {chat.id} ({chat.title})")
    
    # Get subscriber from DB
    subscriber = repo.get_subscriber_by_user_id(user.id)
    
    # Check if subscriber is active
    if subscriber and subscriber.status == SubscriberStatus.ACTIVE:
        try:
            # Grant access (Approve)
            await request.approve()
            logger.info(f"Approved join request for active subscriber {user.id}")
            
            # Optional: Notify user
            try:
                await context.bot.send_message(
                    chat_id=user.id,
                    text=f"✅ **Bento Gatekeeper:** Your request to join **{chat.title}** has been approved automatically! Welcome.",
                    parse_mode="Markdown"
                )
            except:
                pass
                
        except Exception as e:
            logger.error(f"Error approving join request for {user.id}: {e}")
    else:
        try:
            # Decline access
            await request.decline()
            logger.info(f"Declined join request for non-active user {user.id}")
            
            # Notify user about how to subscribe
            try:
                plans = repo.get_active_plans()
                await context.bot.send_message(
                    chat_id=user.id,
                    text=f"⚠️ **Access Denied**\n\n"
                         f"You attempted to join **{chat.title}**, but you don't have an active subscription.\n\n"
                         f"Please subscribe to one of our plans below to gain access:",
                    reply_markup=Keyboards.plans(plans) if plans else Keyboards.welcome(),
                    parse_mode="Markdown"
                )
            except:
                pass
                
        except Exception as e:
            logger.error(f"Error declining join request for {user.id}: {e}")
