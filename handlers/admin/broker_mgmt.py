"""
Admin handler for Broker ID verification management.
"""

import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import PaymentStatus, Plan
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin
from services.access_control import activate_subscription

logger = logging.getLogger(__name__)


async def admin_broker_pending_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show queue of pending broker ID verifications."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return

    requests = repo.get_pending_broker_requests()
    
    if not requests:
        await query.message.edit_text(
            "✅ **No pending broker verifications!**\nAll IDs have been processed.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        return

    text = Messages.pending_broker_header(len(requests))
    
    # Show first 5 requests (for simplicity, pagination can be added)
    for i, req in enumerate(requests[:5], 1):
        subscriber = repo.get_subscriber_by_id(req.subscriber_id)
        text += Messages.broker_item(req, subscriber, i)
        text += f"[ Review BR-{req.id} ]\n\n"
        
    # For now, let's just use a simple selection mechanism or just the first one
    # In a real app, we'd have a list of buttons. Let's make buttons for the first few.
    buttons = []
    for req in requests[:8]:
        buttons.append([InlineKeyboardButton(f"Review BR-{req.id}", callback_data=f"broker_review:{req.id}")])
    
    buttons.append([InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")])
    
    await query.message.edit_text(
        text=text,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )


async def broker_review_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show details and actions for a specific broker request."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return

    request_id = int(query.data.split(":")[1])
    request = repo.get_broker_request_by_id(request_id)
    
    if not request:
        await query.message.edit_text("❌ Request not found.")
        return
        
    subscriber = repo.get_subscriber_by_id(request.subscriber_id)
    username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name
    
    text = f"""🤝 **Broker ID Review - BR-{request.id}**

👤 **User:** {username} (ID: {subscriber.user_id})
🆔 **Trader ID:** `{request.broker_trader_id}`
📅 **Submitted:** {request.submitted_at.strftime('%Y-%m-%d %H:%M')}

Please verify if this ID exists in your agency dashboard.
"""
    await query.message.edit_text(
        text=text,
        reply_markup=Keyboards.broker_review(request.id),
        parse_mode="Markdown"
    )


async def approve_broker_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Approve a broker ID and grant access."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return

    request_id = int(query.data.split(":")[1])
    request = repo.get_broker_request_by_id(request_id)
    
    if not request or request.status != PaymentStatus.PENDING:
        await query.message.edit_text("❌ Request already processed.")
        return
        
    # Approve in DB
    repo.approve_broker_request(request_id, query.from_user.id)
    
    # Grant access (Free 30 days)
    # We create a virtual plan for 30 days
    free_plan = Plan(
        name="Broker VIP Access",
        duration_days=30,
        price=0,
        currency="USD",
        description="Free access via broker verification."
    )
    
    subscriber = repo.get_subscriber_by_id(request.subscriber_id)
    try:
        # Activate subscription
        expiry_date = await activate_subscription(subscriber, free_plan, context.bot)
        
        # Log action
        repo.log_admin_action(
            admin_user_id=query.from_user.id,
            action_type="approve_broker",
            target_user_id=subscriber.user_id,
            action_details={"request_id": request_id, "trader_id": request.broker_trader_id}
        )
        
        await query.message.edit_text(
            f"✅ **ID Approved!**\nSubscriber {subscriber.user_id} has been granted 30 days VIP access.",
            reply_markup=Keyboards.back_to_admin()
        )
        
    except Exception as e:
        logger.error(f"Error activating broker subscription: {e}")
        await query.message.edit_text(f"⚠️ Approved ID but failed to activate access: {e}")


async def reject_broker_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show rejection reasons for broker request."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return

    request_id = int(query.data.split(":")[1])
    await query.message.edit_text(
        "❌ **Reject Broker Request**\nSelect a reason for rejection:",
        reply_markup=Keyboards.broker_rejection_reasons(request_id),
        parse_mode="Markdown"
    )


async def handle_broker_rejection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Commit the rejection with the selected reason."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        return

    # Callback data format: br_rej:reason:request_id
    parts = query.data.split(":")
    reason_code = parts[1]
    request_id = int(parts[2])
    
    reasons_map = {
        "not_found": "ID not found under our agency link. Please ensure you used our registration link.",
        "no_activity": "Account has no trading activity or minimum deposit.",
        "already_used": "This Trader ID has already been used for another account.",
        "custom": "Please contact support for more details."
    }
    
    reason = reasons_map.get(reason_code, "Verification failed.")
    
    if reason_code == "custom":
        # Handle custom reason (for now just using a default, or we could ask for input)
        # To keep it simple, we'll just use the default.
        pass

    request = repo.reject_broker_request(request_id, query.from_user.id, reason)
    subscriber = repo.get_subscriber_by_id(request.subscriber_id)
    
    # Notify user
    try:
        await context.bot.send_message(
            chat_id=subscriber.user_id,
            text=f"❌ **Broker Verification Failed**\n\n**Reason:** {reason}\n\nPlease check and resubmit or contact support.",
            parse_mode="Markdown"
        )
    except:
        pass
        
    await query.message.edit_text(
        f"❌ **Request Rejected**\nSubscriber has been notified.",
        reply_markup=Keyboards.back_to_admin()
    )
