"""
Handler for /pay command and payment proof uploads.
"""


from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import stripe

from config import settings
from database.repository import repo
from database.models import PaymentCreate, PaymentStatus
from storage.supabase_storage import storage
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def pay_with_stripe_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle Pay with Stripe button click."""
    query = update.callback_query
    await query.answer()
    
    plan_id = int(query.data.split(":")[1])
    plan = repo.get_plan_by_id(plan_id)
    user = update.effective_user
    
    if not plan:
        await query.edit_message_text("❌ Plan not found.")
        return
        
    connected_account_id = repo.get_setting("stripe_connect_account_id")
    if not connected_account_id:
        await query.edit_message_text("⚠️ Stripe payments are currently unavailable.")
        return
        
    try:
        # Create Stripe Checkout Session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': plan.currency,
                    'product_data': {
                        'name': plan.name,
                        'description': f"{plan.duration_days} days access",
                    },
                    'unit_amount': int(plan.price * 100),  # Amount in cents
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=f"{settings.base_url}/stripe/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.base_url}/stripe/cancel",
            client_reference_id=str(user.id),
            stripe_account=connected_account_id,  # CRITICAL: Charge on behalf of connected account
            metadata={
                'user_id': str(user.id),
                'plan_id': str(plan.id),
                'telegram_username': user.username or ""
            }
        )
        
        keyboard = [[InlineKeyboardButton("💳 Click to Pay", url=session.url)]]
        
        await query.edit_message_text(
            f"✅ **Payment Link Generated**\n\n"
            f"Click the button below to pay **${plan.price}** securely via Stripe.\n"
            f"Access will be granted automatically upon success.",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await query.edit_message_text(f"❌ Payment init failed: {str(e)}")



async def pay_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /pay command - prompt for payment proof upload."""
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
    
    if not subscriber:
        await update.message.reply_text(
            "Please use /start first to begin the subscription process.",
            reply_markup=Keyboards.welcome()
        )
        return
    
    # Check if user has a pending payment
    pending_payment = repo.get_subscriber_pending_payment(subscriber.id)
    if pending_payment:
        await update.message.reply_text(
            Messages.status_pending(pending_payment),
            reply_markup=Keyboards.status_pending(),
            parse_mode="Markdown"
        )
        return
    
    # Check if user has selected a plan
    plan_id = context.user_data.get("selected_plan_id")
    if not plan_id:
        await update.message.reply_text(
            "Please select a plan first before uploading payment proof.",
            reply_markup=Keyboards.welcome()
        )
        return
    
    # Set awaiting payment proof flag
    context.user_data["awaiting_payment_proof"] = True
    
    await update.message.reply_text(
        "📤 **Please upload your payment receipt or screenshot.**\n\n"
        "Accepted formats: JPG, PNG, PDF (max 10MB)",
        parse_mode="Markdown"
    )


async def upload_proof_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle upload_proof callback button."""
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
    
    # Extract plan ID if provided
    parts = query.data.split(":")
    if len(parts) > 1:
        context.user_data["selected_plan_id"] = int(parts[1])
    
    # Set awaiting payment proof flag
    context.user_data["awaiting_payment_proof"] = True
    
    await query.edit_message_text(
        "📤 **Please upload your payment receipt or screenshot.**\n\n"
        "Accepted formats: JPG, PNG, PDF (max 10MB)\n\n"
        "Simply send the image or document as a reply.",
        parse_mode="Markdown"
    )


async def handle_payment_proof(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle incoming photo/document as payment proof."""
    user = update.effective_user
    
    # Check if we're expecting a payment proof
    if not context.user_data.get("awaiting_payment_proof"):
        return  # Ignore if not expecting proof
    
    # Get selected plan
    plan_id = context.user_data.get("selected_plan_id")
    if not plan_id:
        await update.message.reply_text(
            "Please select a plan first using /plans",
            reply_markup=Keyboards.welcome()
        )
        return
    
    plan = repo.get_plan_by_id(plan_id)
    if not plan:
        await update.message.reply_text(
            "The selected plan is no longer available. Please select another.",
            reply_markup=Keyboards.welcome()
        )
        context.user_data["awaiting_payment_proof"] = False
        return
    
    # Get subscriber
    subscriber = repo.get_or_create_subscriber(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    # Check for existing pending payment
    pending_payment = repo.get_subscriber_pending_payment(subscriber.id)
    if pending_payment:
        await update.message.reply_text(
            Messages.duplicate_payment(),
            reply_markup=Keyboards.status_pending(),
            parse_mode="Markdown"
        )
        context.user_data["awaiting_payment_proof"] = False
        return
    
    # Get file info
    if update.message.photo:
        # Photo - get highest resolution
        file_obj = update.message.photo[-1]
        file_name = f"photo_{file_obj.file_id}.jpg"
    elif update.message.document:
        file_obj = update.message.document
        file_name = file_obj.file_name or f"document_{file_obj.file_id}"
    else:
        await update.message.reply_text(
            Messages.payment_error("Please send an image or PDF document."),
            parse_mode="Markdown"
        )
        return
    
    # Validate file size
    if file_obj.file_size and file_obj.file_size > 10 * 1024 * 1024:
        await update.message.reply_text(
            Messages.payment_error("File too large. Maximum size is 10MB."),
            parse_mode="Markdown"
        )
        return
    
    # Send "processing" message
    processing_msg = await update.message.reply_text("⏳ Processing your payment proof...")
    
    try:
        # Download file from Telegram
        file = await file_obj.get_file()
        file_bytes = await file.download_as_bytearray()
        
        # Create a temporary payment ID for storage path
        temp_payment_id = int(context.user_data.get("temp_payment_id", 0)) + 1
        context.user_data["temp_payment_id"] = temp_payment_id
        
        # Upload to Supabase Storage
        success, result, file_hash = await storage.upload_payment_proof(
            bytes(file_bytes),
            user.id,
            temp_payment_id,
            file_name
        )
        
        if not success:
            await processing_msg.edit_text(
                Messages.payment_error(result),
                parse_mode="Markdown"
            )
            return
        
        # Check for duplicate proof
        if repo.check_duplicate_proof(file_hash):
            await processing_msg.edit_text(
                Messages.duplicate_payment(),
                reply_markup=Keyboards.status_pending(),
                parse_mode="Markdown"
            )
            context.user_data["awaiting_payment_proof"] = False
            return
        
        # Create payment record
        payment_data = PaymentCreate(
            subscriber_id=subscriber.id,
            plan_id=plan.id,
            plan_snapshot=plan.to_snapshot(),
            amount_expected=plan.price,
            currency=plan.currency,
            proof_file_path=result,  # Storage path
            proof_file_hash=file_hash
        )
        
        payment = repo.create_payment(payment_data)
        
        # Update subscriber info (preserve ACTIVE status if renewing)
        updates = {"last_payment_id": payment.id}
        if subscriber.status != "active":
            updates["status"] = "pending"
            
        repo.update_subscriber(subscriber.id, **updates)
        
        # Clear awaiting flag and plan selection
        context.user_data["awaiting_payment_proof"] = False
        
        # Send confirmation
        await processing_msg.edit_text(
            Messages.payment_received(payment.id),
            reply_markup=Keyboards.payment_submitted(),
            parse_mode="Markdown"
        )
        
    except Exception as e:
        await processing_msg.edit_text(
            Messages.payment_error(f"An error occurred: {str(e)}"),
            parse_mode="Markdown"
        )
