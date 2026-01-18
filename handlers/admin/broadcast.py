"""
Handler for broadcast messaging.
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def admin_broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle broadcast message initiation."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    subscribers = repo.get_active_subscribers()
    
    context.user_data["awaiting_broadcast"] = True
    
    await query.edit_message_text(
        f"📢 **Broadcast Message**\n\n"
        f"Send a message to all active subscribers ({len(subscribers)} users).\n\n"
        f"**Compose Message:**\n"
        f"Type your message below. You can include:\n"
        f"• Text formatting (bold, italic)\n"
        f"• Links\n"
        f"• Emojis\n\n"
        f"⚠️ Use responsibly. Spam may cause blocks.\n\n"
        f"Send /cancel to abort.",
        parse_mode="Markdown"
    )


async def broadcast_send_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle broadcast send confirmation."""
    query = update.callback_query
    await query.answer("Sending broadcast...")
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    broadcast_message = context.user_data.get("broadcast_message")
    
    if not broadcast_message:
        await query.edit_message_text(
            "❌ No message to send.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    subscribers = repo.get_active_subscribers()
    
    delivered = 0
    failed = 0
    blocked = 0
    
    # Send to all subscribers
    for subscriber in subscribers:
        try:
            await context.bot.send_message(
                chat_id=subscriber.user_id,
                text=broadcast_message,
                parse_mode="Markdown"
            )
            delivered += 1
        except Exception as e:
            if "blocked" in str(e).lower():
                blocked += 1
            else:
                failed += 1
    
    # Log action
    repo.log_admin_action(
        update.effective_user.id,
        "broadcast",
        {
            "total_recipients": len(subscribers),
            "delivered": delivered,
            "failed": failed,
            "blocked": blocked
        }
    )
    
    # Clear broadcast data
    context.user_data["awaiting_broadcast"] = False
    context.user_data["broadcast_message"] = None
    
    message = Messages.broadcast_complete(delivered, failed, blocked)
    
    await query.edit_message_text(
        message,
        reply_markup=Keyboards.back_to_admin(),
        parse_mode="Markdown"
    )


async def handle_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle incoming broadcast message text."""
    if not context.user_data.get("awaiting_broadcast"):
        return
    
    if not is_admin(update.effective_user.id):
        return
    
    text = update.message.text.strip()
    
    text = update.message.text.strip()
    
    # /cancel is handled globally in main.py
    
    # Store message and show preview
    context.user_data["broadcast_message"] = text
    
    subscribers = repo.get_active_subscribers()
    preview = Messages.broadcast_preview(text, len(subscribers))
    
    await update.message.reply_text(
        preview,
        reply_markup=Keyboards.broadcast_confirm(),
        parse_mode="Markdown"
    )


async def announce_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Send a targeted message to a specific chat ID.
    Usage: /announce <chat_id> <message>
    """
    if not is_admin(update.effective_user.id):
        return

    args = context.args
    if len(args) < 2:
        await update.message.reply_text(
            "⚠️ **Usage:** `/announce <chat_id> <message>`\n\n"
            "Example: `/announce -100123456789 Hello everyone!`",
            parse_mode="Markdown"
        )
        return

    chat_id = args[0]
    message = " ".join(args[1:])

    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text=message,
            parse_mode="Markdown"
        )
        await update.message.reply_text(
            f"✅ **Message Sent**\n\n"
            f"To: `{chat_id}`\n"
            f"Message: {message}",
            parse_mode="Markdown"
        )
        
        # Log action
        repo.log_admin_action(
            update.effective_user.id,
            "announce",
            {"target_chat_id": chat_id, "message_length": len(message)}
        )
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Failed to Send**\n\n"
            f"Error: {str(e)}\n\n"
            f"Make sure the bot is an admin in that group/channel or the chat ID is correct.",
            parse_mode="Markdown"
        )
