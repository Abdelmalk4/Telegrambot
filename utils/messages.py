"""
Message templates for bot responses.
"""

from datetime import datetime
from typing import Optional, List
from config import settings
from database.models import Subscriber, Payment, Plan, SubscriberStatus, PaymentStatus


class Messages:
    """Factory for creating bot messages."""

    # ========================================================================
    # Subscriber Messages
    # ========================================================================

    @staticmethod
    def welcome(community_name: str = None) -> str:
        """Welcome message for new users."""
        name = community_name or settings.community_name
        return f"""👋 Welcome to {name} VIP Access!

Get exclusive access to:
✅ Premium educational content
✅ Private community discussions
✅ Weekly live Q&A sessions
✅ Resource library and templates

Choose your subscription plan to get started:"""

    @staticmethod
    def welcome_returning(subscriber: Subscriber) -> str:
        """Welcome message for returning users."""
        status_emoji = {
            SubscriberStatus.ACTIVE: "🟢",
            SubscriberStatus.PENDING: "🟡",
            SubscriberStatus.EXPIRED: "🔴",
            SubscriberStatus.INACTIVE: "⚪",
        }
        emoji = status_emoji.get(subscriber.status, "⚪")
        
        if subscriber.status == SubscriberStatus.ACTIVE:
            days_left = (subscriber.subscription_expiry - datetime.utcnow()).days if subscriber.subscription_expiry else 0
            return f"""👋 Welcome back!

{emoji} **Status:** Active
📅 Expires: {subscriber.subscription_expiry.strftime('%B %d, %Y') if subscriber.subscription_expiry else 'N/A'}
⏰ Days Remaining: {days_left}

Use /join to get your access links or /status for details."""
        
        elif subscriber.status == SubscriberStatus.PENDING:
            return f"""👋 Welcome back!

{emoji} **Status:** Pending Verification

Your payment is under review. We'll notify you once approved!

Use /status to check your payment status."""
        
        else:
            return f"""👋 Welcome back!

{emoji} **Status:** {subscriber.status.value.title()}

Ready to rejoin? Browse our subscription plans below:"""

    @staticmethod
    def plans_list(plans: List[Plan]) -> str:
        """Display available plans."""
        if not plans:
            return "📋 No subscription plans are currently available. Please check back later!"
        
        text = "💎 **Available Subscription Plans:**\n\n"
        
        for i, plan in enumerate(plans, 1):
            # Calculate monthly price for comparison
            monthly_price = float(plan.price) / (plan.duration_days / 30)
            
            # Add badges for popular/best value
            badge = ""
            if plan.duration_days == 90:
                badge = " 🔥 POPULAR"
            elif plan.duration_days >= 365:
                badge = " ⭐ BEST VALUE"
            
            text += f"""{i}️⃣ **{plan.name}**{badge}
   Duration: {plan.duration_days} days
   Price: ${plan.price} {plan.currency}
   (${monthly_price:.2f}/month)
"""
            if plan.description:
                text += f"   _{plan.description}_\n"
            text += "\n"
        
        return text

    @staticmethod
    def payment_instructions(plan: Plan, user_id: int) -> str:
        """Payment instructions after plan selection."""
        safe_plan_name = Messages._escape(plan.name)
        return f"""✅ You selected: **{safe_plan_name}**
💰 Amount: ${plan.price} {plan.currency}

**Payment Instructions:**

Please send payment to:
📱 Mobile Money: +1-555-123-4567
🏦 Bank Transfer:
   Account: 1234567890
   Bank: Example Bank
   Name: VIP Community

⚠️ **IMPORTANT:** Include reference code: VIP{user_id}

After payment, upload your receipt or screenshot below.

📋 **Please Note:**
All sales are final. Refunds are not provided once payment is approved.

Need help? Use /support"""

    @staticmethod
    def broker_intro() -> str:
        """Instructions for joining via broker."""
        return f"""🤝 **Join VIP Access via Broker**

You can get **FREE 30-day VIP Access** by joining our recommended trading broker under our agency!

**Steps:**
1️⃣ Register a new account using our link: [Register Here](https://example.com/broker-link)
2️⃣ Deposit at least $50 into your account.
3️⃣ Copy your **Trader ID** and submit it below.

Once submitted, our team will verify your account within 24 hours. If verified, you'll get instant VIP access!

❓ Questions? Use /support"""

    @staticmethod
    def broker_request_received(request_id: int) -> str:
        """Confirmation after broker ID submission."""
        return f"""✅ **Trader ID Received!**

📋 Request ID: BR-{request_id}
⏳ Status: Pending Verification

Our team is verifying your registration. This typically takes 12-24 hours.

We'll notify you here once access is granted.

Check status anytime: /status"""

    @staticmethod
    def broker_error(error: str) -> str:
        """Error message for broker ID submission."""
        return f"""❌ **Submission Failed**

{error}

Please ensure you enter a valid numeric Trader ID."""

    @staticmethod
    def payment_received(payment_id: int) -> str:
        """Confirmation after payment proof upload."""
        return f"""✅ **Payment proof received!**

📋 Payment ID: PAY-{payment_id}
⏳ Status: Pending Verification

Your payment is under review. We typically verify payments within 24 hours.

You'll receive a notification once approved.

Check status anytime: /status

❓ Questions? Use /support"""

    @staticmethod
    def payment_error(error: str) -> str:
        """Payment upload error message."""
        return f"""❌ **Upload Failed**

{error}

Please try again with a valid file:
• Formats: JPG, PNG, PDF
• Maximum size: 10MB

[Upload Payment Proof]"""

    @staticmethod
    def status_pending(payment: Payment) -> str:
        """Status message for pending verification."""
        return f"""📊 **Your Subscription Status**

🟡 **Status:** Pending Verification
📋 Payment ID: PAY-{payment.id}
💎 Plan: {Messages._escape(payment.plan_snapshot.get('name', 'N/A'))}
💰 Amount: ${payment.amount_expected} {payment.currency}
📅 Submitted: {payment.submitted_at.strftime('%b %d, %Y at %I:%M %p') if payment.submitted_at else 'N/A'}

⏳ Your payment is under review.
Estimated verification: Within 24 hours

We'll notify you once approved!

Need help? Use /support"""

    @staticmethod
    def status_active(subscriber: Subscriber, plan: Optional[Plan] = None) -> str:
        """Status message for active subscription."""
        days_left = (subscriber.subscription_expiry - datetime.utcnow()).days if subscriber.subscription_expiry else 0
        expiry_str = subscriber.subscription_expiry.strftime('%B %d, %Y') if subscriber.subscription_expiry else 'N/A'
        plan_name = plan.name if plan else "VIP Access"
        safe_plan_name = Messages._escape(plan_name)
        
        return f"""📊 **Your Subscription Status**

🟢 **Status:** Active
💎 Plan: {safe_plan_name}
📅 Valid Until: {expiry_str}
⏰ Days Remaining: {days_left}

✅ Access granted to all premium channels/groups.

Access links: /join
Renew subscription: /renew

Questions? /support"""

    @staticmethod
    def status_expired(subscriber: Subscriber) -> str:
        """Status message for expired subscription."""
        expiry_str = subscriber.subscription_expiry.strftime('%B %d, %Y') if subscriber.subscription_expiry else 'N/A'
        
        return f"""📊 **Your Subscription Status**

🔴 **Status:** Expired
📅 Expired on: {expiry_str}

Your access to premium channels/groups has been revoked.

**Want to rejoin?**
Browse our plans and resubscribe to regain access!

Questions? /support"""

    @staticmethod
    def status_inactive() -> str:
        """Status message for users who never subscribed."""
        return """📊 **Your Subscription Status**

⚪ **Status:** No Active Subscription

You don't have an active subscription yet.

Use /plans to browse available subscription options and get started!"""

    @staticmethod
    def approval_notification(plan: Plan, expiry_date: datetime, links: List[tuple]) -> str:
        """Notification when payment is approved."""
        expiry_str = expiry_date.strftime('%B %d, %Y')
        days = (expiry_date - datetime.utcnow()).days
        
        text = f"""🎉 **Welcome to the VIP Community!**

✅ Your payment has been approved!

📋 **Subscription Details:**
💎 Plan: {plan.name}
📅 Valid Until: {expiry_str}
⏰ Days Remaining: {days}

**Access Your Premium Content:**
"""
        for name, link in links:
            safe_name = Messages._escape(name)
            if link == "#ALREADY_MEMBER":
                text += f"✅ **{safe_name}**: You are already a member\n"
            else:
                text += f"🔗 [{safe_name}]({link})\n"
        
        text += """
📖 **Community Guidelines:**
• Be respectful and supportive
• No spam or self-promotion
• Keep discussions on-topic

✅ You're all set! Enjoy your access.

Track your subscription: /status
Need help? /support"""
        
        return text

    @staticmethod
    def rejection_notification(payment: Payment, reason: str) -> str:
        """Notification when payment is rejected."""
        return f"""❌ **Payment Verification Failed**

📋 Payment ID: PAY-{payment.id}
💎 Plan: {Messages._escape(payment.plan_snapshot.get('name', 'N/A'))}

**Reason:** {Messages._escape(reason)}

Please review and submit correct payment proof.

Need help? /support
Admin will review within 24 hours."""

    @staticmethod
    def renewal_reminder(days_left: int, expiry_date: datetime) -> str:
        """Renewal reminder message."""
        expiry_str = expiry_date.strftime('%B %d, %Y')
        
        return f"""⏰ **Subscription Expiring Soon!**

Your VIP access expires in **{days_left} days** ({expiry_str}).

Don't lose access to:
✅ Premium educational content
✅ Private community discussions
✅ Live Q&A sessions

⚠️ After expiry, you'll be removed from all VIP channels and groups."""

    @staticmethod
    def expiry_notification(expiry_date: datetime, resources: List[str]) -> str:
        """Notification when subscription expires."""
        expiry_str = expiry_date.strftime('%B %d, %Y')
        
        text = f"""⚠️ **Subscription Expired**

Your VIP access expired on {expiry_str}.

You've been removed from:
"""
        for resource in resources:
            text += f"📺 {Messages._escape(resource)}\n"
        
        text += """
**Want to rejoin?**

We'd love to have you back!

Questions? /support"""
        
        return text

    @staticmethod
    def access_links(links: List[tuple], expiry_date: datetime) -> str:
        """Access links message."""
        expiry_str = expiry_date.strftime('%B %d, %Y')
        
        text = """✅ **Your VIP Access Links:**

"""
        for name, link in links:
            safe_name = Messages._escape(name)
            if link == "#ALREADY_MEMBER":
                text += f"✅ **{safe_name}**: You are already a member\n"
            else:
                text += f"🔗 [{safe_name}]({link})\n"
        
        text += f"""
⚠️ Links expire in 48 hours. Join now!

Valid until: {expiry_str}"""
        
        return text

    @staticmethod
    def access_denied() -> str:
        """Access denied message for non-subscribers."""
        return """❌ **Access Not Available**

Your subscription is not active.

Use /status to check your subscription status.
Use /plans to browse available options."""

    @staticmethod
    def help_message() -> str:
        """Help command response."""
        return f"""📖 **Available Commands:**

🔹 /plans - View subscription options
🔹 /subscribe - Start subscription process
🔹 /pay - Upload payment proof
🔹 /status - Check subscription status
🔹 /join - Get access links
🔹 /renew - Renew subscription
🔹 /support - Contact support

❓ **Need Help?**
Use /support to speak with a human.

🌐 Website: [Coming Soon]
📧 Email: {settings.support_email}"""

    @staticmethod
    def support_message(user_id: int, status: str, payment_id: Optional[int] = None) -> str:
        """Support contact information."""
        payment_info = f"\nPayment ID: PAY-{payment_id}" if payment_id else ""
        
        return f"""💬 **Human Support**

Need assistance? We're here to help!

**Contact Options:**

📧 Email: {settings.support_email}
   Response time: 24-48 hours

📱 Telegram: {settings.support_telegram}
   Available: Mon-Fri, 9 AM - 5 PM UTC

**Before Contacting:**
• Have your Payment ID ready (use /status)
• Describe your issue clearly
• Include screenshots if helpful

📋 **Your Info:**
User ID: {user_id}
Status: {status}{payment_info}"""

    # ========================================================================
    # Admin Messages
    # ========================================================================

    @staticmethod
    def admin_panel(stats: dict) -> str:
        """Admin panel home screen."""
        return f"""🔐 **Admin Panel**

📊 **Quick Stats:**
👥 Active Subscribers: {stats.get('active_subscribers', 0)}
⏳ Pending Payments: {stats.get('pending_payments_only', 0)}
🤝 Pending Broker IDs: {stats.get('pending_broker_requests', 0)}
💰 This Month Revenue: ${stats.get('monthly_revenue', 0):.2f}
📅 Expiring This Week: {stats.get('expiring_this_week', 0)}

**Management:**"""

    @staticmethod
    def admin_access_denied() -> str:
        """Access denied for non-admins."""
        return """🔒 **Admin Access Required**

This command is only available to administrators.

Are you an admin? Contact the bot owner."""

    @staticmethod
    def pending_payments_header(count: int) -> str:
        """Pending payments queue header."""
        return f"📋 **Pending Payment Verifications ({count})**\n"

    @staticmethod
    def pending_broker_header(count: int) -> str:
        """Pending broker requests queue header."""
        return f"🤝 **Pending Broker Verifications ({count})**\n"

    @staticmethod
    def _escape(text: str) -> str:
        """Escape text for Markdown V1."""
        if not text:
            return ""
        # Escape characters: _ * ` [
        return text.replace("_", "\\_").replace("*", "\\*").replace("`", "\\`").replace("[", "\\[")

    @staticmethod
    def payment_item(payment: Payment, subscriber: Subscriber, position: int) -> str:
        """Individual payment item in queue."""
        username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name or "Unknown"
        username = Messages._escape(username)
        first_name = Messages._escape(subscriber.first_name or "")
        last_name = Messages._escape(subscriber.last_name or "")
        
        submitted = payment.submitted_at.strftime('%b %d, %Y - %I:%M %p') if payment.submitted_at else 'N/A'
        
        # Calculate waiting time
        if payment.submitted_at:
            hours_waiting = int((datetime.utcnow() - payment.submitted_at).total_seconds() / 3600)
            wait_str = f"{hours_waiting} hours" if hours_waiting > 0 else "Just now"
        else:
            wait_str = "N/A"
        
        return f"""**Payment #{position}**
👤 User: {username} ({first_name} {last_name})
💎 Plan: {payment.plan_snapshot.get('name', 'N/A')} (${payment.amount_expected})
📅 Submitted: {submitted}
⏰ Waiting: {wait_str}
"""

    @staticmethod
    def broker_item(request: 'BrokerRequest', subscriber: Subscriber, position: int) -> str:
        """Individual broker request item in queue."""
        username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name or "Unknown"
        username = Messages._escape(username)
        first_name = Messages._escape(subscriber.first_name or "")
        
        submitted = request.submitted_at.strftime('%b %d, %Y - %I:%M %p') if request.submitted_at else 'N/A'
        
        return f"""**Request #{position}**
👤 User: {username} ({first_name})
🆔 Trader ID: `{request.broker_trader_id}`
📅 Submitted: {submitted}
"""

    @staticmethod
    def payment_proof_view(payment: Payment, subscriber: Subscriber) -> str:
        """Payment proof view screen."""
        username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name or "Unknown"
        username = Messages._escape(username)
        first_name = Messages._escape(subscriber.first_name or "")
        last_name = Messages._escape(subscriber.last_name or "")
        
        submitted = payment.submitted_at.strftime('%b %d, %Y at %I:%M %p') if payment.submitted_at else 'N/A'
        
        return f"""📸 **Payment Proof - Payment #{payment.id}**

👤 Subscriber: {username} ({first_name} {last_name})
💎 Plan: {payment.plan_snapshot.get('name', 'N/A')}
💰 Expected Amount: ${payment.amount_expected} {payment.currency}
📅 Submitted: {submitted}
📋 Payment ID: PAY-{payment.id}

**Actions:**"""

    @staticmethod
    def payment_approved(payment: Payment, subscriber: Subscriber) -> str:
        """Payment approval confirmation for admin."""
        username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name or "Unknown"
        username = Messages._escape(username)
        
        return f"""✅ **Payment Approved Successfully!**

📋 Payment ID: PAY-{payment.id}
👤 Subscriber: {username}

✨ **Actions Completed:**
• Subscription activated
• Access granted to all channels/groups
• Subscriber notified
• Expiry date set

⬅️ Back to pending queue"""

    @staticmethod
    def payment_rejected(payment: Payment, subscriber: Subscriber, reason: str) -> str:
        """Payment rejection confirmation for admin."""
        username = f"@{subscriber.username}" if subscriber.username else subscriber.first_name or "Unknown"
        username = Messages._escape(username)
        reason = Messages._escape(reason)
        
        return f"""✅ **Payment Rejected**

📋 Payment ID: PAY-{payment.id}
👤 Subscriber: {username}
❌ Reason: {reason}

✨ **Actions Completed:**
• Payment marked as rejected
• Subscriber notified with reason
• User can resubmit new proof

⬅️ Back to pending queue"""

    @staticmethod
    def broadcast_preview(message: str, subscriber_count: int) -> str:
        """Broadcast message preview."""
        return f"""📢 **Broadcast Preview**

**Your Message:**
{message}

**Target Audience:**
👥 Active Subscribers: {subscriber_count} users

**Estimated Delivery:**
⏰ ~{max(1, subscriber_count // 30)} minutes

Proceed with broadcast?"""

    @staticmethod
    def broadcast_complete(delivered: int, failed: int, blocked: int) -> str:
        """Broadcast completion report."""
        total = delivered + failed + blocked
        success_rate = (delivered / total * 100) if total > 0 else 0
        
        return f"""✅ **Broadcast Complete!**

**Results:**
✅ Delivered: {delivered} ({success_rate:.1f}%)
❌ Failed: {failed}
🚫 Blocked Bot: {blocked}

Total Time: ~{max(1, total // 30)} minutes"""

    # ========================================================================
    # Error Messages
    # ========================================================================

    @staticmethod
    def error_generic() -> str:
        """Generic error message."""
        return """⚠️ **Temporary Issue**

We're experiencing technical difficulties.

Please try again in a few moments.

If this persists, use /support"""

    @staticmethod
    def error_rate_limit() -> str:
        """Rate limit error."""
        return """⏸️ **Too Many Requests**

Please wait a moment before trying again.

Available in: 30 seconds"""

    @staticmethod
    def error_invalid_command() -> str:
        """Invalid command error."""
        return """❓ **Command Not Recognized**

I didn't understand that command.

Available commands: /help

Need assistance? /support"""

    @staticmethod
    def error_maintenance() -> str:
        """Maintenance mode message."""
        return """🔧 **Maintenance Mode**

The bot is currently undergoing maintenance.

Sorry for the inconvenience!"""

    @staticmethod
    def duplicate_payment() -> str:
        """Duplicate payment proof error."""
        return """⚠️ **Duplicate Submission**

You already submitted this payment proof. 

Check /status for updates on your existing payment.

If you need to submit a different payment, please wait 24 hours or contact /support."""
