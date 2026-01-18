"""
Handler for /plans and /subscribe commands.
"""

from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def plans_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /plans command."""
    user = update.effective_user
    if is_admin(user.id):
        stats = repo.get_stats()
        await update.message.reply_text(
            Messages.admin_panel(stats),
            reply_markup=Keyboards.admin_panel(stats.get("pending_payments", 0)),
            parse_mode="Markdown"
        )
        return

    plans = repo.get_active_plans()
    
    message = Messages.plans_list(plans)
    keyboard = Keyboards.plans(plans) if plans else Keyboards.welcome()
    
    await update.message.reply_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def view_plans_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle view_plans callback."""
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

    plans = repo.get_active_plans()
    
    message = Messages.plans_list(plans)
    keyboard = Keyboards.plans(plans) if plans else Keyboards.welcome()
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def select_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan selection callback (select_plan:{plan_id})."""
    query = update.callback_query
    await query.answer()
    
    # Extract plan ID from callback data
    plan_id = int(query.data.split(":")[1])
    plan = repo.get_plan_by_id(plan_id)
    
    if not plan:
        await query.edit_message_text(
            "❌ This plan is no longer available. Please select another.",
            reply_markup=Keyboards.welcome()
        )
        return
    
    # Store selected plan in context for later use
    context.user_data["selected_plan_id"] = plan_id
    
    # Show payment instructions
    user = update.effective_user
    
    # Check if Stripe Connect is enabled
    stripe_account = repo.get_setting("stripe_connect_account_id")
    stripe_enabled = bool(stripe_account)
    
    message = Messages.payment_instructions(plan, user.id)
    keyboard = Keyboards.payment_instructions(plan_id, stripe_enabled=stripe_enabled)
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )


async def confirm_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan confirmation callback."""
    query = update.callback_query
    await query.answer()
    
    plan_id = int(query.data.split(":")[1])
    plan = repo.get_plan_by_id(plan_id)
    
    if not plan:
        await query.edit_message_text(
            "❌ This plan is no longer available.",
            reply_markup=Keyboards.welcome()
        )
        return
    
    # Store selected plan
    context.user_data["selected_plan_id"] = plan_id
    
    # Show payment instructions
    user = update.effective_user
    
    # Check if Stripe Connect is enabled
    stripe_account = repo.get_setting("stripe_connect_account_id")
    stripe_enabled = bool(stripe_account)
    
    message = Messages.payment_instructions(plan, user.id)
    keyboard = Keyboards.payment_instructions(plan_id, stripe_enabled=stripe_enabled)
    
    await query.edit_message_text(
        message,
        reply_markup=keyboard,
        parse_mode="Markdown"
    )
