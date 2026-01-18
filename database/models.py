"""
Pydantic models for database entities.
These models match the Supabase table schemas.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


# ============================================================================
# Enums
# ============================================================================

class SubscriberStatus(str, Enum):
    """Subscriber status states."""
    INACTIVE = "inactive"
    PENDING = "pending"
    ACTIVE = "active"
    EXPIRED = "expired"


class PaymentStatus(str, Enum):
    """Payment verification status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class PlanStatus(str, Enum):
    """Plan availability status."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"


class ResourceType(str, Enum):
    """Type of Telegram resource."""
    CHANNEL = "channel"
    GROUP = "group"


class AccessAction(str, Enum):
    """Access grant/revoke action type."""
    GRANTED = "granted"
    REVOKED = "revoked"


# ============================================================================
# Models
# ============================================================================

class Subscriber(BaseModel):
    """Subscriber model matching the subscribers table."""
    id: Optional[int] = None
    user_id: int  # Telegram user ID
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    status: SubscriberStatus = SubscriberStatus.INACTIVE
    current_plan_id: Optional[int] = None
    subscription_start: Optional[datetime] = None
    subscription_expiry: Optional[datetime] = None
    last_payment_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class Payment(BaseModel):
    """Payment model matching the payments table."""
    id: Optional[int] = None
    subscriber_id: int
    plan_id: int
    plan_snapshot: dict = Field(default_factory=dict)  # JSON snapshot of plan at payment time
    amount_expected: Decimal
    amount_paid: Optional[Decimal] = None
    currency: str = "USD"
    payment_method: Optional[str] = None
    transaction_id: Optional[str] = None
    proof_file_path: Optional[str] = None
    proof_file_hash: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    reviewed_by: Optional[int] = None  # Admin user_id who reviewed
    review_timestamp: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    submitted_at: Optional[datetime] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class Plan(BaseModel):
    """Subscription plan model matching the plans table."""
    id: Optional[int] = None
    name: str
    duration_days: int
    price: Decimal
    currency: str = "USD"
    description: Optional[str] = None
    status: PlanStatus = PlanStatus.ACTIVE
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

    def to_snapshot(self) -> dict:
        """Create a snapshot of plan details for payment record."""
        return {
            "id": self.id,
            "name": self.name,
            "duration_days": self.duration_days,
            "price": float(self.price),
            "currency": self.currency,
            "description": self.description,
        }


class AdminSetting(BaseModel):
    """Admin settings model matching the admin_settings table."""
    id: Optional[int] = None
    setting_key: str
    setting_value: str  # JSON string for complex values
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AccessGrant(BaseModel):
    """Access grant log model matching the access_grants table."""
    id: Optional[int] = None
    subscriber_id: int
    resource_type: ResourceType
    resource_id: str  # Telegram chat ID
    resource_name: str
    action: AccessAction
    granted_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    invite_link: Optional[str] = None
    joined: bool = False

    class Config:
        from_attributes = True


class AuditLog(BaseModel):
    """Audit log model matching the audit_log table."""
    id: Optional[int] = None
    admin_user_id: int
    action_type: str
    action_details: Optional[dict] = None
    target_user_id: Optional[int] = None
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============================================================================
# Create / Update Models (for input validation)
# ============================================================================

class SubscriberCreate(BaseModel):
    """Model for creating a new subscriber."""
    user_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class PlanCreate(BaseModel):
    """Model for creating a new plan."""
    name: str
    duration_days: int = Field(gt=0)
    price: Decimal = Field(gt=0)
    currency: str = "USD"
    description: Optional[str] = None


class PaymentCreate(BaseModel):
    """Model for creating a new payment record."""
    subscriber_id: int
    plan_id: int
    plan_snapshot: dict
    amount_expected: Decimal
    amount_paid: Optional[Decimal] = None
    currency: str
    payment_method: Optional[str] = None
    transaction_id: Optional[str] = None
    proof_file_path: Optional[str] = None
    proof_file_hash: Optional[str] = None


class BrokerRequest(BaseModel):
    """Broker verification request model matching the broker_requests table."""
    id: Optional[int] = None
    subscriber_id: int
    broker_trader_id: str
    status: PaymentStatus = PaymentStatus.PENDING
    reviewed_by: Optional[int] = None
    review_timestamp: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    submitted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BrokerRequestCreate(BaseModel):
    """Model for creating a new broker verification request."""
    subscriber_id: int
    broker_trader_id: str
