"""
Repository layer for database operations.
Provides CRUD operations for all entities using Supabase.
"""

from datetime import datetime, timedelta
from typing import Optional, List
from decimal import Decimal

from database.supabase_client import get_supabase_admin_client
from database.models import (
    Subscriber, SubscriberCreate, SubscriberStatus,
    Payment, PaymentCreate, PaymentStatus,
    Plan, PlanCreate, PlanStatus,
    AdminSetting,
    AccessGrant, AccessAction, ResourceType,
    AuditLog,
    BrokerRequest, BrokerRequestCreate
)


class Repository:
    """Repository for all database operations."""

    def __init__(self):
        self.client = get_supabase_admin_client()

    # ========================================================================
    # Subscriber Operations
    # ========================================================================

    def get_subscriber_by_user_id(self, user_id: int) -> Optional[Subscriber]:
        """Get subscriber by Telegram user ID."""
        response = self.client.table("subscribers").select("*").eq("user_id", user_id).execute()
        if response.data:
            return Subscriber(**response.data[0])
        return None

    def get_subscriber_by_id(self, subscriber_id: int) -> Optional[Subscriber]:
        """Get subscriber by internal ID."""
        response = self.client.table("subscribers").select("*").eq("id", subscriber_id).execute()
        if response.data:
            return Subscriber(**response.data[0])
        return None

    def create_subscriber(self, data: SubscriberCreate) -> Subscriber:
        """Create a new subscriber."""
        response = self.client.table("subscribers").insert(data.model_dump()).execute()
        return Subscriber(**response.data[0])

    def update_subscriber(self, subscriber_id: int, **kwargs) -> Optional[Subscriber]:
        """Update subscriber fields."""
        kwargs["updated_at"] = datetime.utcnow().isoformat()
        response = self.client.table("subscribers").update(kwargs).eq("id", subscriber_id).execute()
        if response.data:
            return Subscriber(**response.data[0])
        return None

    def get_or_create_subscriber(self, user_id: int, username: str = None, 
                                  first_name: str = None, last_name: str = None) -> Subscriber:
        """Get existing subscriber or create new one."""
        subscriber = self.get_subscriber_by_user_id(user_id)
        if subscriber:
            # Update user info if changed
            updates = {}
            if username and username != subscriber.username:
                updates["username"] = username
            if first_name and first_name != subscriber.first_name:
                updates["first_name"] = first_name
            if last_name and last_name != subscriber.last_name:
                updates["last_name"] = last_name
            if updates:
                subscriber = self.update_subscriber(subscriber.id, **updates)
            return subscriber
        
        return self.create_subscriber(SubscriberCreate(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name
        ))

    def get_active_subscribers(self) -> List[Subscriber]:
        """Get all active subscribers."""
        response = self.client.table("subscribers").select("*").eq("status", SubscriberStatus.ACTIVE.value).execute()
        return [Subscriber(**row) for row in response.data]

    def get_all_subscribers(self) -> List[Subscriber]:
        """Get all subscribers in the database."""
        response = self.client.table("subscribers").select("*").execute()
        return [Subscriber(**row) for row in response.data]

    def get_expiring_subscribers(self, days: int = 3) -> List[Subscriber]:
        """Get subscribers expiring within specified days."""
        threshold = (datetime.utcnow() + timedelta(days=days)).isoformat()
        response = (
            self.client.table("subscribers")
            .select("*")
            .eq("status", SubscriberStatus.ACTIVE.value)
            .lte("subscription_expiry", threshold)
            .execute()
        )
        return [Subscriber(**row) for row in response.data]

    def get_expired_subscribers(self) -> List[Subscriber]:
        """Get subscribers whose subscription has expired but status is still active."""
        now = datetime.utcnow().isoformat()
        response = (
            self.client.table("subscribers")
            .select("*")
            .eq("status", SubscriberStatus.ACTIVE.value)
            .lt("subscription_expiry", now)
            .execute()
        )
        return [Subscriber(**row) for row in response.data]

    def activate_subscription(self, subscriber_id: int, plan: Plan) -> Subscriber:
        """Activate subscription for a subscriber."""
        now = datetime.utcnow()
        subscriber = self.get_subscriber_by_id(subscriber_id)
        
        # If renewing before expiry, extend from current expiry
        if subscriber.status == SubscriberStatus.ACTIVE and subscriber.subscription_expiry:
            if subscriber.subscription_expiry > now:
                expiry = subscriber.subscription_expiry + timedelta(days=plan.duration_days)
            else:
                expiry = now + timedelta(days=plan.duration_days)
        else:
            expiry = now + timedelta(days=plan.duration_days)

        return self.update_subscriber(
            subscriber_id,
            status=SubscriberStatus.ACTIVE.value,
            current_plan_id=plan.id,
            subscription_start=now.isoformat(),
            subscription_expiry=expiry.isoformat()
        )

    # ========================================================================
    # Payment Operations
    # ========================================================================

    def create_payment(self, data: PaymentCreate) -> Payment:
        """Create a new payment record."""
        payload = data.model_dump()
        payload["amount_expected"] = float(payload["amount_expected"])
        if payload.get("amount_paid") is not None:
            payload["amount_paid"] = float(payload["amount_paid"])
        payload["submitted_at"] = datetime.utcnow().isoformat()
        response = self.client.table("payments").insert(payload).execute()
        return Payment(**response.data[0])

    def get_payment_by_id(self, payment_id: int) -> Optional[Payment]:
        """Get payment by ID."""
        response = self.client.table("payments").select("*").eq("id", payment_id).execute()
        if response.data:
            return Payment(**response.data[0])
        return None

    def get_pending_payments(self) -> List[Payment]:
        """Get all pending payments ordered by submission time."""
        response = (
            self.client.table("payments")
            .select("*")
            .eq("status", PaymentStatus.PENDING.value)
            .order("submitted_at", desc=False)
            .execute()
        )
        return [Payment(**row) for row in response.data]

    def get_subscriber_pending_payment(self, subscriber_id: int) -> Optional[Payment]:
        """Get pending payment for a subscriber."""
        response = (
            self.client.table("payments")
            .select("*")
            .eq("subscriber_id", subscriber_id)
            .eq("status", PaymentStatus.PENDING.value)
            .execute()
        )
        if response.data:
            return Payment(**response.data[0])
        return None

    def check_duplicate_proof(self, proof_hash: str, hours: int = 24) -> bool:
        """Check if payment proof was already submitted within timeframe."""
        threshold = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
        response = (
            self.client.table("payments")
            .select("id")
            .eq("proof_file_hash", proof_hash)
            .gte("submitted_at", threshold)
            .execute()
        )
        return len(response.data) > 0

    def approve_payment(self, payment_id: int, admin_user_id: int, notes: str = None) -> Payment:
        """Approve a payment."""
        updates = {
            "status": PaymentStatus.APPROVED.value,
            "reviewed_by": admin_user_id,
            "review_timestamp": datetime.utcnow().isoformat(),
        }
        if notes:
            updates["notes"] = notes
        
        response = self.client.table("payments").update(updates).eq("id", payment_id).execute()
        return Payment(**response.data[0])

    def reject_payment(self, payment_id: int, admin_user_id: int, reason: str) -> Payment:
        """Reject a payment."""
        updates = {
            "status": PaymentStatus.REJECTED.value,
            "reviewed_by": admin_user_id,
            "review_timestamp": datetime.utcnow().isoformat(),
            "rejection_reason": reason,
        }
        response = self.client.table("payments").update(updates).eq("id", payment_id).execute()
        return Payment(**response.data[0])

    def get_subscriber_payments(self, subscriber_id: int) -> List[Payment]:
        """Get all payments for a subscriber."""
        response = (
            self.client.table("payments")
            .select("*")
            .eq("subscriber_id", subscriber_id)
            .order("submitted_at", desc=True)
            .execute()
        )
        return [Payment(**row) for row in response.data]

    # ========================================================================
    # Plan Operations
    # ========================================================================

    def get_active_plans(self) -> List[Plan]:
        """Get all active subscription plans."""
        response = (
            self.client.table("plans")
            .select("*")
            .eq("status", PlanStatus.ACTIVE.value)
            .order("price", desc=False)
            .execute()
        )
        return [Plan(**row) for row in response.data]

    def get_all_plans(self) -> List[Plan]:
        """Get all plans (excluding archived)."""
        response = (
            self.client.table("plans")
            .select("*")
            .neq("status", PlanStatus.ARCHIVED.value)
            .order("price", desc=False)
            .execute()
        )
        return [Plan(**row) for row in response.data]

    def get_plan_by_id(self, plan_id: int) -> Optional[Plan]:
        """Get plan by ID."""
        response = self.client.table("plans").select("*").eq("id", plan_id).execute()
        if response.data:
            return Plan(**response.data[0])
        return None

    def create_plan(self, data: PlanCreate) -> Plan:
        """Create a new subscription plan."""
        payload = data.model_dump()
        payload["price"] = float(payload["price"])
        response = self.client.table("plans").insert(payload).execute()
        return Plan(**response.data[0])

    def update_plan(self, plan_id: int, **kwargs) -> Optional[Plan]:
        """Update plan fields."""
        if "price" in kwargs:
            kwargs["price"] = float(kwargs["price"])
        kwargs["updated_at"] = datetime.utcnow().isoformat()
        response = self.client.table("plans").update(kwargs).eq("id", plan_id).execute()
        if response.data:
            return Plan(**response.data[0])
        return None

    def toggle_plan_status(self, plan_id: int) -> Optional[Plan]:
        """Toggle plan between active and inactive."""
        plan = self.get_plan_by_id(plan_id)
        if plan:
            new_status = PlanStatus.INACTIVE if plan.status == PlanStatus.ACTIVE else PlanStatus.ACTIVE
            return self.update_plan(plan_id, status=new_status.value)
        return None

    def delete_plan(self, plan_id: int) -> bool:
        """Archive (Soft Delete) a plan."""
        # Instead of deleting, we set status to ARCHIVED
        response = self.update_plan(plan_id, status=PlanStatus.ARCHIVED.value)
        return response is not None

    # ========================================================================
    # Admin Settings Operations
    # ========================================================================

    def get_setting(self, key: str) -> Optional[str]:
        """Get a setting value by key."""
        response = self.client.table("admin_settings").select("setting_value").eq("setting_key", key).execute()
        if response.data:
            return response.data[0]["setting_value"]
        return None

    def set_setting(self, key: str, value: str) -> AdminSetting:
        """Set a setting value (upsert)."""
        response = (
            self.client.table("admin_settings")
            .upsert({
                "setting_key": key,
                "setting_value": value,
                "updated_at": datetime.utcnow().isoformat()
            }, on_conflict="setting_key")
            .execute()
        )
        return AdminSetting(**response.data[0])
    
    def update_setting(self, key: str, value: str) -> AdminSetting:
        """Alias for set_setting (upsert)."""
        return self.set_setting(key, value)

    def get_all_settings(self) -> dict:
        """Get all settings as a dictionary."""
        response = self.client.table("admin_settings").select("*").execute()
        return {row["setting_key"]: row["setting_value"] for row in response.data}

    # ========================================================================
    # Access Grant Operations
    # ========================================================================

    def create_access_grant(self, subscriber_id: int, resource_type: ResourceType,
                            resource_id: str, resource_name: str, invite_link: str = None) -> AccessGrant:
        """Record an access grant."""
        payload = {
            "subscriber_id": subscriber_id,
            "resource_type": resource_type.value,
            "resource_id": resource_id,
            "resource_name": resource_name,
            "action": AccessAction.GRANTED.value,
            "granted_at": datetime.utcnow().isoformat(),
            "invite_link": invite_link,
        }
        response = self.client.table("access_grants").insert(payload).execute()
        return AccessGrant(**response.data[0])

    def revoke_access_grant(self, grant_id: int) -> AccessGrant:
        """Mark access as revoked."""
        updates = {
            "action": AccessAction.REVOKED.value,
            "revoked_at": datetime.utcnow().isoformat(),
        }
        response = self.client.table("access_grants").update(updates).eq("id", grant_id).execute()
        return AccessGrant(**response.data[0])

    def get_subscriber_access_grants(self, subscriber_id: int) -> List[AccessGrant]:
        """Get all access grants for a subscriber."""
        response = (
            self.client.table("access_grants")
            .select("*")
            .eq("subscriber_id", subscriber_id)
            .eq("action", AccessAction.GRANTED.value)
            .execute()
        )
        return [AccessGrant(**row) for row in response.data]

    def mark_access_joined(self, grant_id: int) -> AccessGrant:
        """Mark that subscriber has joined the resource."""
        response = self.client.table("access_grants").update({"joined": True}).eq("id", grant_id).execute()
        return AccessGrant(**response.data[0])

    # ========================================================================
    # Audit Log Operations
    # ========================================================================

    def log_admin_action(self, admin_user_id: int, action_type: str,
                         action_details: dict = None, target_user_id: int = None) -> AuditLog:
        """Log an admin action."""
        payload = {
            "admin_user_id": admin_user_id,
            "action_type": action_type,
            "action_details": action_details,
            "target_user_id": target_user_id,
            "timestamp": datetime.utcnow().isoformat(),
        }
        response = self.client.table("audit_log").insert(payload).execute()
        return AuditLog(**response.data[0])

    def get_admin_actions(self, admin_user_id: int = None, limit: int = 50) -> List[AuditLog]:
        """Get recent admin actions."""
        query = self.client.table("audit_log").select("*")
        if admin_user_id:
            query = query.eq("admin_user_id", admin_user_id)
        response = query.order("timestamp", desc=True).limit(limit).execute()
    def get_stats(self) -> dict:
        """Get quick stats for admin dashboard."""
        active_subs = self.client.table("subscribers").select("id", count="exact").eq("status", SubscriberStatus.ACTIVE.value).execute()
        pending_payments = self.client.table("payments").select("id", count="exact").eq("status", PaymentStatus.PENDING.value).execute()
        pending_broker = self.client.table("broker_requests").select("id", count="exact").eq("status", PaymentStatus.PENDING.value).execute()
        
        # Get this month's approved payments for revenue calculation
        start_of_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()
        approved_this_month = (
            self.client.table("payments")
            .select("amount_expected")
            .eq("status", PaymentStatus.APPROVED.value)
            .gte("review_timestamp", start_of_month)
            .execute()
        )
        
        revenue = sum(float(p["amount_expected"]) for p in approved_this_month.data)
        
        # Get expiring this week
        week_threshold = (datetime.utcnow() + timedelta(days=7)).isoformat()
        expiring_soon = (
            self.client.table("subscribers")
            .select("id", count="exact")
            .eq("status", SubscriberStatus.ACTIVE.value)
            .lte("subscription_expiry", week_threshold)
            .execute()
        )

        return {
            "active_subscribers": active_subs.count or 0,
            "pending_payments": (pending_payments.count or 0) + (pending_broker.count or 0),
            "pending_payments_only": pending_payments.count or 0,
            "pending_broker_requests": pending_broker.count or 0,
            "monthly_revenue": revenue,
            "expiring_this_week": expiring_soon.count or 0,
        }

    # ========================================================================
    # Broker Request Operations
    # ========================================================================

    def create_broker_request(self, data: BrokerRequestCreate) -> BrokerRequest:
        """Create a new broker verification request."""
        payload = data.model_dump()
        response = self.client.table("broker_requests").insert(payload).execute()
        return BrokerRequest(**response.data[0])

    def get_broker_request_by_id(self, request_id: int) -> Optional[BrokerRequest]:
        """Get broker request by ID."""
        response = self.client.table("broker_requests").select("*").eq("id", request_id).execute()
        if response.data:
            return BrokerRequest(**response.data[0])
        return None

    def get_pending_broker_requests(self) -> List[BrokerRequest]:
        """Get all pending broker verification requests."""
        response = (
            self.client.table("broker_requests")
            .select("*")
            .eq("status", PaymentStatus.PENDING.value)
            .order("submitted_at", desc=False)
            .execute()
        )
        return [BrokerRequest(**row) for row in response.data]

    def get_subscriber_broker_request(self, subscriber_id: int) -> Optional[BrokerRequest]:
        """Get most recent broker request for a subscriber."""
        response = (
            self.client.table("broker_requests")
            .select("*")
            .eq("subscriber_id", subscriber_id)
            .order("submitted_at", desc=True)
            .limit(1)
            .execute()
        )
        if response.data:
            return BrokerRequest(**response.data[0])
        return None

    def approve_broker_request(self, request_id: int, admin_user_id: int) -> Optional[BrokerRequest]:
        """Approve a broker request."""
        updates = {
            "status": PaymentStatus.APPROVED.value,
            "reviewed_by": admin_user_id,
            "review_timestamp": datetime.utcnow().isoformat(),
        }
        response = self.client.table("broker_requests").update(updates).eq("id", request_id).execute()
        if response.data:
            return BrokerRequest(**response.data[0])
        return None

    def reject_broker_request(self, request_id: int, admin_user_id: int, reason: str) -> Optional[BrokerRequest]:
        """Reject a broker request."""
        updates = {
            "status": PaymentStatus.REJECTED.value,
            "reviewed_by": admin_user_id,
            "review_timestamp": datetime.utcnow().isoformat(),
            "rejection_reason": reason,
        }
        response = self.client.table("broker_requests").update(updates).eq("id", request_id).execute()
        if response.data:
            return BrokerRequest(**response.data[0])
        return None


# Global repository instance
repo = Repository()
