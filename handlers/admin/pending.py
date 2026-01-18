"""
Handler for pending payments queue.
"""

from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ContextTypes

from config import settings
from database.repository import repo
from database.models import SubscriberStatus
from storage.supabase_storage import storage
from services.access_control import activate_subscription
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def pending_payments_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle pending payments queue display."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    pending = repo.get_pending_payments()
    
    if not pending:
        await query.edit_message_text(
            "📋 **Pending Payments**\n\n"
            "✅ No pending payments! Queue is empty.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        return
    
    message = Messages.pending_payments_header(len(pending))
    
    # Show first 5 payments with action buttons
    for i, payment in enumerate(pending[:5], 1):
        subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
        if subscriber:
            message += "\n" + Messages.payment_item(payment, subscriber, i)
            message += f"\n[View Payment #{payment.id}]\n"
    
    if len(pending) > 5:
        message += f"\n... and {len(pending) - 5} more payments"
    
    # Create buttons for each payment
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = []
    for payment in pending[:5]:
        buttons.append([
            InlineKeyboardButton(
                f"Review #{payment.id}",
                callback_data=f"payment_review:{payment.id}"
            )
        ])
    buttons.append([InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")])
    
    buttons.append([InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")])
    
    # If the original message had a photo/document (proof), we can't edit text.
    # We should delete the proof message and send a new list.
    is_media_message = bool(query.message.photo or query.message.document)
    
    if is_media_message:
        await query.message.delete()
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=message,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )
    else:
        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode="Markdown"
        )


async def view_proof_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle view_proof callback - send payment proof image."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    payment_id = int(query.data.split(":")[1])
    payment = repo.get_payment_by_id(payment_id)
    
    if not payment:
        await query.edit_message_text(
            "❌ Payment not found.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        return
    
    subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
    
    # Send payment details
    message = Messages.payment_proof_view(payment, subscriber)
    
    # Try to get signed URL for the proof file
    try:
        proof_url = storage.get_signed_url(payment.proof_file_path, expires_in=3600)
        
        # Download and send the file
        file_bytes = await storage.download_file(payment.proof_file_path)
        if file_bytes:
            # Send the proof as a photo or document
            await query.message.reply_photo(
                photo=file_bytes,
                caption=message,
                reply_markup=Keyboards.payment_review(payment_id),
                parse_mode="Markdown"
            )
        else:
            await query.edit_message_text(
                message + f"\n\n📎 [View Proof]({proof_url})",
                reply_markup=Keyboards.payment_review(payment_id),
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
    except Exception as e:
        await query.edit_message_text(
            message + f"\n\n⚠️ Could not load proof file: {str(e)}",
            reply_markup=Keyboards.payment_review(payment_id),
            parse_mode="Markdown"
        )


async def approve_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment approval."""
    query = update.callback_query
    await query.answer("Processing approval...")
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    admin_user_id = update.effective_user.id
    payment_id = int(query.data.split(":")[1])
    payment = repo.get_payment_by_id(payment_id)
    
    if not payment:
        await query.edit_message_text(
            "❌ Payment not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    if payment.status.value != "pending":
        await query.edit_message_text(
            f"⚠️ This payment was already processed.\nStatus: {payment.status.value}",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
    plan = repo.get_plan_by_id(payment.plan_id)
    
    if not subscriber or not plan:
        await query.edit_message_text(
            "❌ Subscriber or plan not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    try:
        # Approve payment
        repo.approve_payment(payment_id, admin_user_id)
        
        # Activate subscription and notify user
        await activate_subscription(subscriber, plan, context.bot)
        
        # Log admin action
        repo.log_admin_action(
            admin_user_id,
            "approve_payment",
            {"payment_id": payment_id, "plan_id": plan.id},
            subscriber.user_id
        )
        
        # Show confirmation to admin
        message = Messages.payment_approved(payment, subscriber)
        
        # If the original message had a photo/document (proof), we can't edit text.
        # We should delete the proof message and send a new confirmation.
        is_media_message = bool(query.message.photo or query.message.document)
        
        if is_media_message:
            await query.message.delete()
            await context.bot.send_message(
                chat_id=query.message.chat_id,
                text=message,
                reply_markup=Keyboards.back_to_admin(),
                parse_mode="Markdown"
            )
        else:
            await query.edit_message_text(
                message,
                reply_markup=Keyboards.back_to_admin(),
                parse_mode="Markdown"
            )
        
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error approving payment: {str(e)}",
            reply_markup=Keyboards.back_to_admin()
        )


async def reject_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment rejection - show reason selection."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    payment_id = int(query.data.split(":")[1])
    payment = repo.get_payment_by_id(payment_id)
    
    if not payment:
        await query.edit_message_text(
            "❌ Payment not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
    
    text = (
        f"❌ **Reject Payment**\n\n"
        f"📋 Payment ID: PAY-{payment.id}\n"
        f"👤 Subscriber: @{subscriber.username or 'Unknown'}\n\n"
        f"Please select or enter rejection reason:"
    )

    is_media_message = bool(query.message.photo or query.message.document)

    if is_media_message:
        await query.message.delete()
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=text,
            reply_markup=Keyboards.rejection_reasons(payment_id),
            parse_mode="Markdown"
        )
    else:
        await query.edit_message_text(
            text,
            reply_markup=Keyboards.rejection_reasons(payment_id),
            parse_mode="Markdown"
        )


async def reject_reason_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle rejection reason selection."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    admin_user_id = update.effective_user.id
    parts = query.data.split(":")
    reason_key = parts[1]
    payment_id = int(parts[2])
    
    # Map reason keys to readable reasons
    reasons = {
        "amount_insufficient": "Amount insufficient",
        "proof_unclear": "Proof unclear/unreadable",
        "wrong_method": "Wrong payment method",
        "details_mismatch": "Transaction details don't match",
        "fraud": "Suspected fraud",
        "custom": None,  # Will require custom input
    }
    
    reason = reasons.get(reason_key, "Payment verification failed")
    
    if reason_key == "custom":
        # Store payment ID for custom reason input
        context.user_data["awaiting_rejection_reason"] = payment_id
        await query.edit_message_text(
            "✏️ **Enter Custom Rejection Reason**\n\n"
            "Please type your rejection reason:",
            parse_mode="Markdown"
        )
        return
    
    payment = repo.get_payment_by_id(payment_id)
    
    if not payment or payment.status.value != "pending":
        await query.edit_message_text(
            "❌ Payment not found or already processed.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
    
    try:
        # Reject payment
        repo.reject_payment(payment_id, admin_user_id, reason)
        
        # Update subscriber status back to inactive
        repo.update_subscriber(subscriber.id, status=SubscriberStatus.INACTIVE.value)
        
        # Log admin action
        repo.log_admin_action(
            admin_user_id,
            "reject_payment",
            {"payment_id": payment_id, "reason": reason},
            subscriber.user_id
        )
        
        # Notify subscriber
        try:
            notification = Messages.rejection_notification(payment, reason)
            await context.bot.send_message(
                chat_id=subscriber.user_id,
                text=notification,
                reply_markup=Keyboards.payment_submitted(),
                parse_mode="Markdown"
            )
        except Exception:
            pass  # Subscriber may have blocked bot
        
        message = Messages.payment_rejected(payment, subscriber, reason)
        
        await query.edit_message_text(
            message,
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await query.edit_message_text(
            f"❌ Error rejecting payment: {str(e)}",
            reply_markup=Keyboards.back_to_admin()
        )
