"""Admin handlers package."""
from handlers.admin.panel import admin_command, admin_panel_callback
from handlers.admin.pending import (
    pending_payments_callback,
    view_proof_callback,
    approve_payment_callback,
    reject_payment_callback,
    reject_reason_callback
)
from handlers.admin.subscribers import (
    admin_subscribers_callback,
    subscriber_details_callback,
    revoke_access_callback
)
from handlers.admin.plans_mgmt import (
    admin_plans_callback,
    add_plan_callback,
    edit_plan_callback,
    toggle_plan_callback
)
from handlers.admin.settings import admin_settings_callback
from handlers.admin.broadcast import admin_broadcast_callback, broadcast_send_callback
from handlers.admin.stats import admin_stats_callback

__all__ = [
    # Panel
    "admin_command",
    "admin_panel_callback",
    # Pending
    "pending_payments_callback",
    "view_proof_callback",
    "approve_payment_callback",
    "reject_payment_callback",
    "reject_reason_callback",
    # Subscribers
    "admin_subscribers_callback",
    "subscriber_details_callback",
    "revoke_access_callback",
    # Plans
    "admin_plans_callback",
    "add_plan_callback",
    "edit_plan_callback",
    "toggle_plan_callback",
    # Settings
    "admin_settings_callback",
    # Broadcast
    "admin_broadcast_callback",
    "broadcast_send_callback",
    # Stats
    "admin_stats_callback",
]
