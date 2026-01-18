"""
Inline keyboard builders for bot interactions.
"""

from typing import List, Optional
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from database.models import Plan


class Keyboards:
    """Factory for creating inline keyboards."""

    # ========================================================================
    # Subscriber Keyboards
    # ========================================================================

    @staticmethod
    def welcome() -> InlineKeyboardMarkup:
        """Welcome screen keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 View Available Plans", callback_data="view_plans")]
        ])

    @staticmethod
    def plans(plans: List[Plan]) -> InlineKeyboardMarkup:
        """Plan selection keyboard."""
        buttons = []
        for plan in plans:
            label = f"💎 {plan.name} - ${plan.price}"
            buttons.append([InlineKeyboardButton(label, callback_data=f"select_plan:{plan.id}")])
        
        # Add Broker ID option
        buttons.append([InlineKeyboardButton("🤝 Join Free via Broker ID", callback_data="broker_intro")])
        
        buttons.append([InlineKeyboardButton("⬅️ Back", callback_data="back_to_start")])
        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def payment_instructions(plan_id: int, stripe_enabled: bool = False) -> InlineKeyboardMarkup:
        """Payment instructions keyboard."""
        buttons = []
        if stripe_enabled:
            buttons.append([InlineKeyboardButton("💳 Pay with Stripe", callback_data=f"pay_stripe:{plan_id}")])
        
        buttons.append([InlineKeyboardButton("📤 Upload Payment Proof", callback_data=f"upload_proof:{plan_id}")])
        buttons.append([InlineKeyboardButton("⬅️ Back to Plans", callback_data="view_plans")])
        
        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def broker_submission() -> InlineKeyboardMarkup:
        """Broker ID submission keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Submit My Trader ID", callback_data="submit_broker_id")],
            [InlineKeyboardButton("⬅️ Back to Plans", callback_data="view_plans")],
        ])

    @staticmethod
    def payment_submitted() -> InlineKeyboardMarkup:
        """After payment submission keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📊 Check Status", callback_data="check_status")],
            [InlineKeyboardButton("💬 Need Help?", callback_data="support")],
        ])

    @staticmethod
    def status_pending() -> InlineKeyboardMarkup:
        """Pending status keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Refresh Status", callback_data="check_status")],
            [InlineKeyboardButton("💬 Contact Support", callback_data="support")],
        ])

    @staticmethod
    def status_active() -> InlineKeyboardMarkup:
        """Active subscription keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔗 Get Access Links", callback_data="get_access_links")],
            [InlineKeyboardButton("🔄 Renew Subscription", callback_data="renew")],
        ])

    @staticmethod
    def status_expired() -> InlineKeyboardMarkup:
        """Expired subscription keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📋 View Plans", callback_data="view_plans")],
            [InlineKeyboardButton("🔄 Renew Now", callback_data="renew")],
        ])

    @staticmethod
    def access_links(links: List[tuple]) -> InlineKeyboardMarkup:
        """Access links keyboard."""
        buttons = []
        for name, link in links:
            buttons.append([InlineKeyboardButton(f"🔗 Join {name}", url=link)])
        buttons.append([InlineKeyboardButton("📊 Check Status", callback_data="check_status")])
        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def support() -> InlineKeyboardMarkup:
        """Support options keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📧 Email Support", callback_data="support_email")],
            [InlineKeyboardButton("💬 Telegram Support", callback_data="support_telegram")],
            [InlineKeyboardButton("⬅️ Back", callback_data="back_to_start")],
        ])

    @staticmethod
    def renew_reminder() -> InlineKeyboardMarkup:
        """Renewal reminder keyboard."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Renew Now", callback_data="renew")],
            [InlineKeyboardButton("📋 View Plans", callback_data="view_plans")],
        ])

    @staticmethod
    def confirm_plan_selection(plan: Plan) -> InlineKeyboardMarkup:
        """Confirm plan selection before showing payment instructions."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Yes, Continue", callback_data=f"confirm_plan:{plan.id}")],
            [InlineKeyboardButton("❌ No, Go Back", callback_data="view_plans")],
        ])

    # ========================================================================
    # Admin Keyboards
    # ========================================================================

    @staticmethod
    def admin_panel(pending_payments: int = 0, pending_broker: int = 0) -> InlineKeyboardMarkup:
        """Main admin panel keyboard."""
        payment_label = f"💳 Payments ({pending_payments})" if pending_payments else "💳 Payments"
        broker_label = f"🤝 Broker IDs ({pending_broker})" if pending_broker else "🤝 Broker IDs"
        
        return InlineKeyboardMarkup([
            [
                InlineKeyboardButton(payment_label, callback_data="admin_pending"),
                InlineKeyboardButton(broker_label, callback_data="admin_broker_pending")
            ],
            [InlineKeyboardButton("👥 Active Subscribers", callback_data="admin_subscribers")],
            [InlineKeyboardButton("💰 Plans Management", callback_data="admin_plans")],
            [InlineKeyboardButton("⚙️ Settings", callback_data="admin_settings")],
            [InlineKeyboardButton("📊 Analytics", callback_data="admin_stats")],
            [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        ])

    @staticmethod
    def payment_review(payment_id: int) -> InlineKeyboardMarkup:
        """Payment review actions."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("👁️ View Proof", callback_data=f"view_proof:{payment_id}")],
            [
                InlineKeyboardButton("✅ Approve", callback_data=f"approve_payment:{payment_id}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"reject_payment:{payment_id}"),
            ],
            [InlineKeyboardButton("⬅️ Back to Queue", callback_data="admin_pending")],
        ])

    @staticmethod
    def broker_review(request_id: int) -> InlineKeyboardMarkup:
        """Broker ID review actions."""
        return InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Approve ID", callback_data=f"approve_broker:{request_id}"),
                InlineKeyboardButton("❌ Reject ID", callback_data=f"reject_broker:{request_id}"),
            ],
            [InlineKeyboardButton("⬅️ Back to Queue", callback_data="admin_broker_pending")],
        ])

    @staticmethod
    def broker_rejection_reasons(request_id: int) -> InlineKeyboardMarkup:
        """Broker rejection reasons selection."""
        reasons = [
            ("❌ ID not found under agency", "br_rej:not_found"),
            ("📉 Account has no balance/activity", "br_rej:no_activity"),
            ("⚠️ ID already used", "br_rej:already_used"),
            ("✏️ Custom Reason", "br_rej:custom"),
        ]
        buttons = [[InlineKeyboardButton(label, callback_data=f"{data}:{request_id}")] for label, data in reasons]
        buttons.append([InlineKeyboardButton("⬅️ Cancel", callback_data=f"broker_review:{request_id}")])
        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def rejection_reasons(payment_id: int) -> InlineKeyboardMarkup:
        """Payment rejection reasons selection."""
        reasons = [
            ("💰 Amount insufficient", "reject_reason:amount_insufficient"),
            ("📷 Proof unclear/unreadable", "reject_reason:proof_unclear"),
            ("🏦 Wrong payment method", "reject_reason:wrong_method"),
            ("❌ Transaction details don't match", "reject_reason:details_mismatch"),
            ("⚠️ Suspected fraud", "reject_reason:fraud"),
            ("✏️ Custom Reason", "reject_reason:custom"),
        ]
        buttons = [[InlineKeyboardButton(label, callback_data=f"{data}:{payment_id}")] for label, data in reasons]
        buttons.append([InlineKeyboardButton("⬅️ Cancel", callback_data=f"payment_review:{payment_id}")])
        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def admin_subscribers_filter() -> InlineKeyboardMarkup:
        """Subscriber list filters."""
        return InlineKeyboardMarkup([
            [
                InlineKeyboardButton("All", callback_data="filter_subs:all"),
                InlineKeyboardButton("Expiring Soon", callback_data="filter_subs:expiring"),
                InlineKeyboardButton("Recent", callback_data="filter_subs:recent"),
            ],
            [InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")],
        ])

    @staticmethod
    def subscriber_actions(subscriber_id: int) -> InlineKeyboardMarkup:
        """Actions for individual subscriber."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Extend Subscription", callback_data=f"extend_sub:{subscriber_id}")],
            [InlineKeyboardButton("❌ Revoke Access", callback_data=f"revoke_sub:{subscriber_id}")],
            [InlineKeyboardButton("📝 Add Note", callback_data=f"add_note:{subscriber_id}")],
            [InlineKeyboardButton("⬅️ Back", callback_data="admin_subscribers")],
        ])

    @staticmethod
    def plan_actions(plan_id: int, is_active: bool) -> InlineKeyboardMarkup:
        """Actions for individual plan."""
        toggle_label = "🔴 Disable" if is_active else "🟢 Enable"
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Modify", callback_data=f"modify_plan:{plan_id}")],
            [InlineKeyboardButton(toggle_label, callback_data=f"toggle_plan:{plan_id}")],
            [InlineKeyboardButton("🗑️ Delete", callback_data=f"delete_plan:{plan_id}")],
            [InlineKeyboardButton("⬅️ Back", callback_data="admin_plans")],
        ])

    @staticmethod
    def admin_plans_menu() -> InlineKeyboardMarkup:
        """Plans management menu."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Add New Plan", callback_data="add_plan")],
            [InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")],
        ])

    @staticmethod
    def admin_settings_menu() -> InlineKeyboardMarkup:
        """Settings menu."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("📺 Channels & Groups", callback_data="settings_channels")],
            [InlineKeyboardButton("🔐 Authorized Admins", callback_data="settings_admins")],
            [InlineKeyboardButton("💳 Payment Methods", callback_data="settings_payments")],
            [InlineKeyboardButton("💬 Welcome Message", callback_data="settings_welcome")],
            [InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")],
        ])

    @staticmethod
    def broadcast_confirm() -> InlineKeyboardMarkup:
        """Broadcast confirmation."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Send Now", callback_data="broadcast_send")],
            [InlineKeyboardButton("📝 Edit", callback_data="broadcast_edit")],
            [InlineKeyboardButton("❌ Cancel", callback_data="admin_panel")],
        ])

    @staticmethod
    def back_to_admin() -> InlineKeyboardMarkup:
        """Simple back to admin button."""
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Back to Admin", callback_data="admin_panel")],
        ])

    @staticmethod
    def pagination(current_page: int, total_pages: int, callback_prefix: str) -> InlineKeyboardMarkup:
        """Generic pagination keyboard."""
        buttons = []
        nav_row = []
        
        if current_page > 1:
            nav_row.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"{callback_prefix}:{current_page - 1}"))
        
        nav_row.append(InlineKeyboardButton(f"{current_page}/{total_pages}", callback_data="noop"))
        
        if current_page < total_pages:
            nav_row.append(InlineKeyboardButton("Next ➡️", callback_data=f"{callback_prefix}:{current_page + 1}"))
        
        if nav_row:
            buttons.append(nav_row)
        
        return InlineKeyboardMarkup(buttons)
