"""
Handler for analytics/stats display.
"""

from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ContextTypes

from database.repository import repo
from utils.messages import Messages
from utils.keyboards import Keyboards
from utils.admin import is_admin


async def admin_stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle stats/analytics display."""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text(Messages.admin_access_denied())
        return
    
    stats = repo.get_stats()
    
    # Get additional stats
    all_plans = repo.get_all_plans()
    active_plans = [p for p in all_plans if p.status.value == "active"]
    
    # Calculate plan distribution
    active_subs = repo.get_active_subscribers()
    plan_distribution = {}
    for sub in active_subs:
        plan_id = sub.current_plan_id
        if plan_id:
            plan = repo.get_plan_by_id(plan_id)
            if plan:
                plan_distribution[plan.name] = plan_distribution.get(plan.name, 0) + 1
    
    message = f"""📊 **Analytics Dashboard**

**Overview:**
👥 Active Subscribers: {stats.get('active_subscribers', 0)}
⏳ Pending Payments: {stats.get('pending_payments', 0)}
💰 This Month Revenue: ${stats.get('monthly_revenue', 0):.2f}
📅 Expiring This Week: {stats.get('expiring_this_week', 0)}

**Plans:**
📋 Active Plans: {len(active_plans)}
📊 Total Plans: {len(all_plans)}

**Subscriber Distribution:**
"""
    
    if plan_distribution:
        for plan_name, count in sorted(plan_distribution.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / len(active_subs) * 100) if active_subs else 0
            message += f"• {plan_name}: {count} ({percentage:.1f}%)\n"
    else:
        message += "No active subscriptions yet.\n"
    
    message += f"""
**System Status:**
🟢 Bot: Online
📅 Last Updated: {datetime.utcnow().strftime('%b %d, %Y %H:%M')} UTC"""
    
    try:
        await query.edit_message_text(
            message,
            reply_markup=Keyboards.back_to_admin(),
            parse_mode="Markdown"
        )
    except Exception as e:
        if "Message is not modified" not in str(e):
            raise e
