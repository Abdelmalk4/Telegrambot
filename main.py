"""
VIP Telegram Subscription Bot - Main Entry Point

A subscription management bot for monetizing premium Telegram channels and groups.
"""

import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ChatJoinRequestHandler,
    ChatMemberHandler
)

from config import settings
from services.scheduler import setup_scheduler

# Import handlers
from handlers.subscriber.start import start_command, callback_back_to_start
from handlers.subscriber.plans import (
    plans_command, view_plans_callback, 
    select_plan_callback, confirm_plan_callback
)
from handlers.subscriber.payment import (
    pay_command, upload_proof_callback, handle_payment_proof, pay_with_stripe_callback
)
from handlers.subscriber.status import status_command, check_status_callback
from handlers.subscriber.join import join_command, get_access_links_callback
from handlers.subscriber.renew import renew_command, renew_callback
from handlers.subscriber.support import help_command, support_command, support_callback
from handlers.subscriber.gatekeeper import chat_join_request_handler
from handlers.subscriber.broker import (
    broker_intro_callback, submit_broker_id_callback, handle_broker_id_input
)

from handlers.admin.panel import admin_command, admin_panel_callback
from utils.keyboards import Keyboards
from utils.admin import is_admin
from handlers.admin.pending import (
    pending_payments_callback, view_proof_callback,
    approve_payment_callback, reject_payment_callback, reject_reason_callback
)
from handlers.admin.subscribers import (
    admin_subscribers_callback, subscriber_details_callback, revoke_access_callback
)
from handlers.admin.plans_mgmt import (
    admin_plans_callback, add_plan_callback, 
    edit_plan_callback, modify_plan_callback, delete_plan_callback, 
    toggle_plan_callback, handle_plan_input
)
from handlers.admin.settings import (
    admin_settings_callback,
    settings_channels_callback,
    settings_admins_callback,
    settings_payments_callback
)
from handlers.admin.broadcast import (
    admin_broadcast_callback, broadcast_send_callback, handle_broadcast_message,
    announce_command
)
from handlers.admin.stats import admin_stats_callback
from handlers.admin.auditor import handle_chat_member_updated, audit_command
from handlers.admin.broker_mgmt import (
    admin_broker_pending_callback, broker_review_callback, 
    approve_broker_callback, reject_broker_callback, handle_broker_rejection
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, settings.log_level.upper(), logging.INFO)
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Start the bot."""
    logger.info("Starting VIP Telegram Subscription Bot...")
    
    # Create application
    application = Application.builder().token(settings.telegram_bot_token).build()
    
    # ========================================================================
    # Subscriber Command Handlers
    # ========================================================================
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("plans", plans_command))
    application.add_handler(CommandHandler("subscribe", plans_command))  # Alias
    application.add_handler(CommandHandler("pay", pay_command))
    application.add_handler(CommandHandler("status", status_command))
    application.add_handler(CommandHandler("join", join_command))
    application.add_handler(CommandHandler("renew", renew_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("support", support_command))
    
    # ========================================================================
    # Admin Command Handlers
    # ========================================================================
    # ========================================================================
    # Admin Command Handlers
    # ========================================================================
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("announce", announce_command))
    application.add_handler(CommandHandler("audit", audit_command))
    
    # ========================================================================
    # Callback Query Handlers (Inline Keyboard)
    # ========================================================================
    
    # Subscriber callbacks
    application.add_handler(CallbackQueryHandler(callback_back_to_start, pattern="^back_to_start$"))
    application.add_handler(CallbackQueryHandler(view_plans_callback, pattern="^view_plans$"))
    application.add_handler(CallbackQueryHandler(select_plan_callback, pattern="^select_plan:"))
    application.add_handler(CallbackQueryHandler(confirm_plan_callback, pattern="^confirm_plan:"))
    application.add_handler(CallbackQueryHandler(upload_proof_callback, pattern="^upload_proof:"))
    application.add_handler(CallbackQueryHandler(pay_with_stripe_callback, pattern="^pay_stripe:"))
    application.add_handler(CallbackQueryHandler(check_status_callback, pattern="^check_status$"))
    application.add_handler(CallbackQueryHandler(get_access_links_callback, pattern="^get_access_links$"))
    application.add_handler(CallbackQueryHandler(renew_callback, pattern="^renew$"))
    application.add_handler(CallbackQueryHandler(support_callback, pattern="^support$"))
    
    # Admin callbacks
    application.add_handler(CallbackQueryHandler(admin_panel_callback, pattern="^admin_panel$"))
    application.add_handler(CallbackQueryHandler(pending_payments_callback, pattern="^admin_pending$"))
    application.add_handler(CallbackQueryHandler(view_proof_callback, pattern="^view_proof:"))
    application.add_handler(CallbackQueryHandler(approve_payment_callback, pattern="^approve_payment:"))
    application.add_handler(CallbackQueryHandler(reject_payment_callback, pattern="^reject_payment:"))
    application.add_handler(CallbackQueryHandler(reject_reason_callback, pattern="^reject_reason:"))
    application.add_handler(CallbackQueryHandler(admin_subscribers_callback, pattern="^admin_subscribers$"))
    application.add_handler(CallbackQueryHandler(subscriber_details_callback, pattern="^subscriber_details:"))
    application.add_handler(CallbackQueryHandler(revoke_access_callback, pattern="^revoke_sub:"))
    application.add_handler(CallbackQueryHandler(admin_plans_callback, pattern="^admin_plans$"))
    application.add_handler(CallbackQueryHandler(add_plan_callback, pattern="^add_plan$"))
    application.add_handler(CallbackQueryHandler(edit_plan_callback, pattern="^edit_plan:"))
    application.add_handler(CallbackQueryHandler(modify_plan_callback, pattern="^modify_plan:"))
    application.add_handler(CallbackQueryHandler(delete_plan_callback, pattern="^delete_plan:"))
    application.add_handler(CallbackQueryHandler(toggle_plan_callback, pattern="^toggle_plan:"))
    application.add_handler(CallbackQueryHandler(admin_settings_callback, pattern="^admin_settings$"))
    application.add_handler(CallbackQueryHandler(settings_channels_callback, pattern="^settings_channels$"))
    application.add_handler(CallbackQueryHandler(settings_admins_callback, pattern="^settings_admins$"))
    application.add_handler(CallbackQueryHandler(settings_payments_callback, pattern="^settings_payments$"))
    application.add_handler(CallbackQueryHandler(admin_broadcast_callback, pattern="^admin_broadcast$"))
    application.add_handler(CallbackQueryHandler(broadcast_send_callback, pattern="^broadcast_send$"))
    application.add_handler(CallbackQueryHandler(admin_stats_callback, pattern="^admin_stats$"))
    
    # Security & Gatekeeper Handlers
    application.add_handler(ChatJoinRequestHandler(chat_join_request_handler))
    application.add_handler(ChatMemberHandler(handle_chat_member_updated))
    
    # Broker ID Verification Handlers
    application.add_handler(CallbackQueryHandler(broker_intro_callback, pattern="^broker_intro$"))
    application.add_handler(CallbackQueryHandler(submit_broker_id_callback, pattern="^submit_broker_id$"))
    application.add_handler(CallbackQueryHandler(admin_broker_pending_callback, pattern="^admin_broker_pending$"))
    application.add_handler(CallbackQueryHandler(broker_review_callback, pattern="^broker_review:"))
    application.add_handler(CallbackQueryHandler(approve_broker_callback, pattern="^approve_broker:"))
    application.add_handler(CallbackQueryHandler(reject_broker_callback, pattern="^reject_broker:"))
    application.add_handler(CallbackQueryHandler(handle_broker_rejection, pattern="^br_rej:"))
    
    # Payment review callback (for viewing individual payments)
    async def payment_review_callback(update, context):
        query = update.callback_query
        await query.answer()
        payment_id = int(query.data.split(":")[1])
        
        from database.repository import repo
        from utils.keyboards import Keyboards
        from utils.messages import Messages
        
        payment = repo.get_payment_by_id(payment_id)
        if payment:
            subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
            message = Messages.payment_proof_view(payment, subscriber)
            await query.edit_message_text(
                message,
                reply_markup=Keyboards.payment_review(payment_id),
                parse_mode="Markdown"
            )
    
    application.add_handler(CallbackQueryHandler(payment_review_callback, pattern="^payment_review:"))
    
    # Support sub-callbacks
    async def support_email_callback(update, context):
        query = update.callback_query
        await query.answer()
        from config import settings
        await query.edit_message_text(
            f"📧 **Email Support**\n\n"
            f"Send your query to:\n`{settings.support_email}`\n\n"
            f"Response time: 24-48 hours",
            reply_markup=Keyboards.back_to_admin() if is_admin(update.effective_user.id) else Keyboards.support(),
            parse_mode="Markdown"
        )
    
    async def support_telegram_callback(update, context):
        query = update.callback_query
        await query.answer()
        from config import settings
        await query.edit_message_text(
            f"💬 **Telegram Support**\n\n"
            f"Contact: {settings.support_telegram}\n\n"
            f"Available: Mon-Fri, 9 AM - 5 PM UTC",
            reply_markup=Keyboards.back_to_admin() if is_admin(update.effective_user.id) else Keyboards.support(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(support_email_callback, pattern="^support_email$"))
    application.add_handler(CallbackQueryHandler(support_telegram_callback, pattern="^support_telegram$"))
    
    # Settings welcome callback
    async def settings_welcome_callback(update, context):
        query = update.callback_query
        await query.answer()
        if not is_admin(update.effective_user.id):
            return
        await query.edit_message_text(
            "💬 **Welcome Message**\n\n"
            "This is the message new subscribers see when they start the bot.\n\n"
            "Contact support to customize this message.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(settings_welcome_callback, pattern="^settings_welcome$"))
    
    # Broadcast edit callback
    async def broadcast_edit_callback(update, context):
        query = update.callback_query
        await query.answer()
        context.user_data["awaiting_broadcast"] = True
        await query.edit_message_text(
            "📝 **Edit Broadcast Message**\n\n"
            "Type your new message below:",
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(broadcast_edit_callback, pattern="^broadcast_edit$"))
    
    # Extend subscription callback (placeholder)
    async def extend_sub_callback(update, context):
        query = update.callback_query
        await query.answer()
        subscriber_id = int(query.data.split(":")[1])
        await query.edit_message_text(
            f"🔄 **Extend Subscription**\n\n"
            f"This feature is coming soon!\n\n"
            f"In the meantime, ask the subscriber to renew through the normal payment process.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(extend_sub_callback, pattern="^extend_sub:"))
    
    # Add note callback (placeholder)
    async def add_note_callback(update, context):
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            f"📝 **Add Note**\n\n"
            f"Notes feature coming soon!",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(add_note_callback, pattern="^add_note:"))
    
    # Filter subscribers callback (placeholder)
    async def filter_subs_callback(update, context):
        query = update.callback_query
        await query.answer()
        filter_type = query.data.split(":")[1]
        await query.edit_message_text(
            f"👥 **Subscribers - {filter_type.replace('_', ' ').title()}**\n\n"
            f"Filter feature coming soon!",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(filter_subs_callback, pattern="^filter_subs:"))
    
    # Add channel callback
    async def add_channel_callback(update, context):
        query = update.callback_query
        await query.answer()
        context.user_data["awaiting_channel"] = True
        await query.edit_message_text(
            "➕ **Add Channel/Group**\n\n"
            "Please **send the Chat ID** (e.g., `-100123456789`) of the channel or group.\n\n"
            "💡 **For Private Groups/Channels:**\n"
            "1. Add this bot as an Admin there first.\n"
            "2. Use a bot like `@userinfobot` or `@GetChatID_Bot` to get the ID if you don't have it.\n"
            "3. Make sure the ID starts with a minus sign `-`.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    
    application.add_handler(CallbackQueryHandler(add_channel_callback, pattern="^add_channel$"))
    
    # Noop callback (for pagination display)
    async def noop_callback(update, context):
        query = update.callback_query
        await query.answer()
    
    application.add_handler(CallbackQueryHandler(noop_callback, pattern="^noop$"))
    
    # ========================================================================
    # Message Handlers (for file uploads and text input)
    # ========================================================================
    
    # Photo/document uploads for payment proofs
    application.add_handler(MessageHandler(
        filters.PHOTO | filters.Document.ALL,
        handle_payment_proof
    ))
    
    
    # Text message handler for wizard inputs
    async def handle_text_input(update: Update, context):
        """Route text messages to appropriate handlers based on state."""
        from database.repository import repo
        from database.models import SubscriberStatus
        from utils.keyboards import Keyboards
        from utils.messages import Messages
        from utils.admin import is_admin
        
        if not context.user_data:
            return

        # Global cancel handler for stateful inputs
        if update.message.text and update.message.text.strip() == "/cancel":
            # Clear all potential states
            context.user_data["adding_plan"] = False
            context.user_data["awaiting_broadcast"] = False
            context.user_data["awaiting_rejection_reason"] = None
            context.user_data["awaiting_channel"] = False
            
            await update.message.reply_text(
                "❌ **Action Cancelled**\n\nReturning to main menu.",
                reply_markup=Keyboards.back_to_admin(),
                parse_mode="Markdown"
            )
            return
        
        # Pass to specific handlers based on state
        if await handle_broadcast_message(update, context):
            return
        if await handle_plan_input(update, context):
            return
        if await handle_broker_id_input(update, context):
            return
        
        # Handle channel/group ID or Username input
        if context.user_data.get("awaiting_channel") and update.message.text:
            if not is_admin(update.effective_user.id):
                return
            
            input_text = update.message.text.strip()
            # Check if it's an ID (numeric, possibly negative) or a username (starts with @)
            is_id = input_text.isdigit() or (input_text.startswith('-') and input_text[1:].isdigit())
            is_username = input_text.startswith('@') and len(input_text) > 1
            
            if is_id or is_username:
                context.user_data["awaiting_channel"] = False
                
                try:
                    # Convert to int if it's an ID for better compatibility
                    lookup_val = int(input_text) if is_id else input_text
                    chat = await context.bot.get_chat(lookup_val)
                    chat_id = str(chat.id)
                    chat_name = chat.title or chat.username or "Unknown"
                    chat_type = "group" if "group" in chat.type else "channel"
                    
                    # Get existing channels
                    import json
                    channels_json = repo.get_setting("channels_groups")
                    try:
                        channels = json.loads(channels_json) if channels_json else []
                    except json.JSONDecodeError:
                        channels = []
                    
                    # Check if already exists
                    for ch in channels:
                        if ch.get("id") == chat_id:
                            await update.message.reply_text(
                                f"⚠️ **Already Added**\n\n"
                                f"**{chat_name}** is already in your list.",
                                reply_markup=Keyboards.back_to_admin(),
                                parse_mode="Markdown"
                            )
                            return
                    
                    # Add new channel
                    channels.append({
                        "id": chat_id,
                        "name": chat_name,
                        "type": chat_type,
                        "enabled": True
                    })
                    
                    # Save to database
                    repo.update_setting("channels_groups", json.dumps(channels))
                    
                    from telegram.helpers import escape_markdown
                    escaped_name = escape_markdown(chat_name, version=2)
                    
                    await update.message.reply_text(
                        f"✅ **Channel Added Successfully\\!**\n\n"
                        f"**ID:** `{chat_id}`\n"
                        f"**Name:** {escaped_name}\n"
                        f"**Type:** {chat_type.title()}\n\n"
                        f"Subscribers can now receive access links to this {chat_type}\\.",
                        reply_markup=Keyboards.back_to_admin(),
                        parse_mode="MarkdownV2"
                    )
                except Exception as e:
                    error_msg = str(e)
                    
                    # Provide more helpful hints for common errors
                    hint = ""
                    if "Chat not found" in error_msg:
                        hint = "\n\n💡 Tip: Make sure the bot is already an Admin in that group/channel, otherwise it cannot access its information by ID."
                    
                    # Send as plain text to avoid any parsing errors
                    await update.message.reply_text(
                        f"❌ Error adding channel\n\n"
                        f"Could not fetch chat info for {input_text}. {hint}\n\n"
                        f"Error: {error_msg}",
                        reply_markup=Keyboards.back_to_admin()
                    )
                return
            else:
                await update.message.reply_text(
                    "❌ **Invalid Format**\n\n"
                    "Please send a valid **Chat ID** (e.g., `-100123456789`) or **Username** (e.g., `@MyChannel`).",
                    reply_markup=Keyboards.back_to_admin(),
                    parse_mode="Markdown"
                )
                return
        
        # Handle custom rejection reason (this remains a direct check)
        if context.user_data.get("awaiting_rejection_reason"):
            payment_id = context.user_data.get("awaiting_rejection_reason")
            reason = update.message.text.strip()
            context.user_data["awaiting_rejection_reason"] = None
            
            if not is_admin(update.effective_user.id):
                return
            
            payment = repo.get_payment_by_id(payment_id)
            if payment:
                subscriber = repo.get_subscriber_by_id(payment.subscriber_id)
                repo.reject_payment(payment_id, update.effective_user.id, reason)
                repo.update_subscriber(subscriber.id, status=SubscriberStatus.INACTIVE.value)
                
                # Notify subscriber
                try:
                    await context.bot.send_message(
                        chat_id=subscriber.user_id,
                        text=Messages.rejection_notification(payment, reason),
                        parse_mode="Markdown"
                    )
                except:
                    pass
                
                await update.message.reply_text(
                    Messages.payment_rejected(payment, subscriber, reason),
                    reply_markup=Keyboards.back_to_admin(),
                    parse_mode="Markdown"
                )
    
    application.add_handler(MessageHandler(
        filters.TEXT | filters.COMMAND,
        handle_text_input
    ))
    
    # ========================================================================
    # Setup Scheduled Jobs using python-telegram-bot's JobQueue
    # ========================================================================
    async def post_init(application):
        """Setup scheduled jobs after bot starts."""
        from services.scheduler import check_expired_subscriptions, send_renewal_reminders
        from datetime import time
        
        job_queue = application.job_queue
        
        # Check expired subscriptions every hour
        job_queue.run_repeating(
            lambda context: check_expired_subscriptions(context.bot),
            interval=3600,  # 1 hour in seconds
            first=10,  # First run after 10 seconds
            name="check_expired"
        )
        
        # Send renewal reminders daily at 10:00 UTC
        job_queue.run_daily(
            lambda context: send_renewal_reminders(context.bot),
            time=time(hour=10, minute=0),
            name="renewal_reminders"
        )
        
        logger.info("Scheduled jobs configured")
    
    application.post_init = post_init
    
    async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Log the error and send a telegram message to notify the developer."""
        logger.error(msg="Exception while handling an update:", exc_info=context.error)
        
        # Notify the user if possible
        if isinstance(update, Update) and update.effective_message:
            text = "❌ An internal error occurred. Our team has been notified."
            try:
                await update.effective_message.reply_text(text)
            except:
                pass

    application.add_error_handler(error_handler)

    # Stripe Connect Handlers
    from handlers.admin.stripe_connect import connect_stripe_command, connect_stripe_callback
    application.add_handler(CommandHandler("connect_stripe", connect_stripe_command))
    application.add_handler(CallbackQueryHandler(connect_stripe_callback, pattern="^connect_stripe$"))
    
    # ========================================================================
    # Start Bot & Web Server
    # ========================================================================
    logger.info("Bot is running. Press Ctrl+C to stop.")
    
    # Start web server in a separate thread
    import threading
    from server import start_server
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
