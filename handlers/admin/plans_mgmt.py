"""
Handler for plan management.
"""

from decimal import Decimal
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from database.repository import repo
from database.models import PlanCreate, PlanStatus
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.validators import Validators
from utils.admin import is_admin


async def admin_plans_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plans management display."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    plans = repo.get_all_plans()
    
    active_plans = [p for p in plans if p.status == PlanStatus.ACTIVE]
    inactive_plans = [p for p in plans if p.status == PlanStatus.INACTIVE]
    
    message = "💰 **Subscription Plans Management**\n\n"
    
    if active_plans:
        message += f"**Active Plans ({len(active_plans)}):**\n"
        for plan in active_plans:
            subs = len([s for s in repo.get_active_subscribers() if s.current_plan_id == plan.id])
            message += f"✅ {plan.name} - ${plan.price} ({plan.duration_days} days) - {subs} active\n"
    
    if inactive_plans:
        message += f"\n**Inactive Plans ({len(inactive_plans)}):**\n"
        for plan in inactive_plans:
            message += f"❌ {plan.name} - ${plan.price} ({plan.duration_days} days)\n"
    
    if not plans:
        message += "No plans configured. Add your first plan!"
    
    buttons = []
    for plan in plans[:6]:
        status_emoji = "🟢" if plan.status == PlanStatus.ACTIVE else "🔴"
        buttons.append([
            InlineKeyboardButton(
                f"{status_emoji} {plan.name}",
                callback_data=f"edit_plan:{plan.id}"
            )
        ])
    
    buttons.append([InlineKeyboardButton("➕ Add New Plan", callback_data="add_plan")])
    buttons.append([InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")])
    
    await query.edit_message_text(
        message,
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )


async def add_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Start add plan wizard - step 1: name."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    # Initialize plan creation state
    context.user_data["adding_plan"] = True
    context.user_data["plan_step"] = "name"
    context.user_data["new_plan"] = {}
    
    await query.edit_message_text(
        "➕ **Create New Subscription Plan**\n\n"
        "**Step 1 of 5:** Plan Name\n"
        "Enter a descriptive name (e.g., \"3 Month VIP\"):\n\n"
        "Send /cancel to abort.",
        parse_mode="Markdown"
    )


async def edit_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan edit/view."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    plan_id = int(query.data.split(":")[1])
    plan = repo.get_plan_by_id(plan_id)
    
    if not plan:
        await query.edit_message_text(
            "❌ Plan not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    active_subs = len([s for s in repo.get_active_subscribers() if s.current_plan_id == plan_id])
    status_emoji = "🟢" if plan.status == PlanStatus.ACTIVE else "🔴"
    
    message = f"""💎 **Plan Details**

**{plan.name}**

💰 Price: ${plan.price} {plan.currency}
📅 Duration: {plan.duration_days} days
{status_emoji} Status: {plan.status.value.title()}
👥 Active Subscribers: {active_subs}

📝 Description: {plan.description or 'N/A'}
📅 Created: {plan.created_at.strftime('%b %d, %Y') if plan.created_at else 'N/A'}"""
    
    msg_content = (
        message,
        Keyboards.plan_actions(plan_id, plan.status == PlanStatus.ACTIVE),
        "Markdown"
    )
    
    # Check if content is same to avoid BadRequest
    try:
        await query.edit_message_text(
            message,
            reply_markup=Keyboards.plan_actions(plan_id, plan.status == PlanStatus.ACTIVE),
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" in str(e):
            pass  # Ignore if content is same
        else:
            raise e


async def toggle_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Toggle plan active/inactive status."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    plan_id = int(query.data.split(":")[1])
    
    updated_plan = repo.toggle_plan_status(plan_id)
    
    if not updated_plan:
        await query.edit_message_text(
            "❌ Plan not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    status = "enabled" if updated_plan.status == PlanStatus.ACTIVE else "disabled"
    
    # Log action
    repo.log_admin_action(
        update.effective_user.id,
        "toggle_plan",
        {"plan_id": plan_id, "new_status": updated_plan.status.value}
    )
    
    await query.edit_message_text(
        f"✅ Plan **{updated_plan.name}** has been {status}.",
        reply_markup=Keyboards.back_to_admin(),
        parse_mode="Markdown"
    )


async def modify_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan modification menu."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    plan_id = int(query.data.split(":")[1])
    
    # For now, we'll just show a message. Ideally this would have options to edit Name, Price, etc.
    # To keep it simple and robust for this fix:
    await query.edit_message_text(
        "✏️ **Modify Plan**\n\n"
        "To update plan details (price, duration, name):\n"
        "1. Disable the current plan\n"
        "2. Create a NEW plan with the desired settings\n\n"
        "This ensures existing subscribers are not affected by price changes.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Back to Plan", callback_data=f"edit_plan:{plan_id}")]
        ]),
        parse_mode="Markdown"
    )


async def delete_plan_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan deletion."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    plan_id = int(query.data.split(":")[1])
    plan = repo.get_plan_by_id(plan_id)
    
    if not plan:
        await query.edit_message_text(
            "❌ Plan not found.",
            reply_markup=Keyboards.back_to_admin()
        )
        return
    
    # Check for active subscribers
    active_subs = [s for s in repo.get_active_subscribers() if s.current_plan_id == plan_id]
    
    if active_subs:
        await query.edit_message_text(
            f"❌ **Cannot Delete Plan**\n\n"
            f"There are **{len(active_subs)} active subscribers** on this plan.\n\n"
            f"You cannot delete a plan properly while users are subscribed to it.\n"
            f"Please disable the plan instead to prevent new signups.",
            reply_markup=Keyboards.plan_actions(plan_id, plan.status == PlanStatus.ACTIVE),
            parse_mode="Markdown"
        )
        return

    # Proceed with deletion (Soft Delete / Archive)
    success = repo.delete_plan(plan_id)
    
    if success:
        repo.log_admin_action(
            update.effective_user.id,
            "archive_plan",
            {"plan_id": plan_id, "plan_name": plan.name}
        )
        await query.edit_message_text(
            f"✅ Plan **{plan.name}** has been archived/deleted.",
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    else:
        await query.edit_message_text(
            "❌ Failed to delete plan.",
            reply_markup=Keyboards.plan_actions(plan_id, plan.status == PlanStatus.ACTIVE)
        )


async def handle_plan_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle plan creation wizard inputs."""
    if not context.user_data.get("adding_plan"):
        return
    
    if not is_admin(update.effective_user.id):
        return
    
    text = update.message.text.strip()
    
    text = update.message.text.strip()
    
    # /cancel is handled globally in main.py
    
    step = context.user_data.get("plan_step", "name")
    
    step = context.user_data.get("plan_step", "name")
    new_plan = context.user_data.get("new_plan", {})
    
    if step == "name":
        is_valid, result = Validators.validate_plan_name(text)
        if not is_valid:
            await update.message.reply_text(f"❌ {result}\n\nPlease try again:")
            return
        
        new_plan["name"] = result
        context.user_data["plan_step"] = "duration"
        await update.message.reply_text(
            f"✅ Plan Name: {result}\n\n"
            "**Step 2 of 5:** Duration\n"
            "Enter duration in days:",
            parse_mode="Markdown"
        )
    
    elif step == "duration":
        is_valid, result = Validators.validate_duration(text)
        if not is_valid:
            await update.message.reply_text(f"❌ {result}\n\nPlease try again:")
            return
        
        new_plan["duration_days"] = result
        context.user_data["plan_step"] = "price"
        await update.message.reply_text(
            f"✅ Duration: {result} days\n\n"
            "**Step 3 of 5:** Price\n"
            "Enter price amount (e.g., 29.99):",
            parse_mode="Markdown"
        )
    
    elif step == "price":
        is_valid, result = Validators.validate_price(text)
        if not is_valid:
            await update.message.reply_text(f"❌ {result}\n\nPlease try again:")
            return
        
        new_plan["price"] = result
        context.user_data["plan_step"] = "currency"
        await update.message.reply_text(
            f"✅ Price: ${result}\n\n"
            "**Step 4 of 5:** Currency\n"
            "Enter currency code (USD, EUR, GBP):",
            parse_mode="Markdown"
        )
    
    elif step == "currency":
        is_valid, result = Validators.validate_currency(text)
        if not is_valid:
            await update.message.reply_text(f"❌ {result}\n\nPlease try again:")
            return
        
        new_plan["currency"] = result
        context.user_data["plan_step"] = "description"
        await update.message.reply_text(
            f"✅ Currency: {result}\n\n"
            "**Step 5 of 5:** Description (optional)\n"
            "Enter what's included, or send /skip:",
            parse_mode="Markdown"
        )
    
    elif step == "description":
        if text != "/skip":
            new_plan["description"] = text
        
        # Create the plan
        try:
            plan = repo.create_plan(PlanCreate(**new_plan))
            
            repo.log_admin_action(
                update.effective_user.id,
                "create_plan",
                {"plan_id": plan.id, "plan_name": plan.name}
            )
            
            context.user_data["adding_plan"] = False
            
            await update.message.reply_text(
                f"✅ **Plan Created Successfully!**\n\n"
                f"💎 **{plan.name}**\n"
                f"   Duration: {plan.duration_days} days\n"
                f"   Price: ${plan.price} {plan.currency}\n"
                f"   Status: Active\n\n"
                f"This plan is now visible to all users.",
                reply_markup=Keyboards.back_to_admin(),
                parse_mode="Markdown"
            )
        except Exception as e:
            await update.message.reply_text(
                f"❌ Error creating plan: {str(e)}",
                reply_markup=Keyboards.back_to_admin()
            )
            context.user_data["adding_plan"] = False
    
    context.user_data["new_plan"] = new_plan
