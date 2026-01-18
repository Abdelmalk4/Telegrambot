"""
Auditor handler for monitoring membership and manual sweeps.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from services.access_control import revoke_subscriber_access
from utils.admin import is_admin

logger = logging.getLogger(__name__)


async def handle_chat_member_updated(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Monitor membership changes and kick unauthorized joiners."""
    result = update.chat_member
    if not result:
        return
        
    chat = result.chat
    user = result.from_user
    new_status = result.new_chat_member.status
    old_status = result.old_chat_member.status
    
    # We only care when someone becomes a 'member' or 'restricted' (joined)
    # statuses: member, administrator, creator, left, kicked, restricted
    if new_status in ["member", "restricted"] and old_status in ["left", "kicked"]:
        logger.info(f"User {user.id} joined {chat.id} ({chat.title}). Verifying...")
        
        subscriber = repo.get_subscriber_by_user_id(user.id)
        
        if not subscriber or subscriber.status != SubscriberStatus.ACTIVE:
            logger.warning(f"Unauthorized join detected! User {user.id} is not active. Kicking...")
            try:
                # Kick immediately
                await context.bot.ban_chat_member(chat_id=chat.id, user_id=user.id)
                await context.bot.unban_chat_member(chat_id=chat.id, user_id=user.id, only_if_banned=True)
                
                # Notify user
                try:
                    await context.bot.send_message(
                        chat_id=user.id,
                        text=f"⚠️ **Access Revoked:** You joined **{chat.title}** without an active subscription and have been removed.",
                        parse_mode="Markdown"
                    )
                except:
                    pass
            except Exception as e:
                logger.error(f"Failed to kick unauthorized user {user.id}: {e}")
        else:
            # User is active and joined successfully.
            # Mark the access grant as joined in the database.
            grants = repo.get_subscriber_access_grants(subscriber.id)
            for grant in grants:
                if grant.resource_id == str(chat.id) and not grant.joined:
                    repo.mark_access_joined(grant.id)
                    logger.info(f"Marked access grant {grant.id} as joined for user {user.id} in {chat.id}")
                    break


async def audit_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Manual sweep of all subscribers against all configured channels."""
    if not is_admin(update.effective_user.id):
        return
        
    await update.message.reply_text("🔍 **Starting Security Audit...**\nThis may take a moment.")
    
    # Get all subscribers
    subscribers = repo.get_all_subscribers()
    
    expired_kicked = 0
    errors = 0
    
    for sub in subscribers:
        # If not active, ensure they are NOT in any channel
        if sub.status != SubscriberStatus.ACTIVE:
            try:
                revoked = await revoke_subscriber_access(sub, context.bot)
                if revoked:
                    expired_kicked += 1
            except Exception as e:
                logger.error(f"Audit error for user {sub.user_id}: {e}")
                errors += 1
                
    await update.message.reply_text(
        f"✅ **Audit Complete**\n\n"
        f"👤 Subscribers checked: {len(subscribers)}\n"
        f"🚫 Unauthorized users removed: {expired_kicked}\n"
        f"⚠️ Errors: {errors}",
        parse_mode="Markdown"
    )
