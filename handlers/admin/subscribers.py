"""
Handler for subscriber management.
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import SubscriberStatus
from services.access_control import revoke_subscriber_access
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def admin_subscribers_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle subscriber list display."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    subscribers = repo.get_active_subscribers()
    
    if not subscribers:
        await query.edit_message_text(
            "👥 **Active Subscribers**\n\n"
            "No active subscribers yet.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        return
    
    message = f"👥 **Active Subscribers ({len(subscribers)})**\n\n"
    
    buttons = []
    for i, sub in enumerate(subscribers[:10], 1):
        username = f"@{sub.username}" if sub.username else sub.first_name or f"User {sub.user_id}"
        days_left = 0
        if sub.subscription_expiry:
            from datetime import datetime
            days_left = (sub.subscription_expiry - datetime.utcnow()).days
        
        expiry_warn = " ⚠️" if days_left <= 7 else ""
        
        message += f"{i}. {username} - {days_left} days left{expiry_warn}\n"
        buttons.append([
            InlineKeyboardButton(
                f"👤 {username[:20]}",
                callback_data=f"subscriber_details:{sub.id}"
            )
        ])
    
    if len(subscribers) > 10:
        message += f"\n... and {len(subscribers) - 10} more"
    
    buttons.append([InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")])
    
    await query.edit_message_text(
        message,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )


async def subscriber_details_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle individual subscriber details view."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    subscriber_id = int(query.data.split(":")[1])
    subscriber = repo.get_subscriber_by_id(subscriber_id)
    
    if not subscriber:
        await query.edit_message_text(
            "❌ Subscriber not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    plan = None
    if subscriber.current_plan_id:
        plan = repo.get_plan_by_id(subscriber.current_plan_id)
    
    payments = repo.get_subscriber_payments(subscriber_id)
    
    from datetime import datetime
    days_left = 0
    if subscriber.subscription_expiry:
        days_left = (subscriber.subscription_expiry - datetime.utcnow()).days
    
    username = f"@{subscriber.username}" if subscriber.username else "N/A"
    name = f"{subscriber.first_name or ''} {subscriber.last_name or ''}".strip() or "N/A"
    
    message = f"""👤 **Subscriber Details**

**User Info:**
Name: {name}
Username: {username}
User ID: {subscriber.user_id}

**Subscription:**
💎 Plan: {plan.name if plan else 'N/A'}
📅 Start: {subscriber.subscription_start.strftime('%b %d, %Y') if subscriber.subscription_start else 'N/A'}
📅 Expiry: {subscriber.subscription_expiry.strftime('%b %d, %Y') if subscriber.subscription_expiry else 'N/A'}
⏰ Days Left: {days_left}
🟢 Status: {subscriber.status.value.title()}

**Payment History:**
"""
    
    for p in payments[:3]:
        status_emoji = {"approved": "✅", "rejected": "❌", "pending": "⏳"}.get(p.status.value, "❓")
        message += f"{status_emoji} PAY-{p.id} - ${p.amount_expected} ({p.status.value})\n"
    
    await query.edit_message_text(
        message,
        reply_markup=Keyboards.subscriber_actions(subscriber_id),
        parse_mode="Markdown"
    )


async def revoke_access_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle subscriber access revocation."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    admin_user_id = update.effective_user.id
    subscriber_id = int(query.data.split(":")[1])
    subscriber = repo.get_subscriber_by_id(subscriber_id)
    
    if not subscriber:
        await query.edit_message_text(
            "❌ Subscriber not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    try:
        # Revoke access
        await revoke_subscriber_access(subscriber, context.bot)
        
        # Update status
        repo.update_subscriber(
            subscriber_id,
            status=SubscriberStatus.EXPIRED.value
        )
        
        # Log action
        repo.log_admin_action(
            admin_user_id,
            "revoke_access",
            {"subscriber_id": subscriber_id},
            subscriber.user_id
        )
        
        # Notify subscriber
        try:
            await context.bot.send_message(
                chat_id=subscriber.user_id,
                text="⚠️ **Access Revoked**\n\n"
                     "Your VIP access has been revoked by an administrator.\n\n"
                     "If you believe this is an error, please contact /support",
                parse_mode="Markdown"
            )
        except Exception:
            pass
        
        await query.edit_message_text(
            f"✅ **Access Revoked**\n\n"
            f"Subscriber @{subscriber.username or subscriber.user_id} has been removed from all channels/groups.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error revoking access: {str(e)}",
            reply_markup=Keyboards.back_to_admin()
        )
