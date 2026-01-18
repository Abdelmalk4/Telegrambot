# Product Requirements Document (PRD)

## VIP Telegram Subscription Bot MVP

**Document Version:** 1.0  
**Last Updated:** January 5, 2026  
**Product Owner:** [To be assigned]  
**Status:** Draft for Review

---

## Table of Contents

1. Product Overview
2. Features & Functionality
3. Access Control Architecture
4. Edge Cases & Error Handling
5. Database & Storage Requirements
6. User Experience & Commands
7. Trust & Reliability Framework
8. Technical Requirements
9. Success Metrics
10. Future Considerations

---

## 1. Product Overview

### 1.1 Purpose

The VIP Telegram Subscription Bot is a monetization platform that enables content creators to offer paid access to premium Telegram channels and groups through automated subscription management. The bot handles the complete subscriber lifecycle from discovery through payment verification to access provisioning and renewal.

### 1.2 Value Proposition

**For Content Creators (Admins):**

- Monetize exclusive content without complex payment infrastructure
- Automate subscriber management and access control
- Reduce manual overhead in payment verification and member management
- Flexible pricing with multiple subscription tiers
- Built-in payment tracking and verification workflows

**For Subscribers:**

- Clear, transparent subscription process
- Automated access to premium content upon approval
- Simple status tracking and renewal flows
- Human support escalation for payment issues
- Multiple payment duration options

### 1.3 Target Users

**Primary User: Subscribers**

- Demographics: Content consumers aged 18-45
- Tech-savviness: Basic to intermediate Telegram users
- Payment capability: Access to mobile money or bank transfer
- Motivation: Access to exclusive educational content, premium communities, or specialized information

**Secondary User: Admins**

- Demographics: Content creators, community managers, educators
- Tech-savviness: Intermediate Telegram power users
- Role: Manage subscriptions, verify payments, control access
- Motivation: Monetize content while maintaining quality control

### 1.4 High-Level Goals (MVP Scope)

**Primary Goals:**

1. **Revenue Generation:** Enable creators to successfully monetize Telegram communities within 2 weeks of launch
2. **Market Validation:** Achieve 50+ active subscribers across 3+ creator communities in first month
3. **Automation:** Reduce admin manual work by 80% compared to manual membership management
4. **SaaS Readiness:** Build scalable architecture supporting multi-tenant deployment

**Success Criteria:**

- 95% payment verification accuracy
- <5 minute average response time for automated flows
- Zero unauthorized access incidents
- 90% subscriber satisfaction with onboarding process

**Out of Scope for MVP:**

- Automated payment gateway integration (Stripe, PayPal)
- Mobile app or web dashboard
- Multi-language support
- Advanced analytics and reporting
- Referral or affiliate systems
- Content delivery within bot

---

## 2. Features & Functionality

### 2.1 Subscriber Discovery & Onboarding

#### Feature: Initial Bot Interaction

**User Role:** Subscriber (New User)

**User Story:**  
As a new user, I want to understand what the bot offers and how to subscribe so that I can decide whether to purchase access.

**Acceptance Criteria:**

- User sends `/start` command
- Bot responds within 2 seconds with welcome message
- Message includes:
    - Clear description of available premium content
    - List of available subscription plans with prices
    - Payment instructions overview
    - "View Plans" button
- User can navigate to plan selection immediately

**Edge Cases:**

- User has incomplete previous subscription → Show status with renewal option
- User is already active subscriber → Show current status and expiry date
- Bot is under maintenance → Show maintenance message with expected resolution time

**Technical Requirements:**

- Command handler: `/start`
- Database query: Check user_id in subscribers table
- Response time: <2 seconds

---

### 2.2 Plan Selection & Payment Initiation

#### Feature: Browse and Select Subscription Plans

**User Role:** Subscriber

**User Story:**  
As a subscriber, I want to view all available plans and select one that fits my budget so that I can proceed with payment.

**Acceptance Criteria:**

- User clicks "View Plans" or sends `/plans`
- Bot displays all active plans with:
    - Plan name (e.g., "1 Month VIP Access")
    - Duration (days)
    - Price (currency and amount)
    - Description of what's included
    - "Select Plan" button for each
- User selects plan
- Bot displays payment instructions with:
    - Exact amount to pay
    - Payment methods accepted
    - Payment account details
    - Reference number to include
    - "Upload Proof" button

**Edge Cases:**

- No active plans available → Show "Coming soon" message
- User selects disabled plan → Show "Plan no longer available"
- Payment details not configured → Show error and notify admin

**Database Dependencies:**

- `plans` table: Fetch WHERE status = 'active'
- `admin_settings` table: Fetch payment account details

---

### 2.3 Payment Proof Submission

#### Feature: Upload Payment Verification Document

**User Role:** Subscriber

**User Story:**  
As a subscriber, I want to upload proof of my payment so that my subscription can be verified and activated.

**Acceptance Criteria:**

- User clicks "Upload Proof" or sends `/pay`
- Bot prompts: "Please upload your payment receipt or screenshot"
- User uploads image/document
- Bot validates file:
    - Accepts: JPG, PNG, PDF (max 10MB)
    - Rejects other formats with clear error message
- Upon successful upload:
    - Bot confirms receipt
    - Assigns unique payment ID
    - Updates status to "Pending Verification"
    - Provides estimated verification time (e.g., "within 24 hours")
    - Shows `/status` command for tracking
- Admin receives notification in admin panel

**Acceptance Criteria (Validation):**

- File size validation (<10MB)
- File type validation (image or PDF only)
- Duplicate prevention (same file hash within 1 hour)
- Metadata extraction (timestamp, file size)

**Edge Cases:**

- User uploads wrong file type → Clear error: "Please upload JPG, PNG, or PDF only"
- File too large → "File must be under 10MB. Please compress and retry"
- User uploads multiple proofs → Only most recent proof considered, previous marked obsolete
- Network failure during upload → "Upload failed. Please try again"
- User already has pending verification → "You already have a payment pending verification. Use /status to check"

**Technical Requirements:**

- File handler: Accept photo, document types
- Storage: Save to `/payment_proofs/user_{user_id}_{timestamp}.{ext}`
- Database: Insert into `payments` table with status='pending'
- Notification: Send to admin queue

---

### 2.4 Subscription Status Tracking

#### Feature: Check Subscription Status

**User Role:** Subscriber

**User Story:**  
As a subscriber, I want to check my subscription status at any time so that I know when my access expires and whether my payment is approved.

**Acceptance Criteria:**

- User sends `/status`
- Bot responds with:
    - Current status badge (🟡 Pending / 🟢 Active / 🔴 Expired)
    - Plan name and duration
    - Payment status
    - Expiry date (if active)
    - Days remaining (if active)
    - Next action required
- For pending: "Your payment is under review. Estimated verification: 24 hours"
- For active: "Your subscription expires on [DATE]. Click Renew to extend."
- For expired: "Your subscription expired on [DATE]. Click Subscribe to rejoin."

**Edge Cases:**

- New user never subscribed → "You don't have an active subscription. Use /plans to get started"
- Multiple historical subscriptions → Show only current/most recent
- Subscription expires within 3 days → Show renewal reminder with urgency indicator

---

### 2.5 Automated Access Provisioning

#### Feature: Grant Access to Premium Channels and Groups

**User Role:** Subscriber (post-approval)

**User Story:**  
As a subscriber whose payment was approved, I want automatic access to all premium content so that I can start consuming content immediately.

**Acceptance Criteria:**

- Admin approves payment in admin panel
- Bot automatically:
    1. Updates subscriber status to 'active'
    2. Calculates expiry date (approval_date + plan_duration)
    3. Generates unique invite links for all enabled channels/groups
    4. Sends welcome message with:
        - Confirmation of approval
        - Plan details and expiry date
        - Clickable join links for each channel/group
        - Community guidelines
        - `/status` reminder
    5. Logs access grant timestamp
- Subscriber clicks link → Automatically joins channel/group
- Bot monitors join event and marks in database

**Acceptance Criteria (Security):**

- Invite links are single-use or user-specific
- Links expire after 48 hours if not used
- Bot verifies user_id matches approved subscriber before allowing join
- Revoked users cannot use old links

**Edge Cases:**

- Subscriber already in channel/group → Skip invitation, confirm access
- Channel/group deleted → Notify admin, skip that resource
- Bot not admin in target channel/group → Error notification to admin
- User blocks bot → Mark in database, attempt webhook notification
- Multiple channels/groups → Generate separate links for each

**Technical Requirements:**

- Telegram API: `createChatInviteLink()` with member_limit=1
- Telegram API: Verify chat membership status
- Database: Update `subscribers` table, log access grants
- Notification: Send success message with inline keyboard containing join buttons

---

### 2.6 Admin Authentication & Panel Access

#### Feature: Admin Login and Dashboard

**User Role:** Admin

**User Story:**  
As an admin, I want secure access to the admin panel so that I can manage subscribers and payments.

**Acceptance Criteria:**

- Admin sends `/admin` command
- Bot verifies user_id against authorized admin list
- If authorized:
    - Display admin panel with menu:
        - 📋 Pending Payments (badge with count)
        - 👥 Active Subscribers
        - 💰 Plans Management
        - ⚙️ Settings
        - 📊 Quick Stats (total subscribers, pending count, revenue)
- If unauthorized: "Access denied. This command is for admins only."

**Security Requirements:**

- Admin IDs stored in secure configuration/database
- No hardcoded credentials
- Session timeout after 30 minutes of inactivity
- Audit log of all admin actions

**Edge Cases:**

- Multiple admins online simultaneously → All see live data
- Admin loses authorization mid-session → Immediate access revocation
- First-time setup → Super admin initialization flow

---

### 2.7 Payment Verification Workflow

#### Feature: Review and Approve/Reject Payments

**User Role:** Admin

**User Story:**  
As an admin, I want to review payment proofs and approve or reject them so that only paying subscribers gain access.

**Acceptance Criteria:**

- Admin navigates to "Pending Payments" from admin panel
- Bot displays queue of pending payments:
    - Each entry shows:
        - Subscriber username/name
        - Selected plan
        - Amount expected
        - Submission timestamp
        - "View Proof" button
        - "Approve" / "Reject" buttons
- Admin clicks "View Proof" → Bot sends payment proof image/document
- Admin clicks "Approve":
    - Bot triggers access provisioning flow (section 2.5)
    - Removes payment from pending queue
    - Logs approval in database
    - Notifies subscriber
- Admin clicks "Reject":
    - Bot prompts for rejection reason
    - Admin enters reason
    - Bot updates payment status to 'rejected'
    - Notifies subscriber with reason and instructions to resubmit or contact support
    - Logs rejection in database

**Acceptance Criteria (Notifications):**

- Subscriber receives immediate notification of approval/rejection
- Approval notification includes next steps (join links)
- Rejection notification includes clear reason and options

**Edge Cases:**

- Admin approves but access provisioning fails → Rollback approval, notify admin of error
- Payment already processed by another admin → Show "Already processed" alert
- Subscriber cancels while admin reviewing → Mark as cancelled, remove from queue
- Network timeout during approval → Retry mechanism, prevent duplicate approvals

---

### 2.8 Plan Management

#### Feature: Create, Edit, and Manage Subscription Plans

**User Role:** Admin

**User Story:**  
As an admin, I want to create and modify subscription plans so that I can offer different pricing options to subscribers.

**Acceptance Criteria (Create Plan):**

- Admin selects "Plans Management" → "Add New Plan"
- Bot prompts for:
    1. Plan name (e.g., "3 Month VIP")
    2. Duration in days
    3. Price
    4. Currency
    5. Description (what's included)
- Bot validates input:
    - Duration > 0
    - Price > 0
    - All fields provided
- Bot saves plan with status='active'
- Confirmation message shown

**Acceptance Criteria (Edit Plan):**

- Admin views list of all plans
- Admin selects plan to edit
- Bot shows current values with edit options
- Admin modifies fields
- Bot updates plan (existing subscribers unaffected)

**Acceptance Criteria (Disable Plan):**

- Admin can toggle plan status (active/inactive)
- Inactive plans hidden from subscriber view
- Existing subscribers on disabled plan remain active

**Edge Cases:**

- Duplicate plan name → Allow but warn admin
- Deleting plan with active subscribers → Prevent deletion, allow disable only
- Editing plan with pending payments → Warn admin that pending payments reference old values

---

### 2.9 Access Control Management

#### Feature: Enable/Disable Channels and Groups

**User Role:** Admin

**User Story:**  
As an admin, I want to control which channels and groups subscribers can access so that I can manage my content distribution.

**Acceptance Criteria:**

- Admin navigates to "Settings" → "Access Control"
- Bot displays list of configured channels/groups:
    - Channel/Group name
    - Link or @username
    - Status toggle (Enabled/Disabled)
    - Member count
- Admin can:
    - Add new channel/group (provide link or @username)
    - Toggle enable/disable for each
    - Remove channel/group from system
- When channel/group disabled:
    - New subscribers don't receive join link
    - Existing subscribers retain access (manual revocation if needed)
- When channel/group enabled:
    - All future subscribers receive join link

**Validation Requirements:**

- Bot must be admin in channel/group
- Verify bot permissions (invite users, manage chat)
- Test invite link generation

**Edge Cases:**

- Bot removed as admin from channel → Auto-disable and alert admin
- Private channel converted to public → System continues working
- Admin adds channel while subscribers have pending approvals → Retroactive link generation upon approval

---

### 2.10 Subscription Renewal Flow

#### Feature: Renew Expired or Expiring Subscription

**User Role:** Subscriber

**User Story:**  
As a subscriber with expiring access, I want to renew my subscription easily so that I don't lose access to content.

**Acceptance Criteria:**

- Bot sends renewal reminder 3 days before expiry:
    - "Your subscription expires in 3 days. Click Renew to continue access."
    - "Renew Now" button
- On expiry date:
    - Bot revokes access (removes from channels/groups)
    - Sends notification: "Your subscription has expired. Click Subscribe to rejoin."
- Subscriber clicks Renew/Subscribe:
    - Bot shows available plans (same as new subscription flow)
    - Subscriber selects plan and uploads payment proof
    - Standard verification flow applies
- Upon renewal approval:
    - New expiry date calculated from approval date
    - Access re-granted

**Edge Cases:**

- Subscriber renews before expiry → New duration added to current expiry date
- Subscriber renews after expiry → Access re-granted from approval date
- Subscriber changes plan during renewal → New plan terms apply
- Multiple renewals in queue → Process in order, only last one counts

---

## 3. Access Control Architecture

### 3.1 Unified Access Logic

The bot implements a centralized access control system that manages subscriber permissions across all premium resources.

**Core Principles:**

1. **Single Source of Truth:** The `subscribers` table in the database is the authoritative record of access rights
2. **Automatic Provisioning:** Access is granted immediately upon payment approval without manual intervention
3. **Centralized Revocation:** Subscription expiry automatically triggers removal from all channels/groups
4. **Admin-Controlled Resources:** Admins determine which channels/groups are included in subscriptions

### 3.2 Access Grant Workflow

```
Payment Approved
    ↓
Update subscriber status = 'active'
    ↓
Calculate expiry_date = NOW() + plan_duration
    ↓
Query enabled channels/groups from admin_settings
    ↓
For each enabled resource:
    ├─ Generate unique invite link
    ├─ Send link to subscriber
    └─ Log access grant
    ↓
Monitor join events
    ↓
Mark resources as joined in database
```

### 3.3 Access Revocation Workflow

```
Daily Cron Job (checks expiry)
    ↓
Query subscribers WHERE expiry_date < NOW() AND status = 'active'
    ↓
For each expired subscriber:
    ├─ Update status = 'expired'
    ├─ Query all joined channels/groups
    ├─ For each resource:
    │   ├─ Remove user from chat via Telegram API
    │   └─ Log revocation event
    └─ Send expiry notification to subscriber
```

### 3.4 Rejoin Prevention Mechanism

**Problem:** Prevent subscribers from rejoining via cached invite links or direct group/channel search.

**Solution:**

1. **Invite Link Expiration:** All invite links expire after 48 hours or single use
2. **Bot-Gated Access:** Channels/groups require bot approval for new members
3. **Membership Verification:** Bot monitors join events and verifies against active subscriber list
4. **Automatic Removal:** Unauthorized joins trigger immediate removal and notification
5. **Database Tracking:** All legitimate joins logged with timestamps

**Implementation:**

- Channel/Group settings: "Approve New Members" enabled
- Bot receives join request → Checks subscriber status
- If status ≠ 'active': Decline request
- If status = 'active' AND within expiry: Approve request

### 3.5 Admin Control Panel for Access

Admins can manage access in real-time through the settings panel:

**Toggle Channel/Group Inclusion:**

- Enabled → All future and approved-pending subscribers receive access
- Disabled → New subscribers don't receive access, existing subscribers unaffected

**Manual Access Override (Future Enhancement):**

- Grant temporary access (e.g., for trials or support)
- Immediately revoke access (e.g., for policy violations)

### 3.6 Edge Case Handling

**Scenario: Admin Adds New Channel After Subscriptions Active**

- Existing active subscribers: Bot can retroactively send invite links via broadcast
- Admin triggers "Refresh Access" command
- Bot queries active subscribers and sends new channel links

**Scenario: Bot Loses Admin Rights**

- Access control fails
- Bot detects permission error
- Immediate alert sent to admin
- Channel/Group automatically disabled in system
- Admin resolves permissions and re-enables

**Scenario: Subscriber Rejoins After Manual Kick**

- Bot detects join event
- Checks subscriber status
- If expired: Auto-kick with explanation message
- If active: Allow and log

---

## 4. Edge Cases & Error Handling

### 4.1 Payment-Related Edge Cases

#### 4.1.1 Existing Subscriber Renewals

**Scenario:** Active subscriber submits payment for renewal before expiry.

**Expected Behavior:**

- Accept payment proof as renewal
- Upon approval, extend expiry date by plan duration from current expiry date
- Example: Current expiry Jan 15, renews with 30-day plan → New expiry Feb 14

**Edge Case Handling:**

- If renewed after expiry: Calculate from approval date instead
- If multiple renewals pending: Queue them, process in submission order

#### 4.1.2 Payment Under/Overpayment

**Scenario:** Subscriber submits proof showing different amount than plan price.

**Underpayment:**

- Admin sees discrepancy in verification panel (highlighted in red)
- Admin can:
    - Reject with reason: "Amount insufficient. Required: $X, Paid: $Y"
    - Partially approve (if policy allows)

**Overpayment:**

- Admin sees discrepancy (highlighted in blue)
- Admin can:
    - Approve and note excess in comments
    - Contact subscriber via support to discuss refund or credit

**System Support:**

- Admin panel shows expected vs. claimed amount
- Flag discrepancies >10% automatically

#### 4.1.3 Invalid or Unclear Proof Uploads

**Scenario:** Payment proof is unreadable, wrong document, or fraudulent.

**Handling:**

- Admin rejects with specific reason:
    - "Image too blurry. Please upload clearer photo"
    - "This appears to be an invoice, not payment confirmation"
    - "Transaction details don't match"
- Subscriber can resubmit without starting new flow
- Track rejection count (flag if >3 rejections)

#### 4.1.4 Duplicate Payment Submissions

**Scenario:** Subscriber uploads same payment proof multiple times.

**Detection:**

- Hash file contents
- Check for duplicate hash in payments table within 24-hour window

**Handling:**

- Prevent submission: "You already submitted this payment proof. Check /status for updates."
- If legitimately resubmitting: Allow after 24 hours or after admin rejection

### 4.2 Access Control Edge Cases

#### 4.2.1 Multiple Devices

**Scenario:** Subscriber accesses bot from different devices.

**Expected Behavior:**

- Single user_id across all devices (Telegram account-based)
- Subscription status syncs automatically
- Payment history accessible from any device

**No Special Handling Required:** Telegram's architecture ensures consistency.

#### 4.2.2 Bot Restart or Downtime

**Scenario:** Bot crashes or undergoes maintenance.

**Handling:**

**State Persistence:**

- All data in database (not in-memory)
- On restart, bot resumes from last known state
- No data loss

**Pending Operations:**

- Payment approvals in progress: Admin must re-approve (safe default)
- Scheduled access revocations: Cron job re-runs, catches missed expiries
- Unsent notifications: Queue-based system retries

**User Communication:**

- Maintenance mode: Auto-reply with "Bot temporarily unavailable. Back soon."
- Status page (optional): Link to external status tracker

#### 4.2.3 Subscriber Blocks Bot

**Scenario:** Subscriber blocks bot after payment but before approval.

**Detection:**

- Telegram API error on message send

**Handling:**

- Log block event in database
- Payment remains in pending queue
- Admin can still approve
- When approved, attempt to send notification (will fail)
- If subscriber unblocks later: Receive delayed notification, can use `/status` to check

**Access Provisioning:**

- Invite links generated but not deliverable
- If subscriber sends `/join` command later: Bot sends links retroactively

#### 4.2.4 Channel/Group Deleted or Bot Removed

**Scenario:** Admin deletes channel/group or removes bot admin rights.

**Detection:**

- Periodic health check (every 6 hours)
- Error on invite link generation

**Handling:**

- Immediate notification to admin: "Bot lost access to [CHANNEL_NAME]"
- Auto-disable channel/group in system
- Active subscribers maintain access if already joined
- New subscribers don't receive link for that resource
- Admin must fix and re-enable manually

### 4.3 User Experience Edge Cases

#### 4.3.1 Command Spam or Abuse

**Scenario:** User sends multiple commands rapidly.

**Handling:**

- Rate limiting: Max 10 commands per minute
- If exceeded: "Please slow down. Try again in a moment."
- Anti-flood built into Telegram Bot API

#### 4.3.2 Unclear User Input

**Scenario:** User sends unrecognized text or commands.

**Handling:**

- Contextual response based on last interaction
- If idle: "I didn't understand that. Type /help to see available commands."
- Suggest nearest command match if possible

#### 4.3.3 Time Zone Confusion

**Scenario:** Expiry dates shown in different timezone than user's local time.

**Handling:**

- Store all timestamps in UTC
- Display dates with timezone indicator (e.g., "Jan 15, 2026 10:00 AM UTC")
- (Future) Allow user to set preferred timezone

### 4.4 Admin Workflow Edge Cases

#### 4.4.1 Concurrent Admin Actions

**Scenario:** Two admins approve the same payment simultaneously.

**Handling:**

- Database transaction lock on payment record
- First approval succeeds
- Second approval sees "Already processed by [ADMIN_NAME]"
- Prevents double-provisioning

#### 4.4.2 Admin Accidentally Rejects Valid Payment

**Scenario:** Admin clicks reject instead of approve.

**Handling:**

- Rejection reason required (forces deliberation)
- (Future) Undo action within 5 minutes
- Subscriber can resubmit same proof
- Admin notes/comments for audit trail

#### 4.4.3 Admin Modifies Plan While Payments Pending

**Scenario:** Admin changes plan price while payments are in verification queue.

**Handling:**

- Pending payments reference plan_id and snapshot original price
- Admin panel shows original plan details for pending payments
- New plan values only affect future subscriptions

---

## 5. Database & Storage Requirements

### 5.1 Database Schema

#### Table: `subscribers`

Stores subscriber information and subscription status.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Unique subscriber record ID|
|user_id|BIGINT|UNIQUE, NOT NULL|Telegram user ID|
|username|VARCHAR(255)|NULL|Telegram username (optional)|
|first_name|VARCHAR(255)|NULL|User's first name|
|last_name|VARCHAR(255)|NULL|User's last name|
|status|ENUM|NOT NULL, DEFAULT 'inactive'|'inactive', 'pending', 'active', 'expired'|
|current_plan_id|INTEGER|FOREIGN KEY → plans(id), NULL|Currently active plan|
|subscription_start|DATETIME|NULL|When subscription became active|
|subscription_expiry|DATETIME|NULL|When subscription expires|
|last_payment_id|INTEGER|FOREIGN KEY → payments(id), NULL|Most recent payment|
|created_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP|Account creation|
|updated_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP ON UPDATE|Last modification|

**Indexes:**

- `idx_user_id` on user_id (primary lookup)
- `idx_status_expiry` on (status, subscription_expiry) (expiry checks)

---

#### Table: `payments`

Tracks all payment submissions and verifications.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Unique payment ID|
|subscriber_id|INTEGER|FOREIGN KEY → subscribers(id), NOT NULL|Who paid|
|plan_id|INTEGER|FOREIGN KEY → plans(id), NOT NULL|Which plan|
|plan_snapshot|JSON|NOT NULL|Plan details at time of payment|
|amount_expected|DECIMAL(10,2)|NOT NULL|Expected payment amount|
|currency|VARCHAR(10)|NOT NULL|Currency code (USD, EUR, etc.)|
|proof_file_path|VARCHAR(500)|NOT NULL|Path to uploaded proof|
|proof_file_hash|VARCHAR(64)|NOT NULL|SHA-256 hash for duplicate detection|
|status|ENUM|NOT NULL, DEFAULT 'pending'|'pending', 'approved', 'rejected'|
|reviewed_by|BIGINT|NULL|Admin user_id who reviewed|
|review_timestamp|DATETIME|NULL|When reviewed|
|rejection_reason|TEXT|NULL|If rejected, why|
|submitted_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP|Submission time|
|notes|TEXT|NULL|Admin notes|

**Indexes:**

- `idx_subscriber_status` on (subscriber_id, status)
- `idx_status_submitted` on (status, submitted_at) (pending queue)
- `idx_proof_hash` on proof_file_hash (duplicate detection)

---

#### Table: `plans`

Defines available subscription plans.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Unique plan ID|
|name|VARCHAR(255)|NOT NULL|Plan display name|
|duration_days|INTEGER|NOT NULL, CHECK > 0|Subscription length in days|
|price|DECIMAL(10,2)|NOT NULL, CHECK > 0|Plan price|
|currency|VARCHAR(10)|NOT NULL|Currency code|
|description|TEXT|NULL|What's included|
|status|ENUM|NOT NULL, DEFAULT 'active'|'active', 'inactive'|
|created_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP|Plan creation|
|updated_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP ON UPDATE|Last modification|

**Indexes:**

- `idx_status` on status (active plans lookup)

---

#### Table: `admin_settings`

Stores bot configuration and admin settings.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Setting ID|
|setting_key|VARCHAR(100)|UNIQUE, NOT NULL|Setting identifier|
|setting_value|TEXT|NOT NULL|Setting value (JSON for complex data)|
|updated_at|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP ON UPDATE|Last change|

**Key Settings:**

- `authorized_admins`: JSON array of admin user_ids
- `payment_methods`: JSON object with payment account details
- `welcome_message`: Text for /start command
- `channels_groups`: JSON array of enabled channels/groups

---

#### Table: `access_grants`

Logs when subscribers are granted or revoked access.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Grant record ID|
|subscriber_id|INTEGER|FOREIGN KEY → subscribers(id), NOT NULL|Subscriber|
|resource_type|ENUM|NOT NULL|'channel', 'group'|
|resource_id|VARCHAR(255)|NOT NULL|Telegram chat ID or username|
|resource_name|VARCHAR(255)|NOT NULL|Display name|
|action|ENUM|NOT NULL|'granted', 'revoked'|
|granted_at|DATETIME|NULL|When access granted|
|revoked_at|DATETIME|NULL|When access revoked|
|invite_link|TEXT|NULL|Generated invite link|
|joined|BOOLEAN|DEFAULT FALSE|Whether user actually joined|

**Indexes:**

- `idx_subscriber_resource` on (subscriber_id, resource_id)
- `idx_action` on action (revocation queries)

---

#### Table: `audit_log`

Tracks all admin actions for security and accountability.

|Column|Type|Constraints|Description|
|---|---|---|---|
|id|INTEGER|PRIMARY KEY, AUTO_INCREMENT|Log entry ID|
|admin_user_id|BIGINT|NOT NULL|Admin who performed action|
|action_type|VARCHAR(50)|NOT NULL|Action category|
|action_details|JSON|NULL|Additional context|
|target_user_id|BIGINT|NULL|Affected subscriber (if applicable)|
|timestamp|DATETIME|NOT NULL, DEFAULT CURRENT_TIMESTAMP|When action occurred|

**Indexes:**

- `idx_admin_timestamp` on (admin_user_id, timestamp)
- `idx_action_type` on action_type

---

### 5.2 File Storage Requirements

#### Payment Proof Storage

**Storage Location:**

- Path structure: `/payment_proofs/{user_id}/{payment_id}_{timestamp}.{ext}`
- Example: `/payment_proofs/123456789/42_20260105_143022.jpg`

**Requirements:**

- Maximum file size: 10 MB
- Accepted formats: JPG, PNG, PDF
- Retention period: 90 days after payment review
- Backup: Daily backup to external storage
- Access control: Only bot and authorized admins

**Metadata:**

- File hash (SHA-256) stored in database
- Original filename logged
- Upload timestamp
- File size

**Storage Estimates:**

- Average file size: 500 KB
- Expected daily uploads: 50-100
- Monthly storage needed: ~1.5-3 GB
- Annual storage (with cleanup): ~10-20 GB

---

### 5.3 Data Retention Policy

**Active Data (Keep Indefinitely):**

- Active subscriber records
- Current plans
- Admin settings

**Historical Data (Retain 1 Year):**

- Expired subscriber records
- Approved/rejected payments
- Access grant logs

**Temporary Data (Retain 90 Days):**

- Payment proof files
- Pending payment records (auto-clean after resolution)

**Compliance:**

- User data deletion on request (GDPR/CCPA compliance)

- Export user data capability
- Anonymization of deleted user records (retain aggregate stats only)

---

### 5.4 Database Performance Considerations

**Expected Load:**

- Concurrent users: 100-500
- Daily transactions: 500-1000
- Database size (Year 1): ~5 GB

**Optimization Strategies:**

- Index optimization on frequently queried columns
- Prepared statements for all queries (SQL injection prevention)
- Connection pooling (max 20 concurrent connections)
- Query result caching for static data (plans, settings)
- Batch operations for access revocation cron jobs

**Backup Strategy:**

- Automated daily full backups (retained 30 days)
- Hourly incremental backups (retained 7 days)
- Weekly offsite backup replication
- Recovery Time Objective (RTO): 1 hour
- Recovery Point Objective (RPO): 1 hour

---

## 6. User Experience & Commands

### 6.1 Subscriber Commands Reference

| Command      | Description                           | Access Level        | Response Time |
| ------------ | ------------------------------------- | ------------------- | ------------- |
| `/start`     | Initialize bot, view welcome message  | All users           | <2 seconds    |
| `/plans`     | View available subscription plans     | All users           | <2 seconds    |
| `/subscribe` | Begin subscription process            | All users           | <2 seconds    |
| `/pay`       | Upload payment proof                  | All users           | <3 seconds    |
| `/status`    | Check subscription status             | Registered users    | <2 seconds    |
| `/join`      | Get access links (if approved)        | Active subscribers  | <3 seconds    |
| `/renew`     | Renew expired subscription            | Expired subscribers | <2 seconds    |
| `/help`      | View command list and support options | All users           | <1 second     |
| `/support`   | Contact human support                 | All users           | <2 seconds    |

---

### 6.2 Subscriber User Flow & Messages

#### 6.2.1 New User Onboarding Flow

**Step 1: Initial Contact**

**User Action:** `/start`

**Bot Response:**

```
👋 Welcome to [COMMUNITY NAME] VIP Access!

Get exclusive access to:
✅ Premium educational content
✅ Private community discussions
✅ Weekly live Q&A sessions
✅ Resource library and templates

Choose your subscription plan to get started:

[View Available Plans]
```

---

**Step 2: Plan Selection**

**User Action:** Clicks "View Available Plans" or sends `/plans`

**Bot Response:**

```
💎 Available Subscription Plans:

1️⃣ **1 Month VIP Access**
   Duration: 30 days
   Price: $29.99 USD
   Perfect for: Testing the community

2️⃣ **3 Month VIP Access** 🔥 POPULAR
   Duration: 90 days
   Price: $79.99 USD ($26.66/month)
   Save: 11% vs monthly

3️⃣ **1 Year VIP Access** ⭐ BEST VALUE
   Duration: 365 days
   Price: $249.99 USD ($20.83/month)
   Save: 31% vs monthly

[Select 1 Month] [Select 3 Months] [Select 1 Year]
```

---

**Step 3: Payment Instructions**

**User Action:** Selects plan (e.g., "Select 3 Months")

**Bot Response:**

```
✅ You selected: **3 Month VIP Access**
💰 Amount: $79.99 USD

**Payment Instructions:**

Please send payment to:
📱 Mobile Money: +1-555-123-4567
🏦 Bank Transfer:
   Account: 1234567890
   Bank: Example Bank
   Name: John Creator

⚠️ IMPORTANT: Include reference code: VIP{USER_ID}

After payment, upload your receipt or screenshot below:

[Upload Payment Proof]

Need help? Use /support
```

---

**Step 4: Proof Upload**

**User Action:** Clicks "Upload Payment Proof" or sends `/pay`

**Bot Response:**

```
📤 Please upload your payment receipt or screenshot.

Accepted formats: JPG, PNG, PDF (max 10MB)
```

**User Action:** Uploads image

**Bot Response (Success):**

```
✅ Payment proof received!

📋 Payment ID: PAY-12345
⏳ Status: Pending Verification

Your payment is under review. We typically verify payments within 24 hours.

You'll receive a notification once approved.

Check status anytime: /status

❓ Questions? Use /support
```

**Bot Response (Error - Invalid Format):**

```
❌ Invalid file format

Please upload JPG, PNG, or PDF only.
Maximum file size: 10MB

Try again: [Upload Payment Proof]
```

---

**Step 5: Pending Status Check**

**User Action:** `/status`

**Bot Response:**

```
📊 Your Subscription Status

🟡 **Status:** Pending Verification
📋 Payment ID: PAY-12345
💎 Plan: 3 Month VIP Access
💰 Amount: $79.99 USD
📅 Submitted: Jan 5, 2026 at 2:30 PM

⏳ Your payment is under review.
Estimated verification: Within 24 hours

We'll notify you once approved!

Need help? Use /support
```

---

#### 6.2.2 Approval & Access Flow

**Bot-Initiated: Approval Notification**

**Trigger:** Admin approves payment

**Bot Message:**

```
🎉 Welcome to the VIP Community!

✅ Your payment has been approved!

📋 Subscription Details:
💎 Plan: 3 Month VIP Access
📅 Valid Until: April 5, 2026
⏰ Days Remaining: 90

**Access Your Premium Content:**

📺 [Join Premium Channel]
👥 [Join VIP Discussion Group]

📖 **Community Guidelines:**
• Be respectful and supportive
• No spam or self-promotion
• Keep discussions on-topic

✅ You're all set! Enjoy your access.

Track your subscription: /status
Need help? /support
```

---

**User Action (Alternative):** `/join`

**Bot Response (If Approved):**

```
✅ Your VIP Access Links:

📺 [Join Premium Channel]
👥 [Join VIP Discussion Group]

⚠️ Links expire in 48 hours. Join now!

Valid until: April 5, 2026
```

**Bot Response (If Not Approved):**

```
❌ Access Not Available

Your subscription is not active.
Current status: Pending Verification

Use /status to check your subscription status.
```

---

#### 6.2.3 Active Subscription Management

**User Action:** `/status` (Active Subscriber)

**Bot Response:**

```
📊 Your Subscription Status

🟢 **Status:** Active
💎 Plan: 3 Month VIP Access
📅 Valid Until: April 5, 2026
⏰ Days Remaining: 89

✅ Access granted to:
📺 Premium Channel
👥 VIP Discussion Group

Access links: /join
Renew subscription: /renew

Questions? /support
```

---

#### 6.2.4 Renewal & Expiry Flow

**Bot-Initiated: Renewal Reminder (3 Days Before)**

**Trigger:** Subscription expires in 3 days

**Bot Message:**

```
⏰ Subscription Expiring Soon!

Your VIP access expires in **3 days** (April 5, 2026).

Don't lose access to:
✅ Premium educational content
✅ Private community discussions
✅ Live Q&A sessions

[Renew Now] [View Plans]

⚠️ After expiry, you'll be removed from all VIP channels and groups.
```

---

**Bot-Initiated: Expiry Notification**

**Trigger:** Subscription expires (automated)

**Bot Message:**

```
⚠️ Subscription Expired

Your VIP access expired on April 5, 2026.

You've been removed from:
📺 Premium Channel
👥 VIP Discussion Group

**Want to rejoin?**

[View Plans] [Renew Subscription]

We'd love to have you back!

Questions? /support
```

---

**User Action:** `/renew` or clicks "Renew Subscription"

**Bot Response:**

```
🔄 Renew Your Subscription

💎 Available Plans:

[Same plan selection interface as initial subscription]
```

---

#### 6.2.5 Support & Help

**User Action:** `/help`

**Bot Response:**

```
📖 Available Commands:

🔹 /plans - View subscription options
🔹 /subscribe - Start subscription process
🔹 /pay - Upload payment proof
🔹 /status - Check subscription status
🔹 /join - Get access links
🔹 /renew - Renew subscription
🔹 /support - Contact support

❓ **Need Help?**
Use /support to speak with a human.

🌐 Website: [LINK]
📧 Email: support@example.com
```

---

**User Action:** `/support`

**Bot Response:**

```
💬 Human Support

Need assistance? We're here to help!

**Contact Options:**

📧 Email: support@example.com
   Response time: 24-48 hours

📱 Telegram: @SupportUsername
   Available: Mon-Fri, 9 AM - 5 PM UTC

**Before Contacting:**
• Have your Payment ID ready (use /status)
• Describe your issue clearly
• Include screenshots if helpful

📋 Your Info:
User ID: {user_id}
Status: {current_status}
Payment ID: {payment_id if exists}

[Email Support] [Message on Telegram]
```

---

### 6.3 Admin Commands Reference

|Command|Description|Response Time|
|---|---|---|
|`/admin`|Access admin panel|<2 seconds|
|`/pending`|View pending payment queue|<3 seconds|
|`/subscribers`|List active subscribers|<3 seconds|
|`/plans`|Manage subscription plans|<2 seconds|
|`/settings`|Bot configuration|<2 seconds|
|`/broadcast`|Send message to all subscribers|<5 seconds|
|`/stats`|View analytics dashboard|<3 seconds|

---

### 6.4 Admin User Flow & Interface

#### 6.4.1 Admin Panel Home

**Admin Action:** `/admin`

**Bot Response:**

```
🔐 Admin Panel

📊 **Quick Stats:**
👥 Active Subscribers: 127
⏳ Pending Payments: 8
💰 This Month Revenue: $2,479.71
📅 Expiring This Week: 12

**Management:**
📋 [Pending Payments (8)]
👥 [Active Subscribers]
💰 [Plans Management]
⚙️ [Settings]
📊 [Detailed Analytics]
📢 [Broadcast Message]

Last updated: Just now
```

---

#### 6.4.2 Pending Payments Queue

**Admin Action:** Clicks "Pending Payments" or sends `/pending`

**Bot Response:**

```
📋 Pending Payment Verifications (8)

**Payment #1**
👤 User: @johnsmith (John S.)
💎 Plan: 3 Month VIP ($79.99)
📅 Submitted: Jan 5, 2026 - 2:30 PM
⏰ Waiting: 4 hours

[View Proof] [Approve ✅] [Reject ❌]

**Payment #2**
👤 User: @janedoe (Jane D.)
💎 Plan: 1 Month VIP ($29.99)
📅 Submitted: Jan 5, 2026 - 1:15 PM
⏰ Waiting: 5 hours

[View Proof] [Approve ✅] [Reject ❌]

[Load More...]

⬅️ [Back to Admin Panel]
```

---

**Admin Action:** Clicks "View Proof" for Payment #1

**Bot Response:**

```
📸 Payment Proof - Payment #1

👤 Subscriber: @johnsmith (John S.)
💎 Plan: 3 Month VIP Access
💰 Expected Amount: $79.99 USD
📅 Submitted: Jan 5, 2026 at 2:30 PM
📋 Payment ID: PAY-12345

[Bot sends the uploaded image/document]

**Actions:**

✅ [Approve Payment]
❌ [Reject Payment]
📝 [Add Note]

⬅️ [Back to Queue]
```

---

**Admin Action:** Clicks "Approve Payment"

**Bot Response:**

```
✅ Payment Approved Successfully!

📋 Payment ID: PAY-12345
👤 Subscriber: @johnsmith

✨ Actions Completed:
• Subscription activated
• Access granted to all channels/groups
• Subscriber notified
• Expiry set to April 5, 2026

⬅️ [Back to Pending Queue]
```

**Simultaneous Action:** Bot sends approval notification to subscriber (see section 6.2.2)

---

**Admin Action:** Clicks "Reject Payment"

**Bot Response:**

```
❌ Reject Payment

📋 Payment ID: PAY-12345
👤 Subscriber: @johnsmith

Please select or enter rejection reason:

🔘 Amount insufficient
🔘 Proof unclear/unreadable
🔘 Wrong payment method
🔘 Transaction details don't match
🔘 Suspected fraud
✏️ [Custom Reason]

⬅️ [Cancel]
```

---

**Admin Action:** Selects reason (e.g., "Amount insufficient")

**Bot Response:**

```
✅ Payment Rejected

📋 Payment ID: PAY-12345
👤 Subscriber: @johnsmith
❌ Reason: Amount insufficient

✨ Actions Completed:
• Payment marked as rejected
• Subscriber notified with reason
• User can resubmit new proof

⬅️ [Back to Pending Queue]
```

**Simultaneous Action:** Bot sends rejection notification to subscriber:

```
❌ Payment Verification Failed

📋 Payment ID: PAY-12345
💎 Plan: 3 Month VIP Access

**Reason:** Amount insufficient

Please review and submit correct payment proof:
[Upload New Proof]

Need help? /support
Admin will review within 24 hours.
```

---

#### 6.4.3 Active Subscribers Management

**Admin Action:** Clicks "Active Subscribers" or sends `/subscribers`

**Bot Response:**

```
👥 Active Subscribers (127)

**Filter:** [All] [Expiring Soon] [Recently Joined]
**Sort:** [Expiry Date ↓] [Join Date] [Plan]

---

1. @johnsmith (John S.)
   💎 3 Month VIP
   📅 Expires: April 5, 2026 (89 days)
   [View Details] [Revoke Access]

2. @janedoe (Jane D.)
   💎 1 Year VIP
   📅 Expires: Jan 5, 2027 (365 days)
   [View Details] [Revoke Access]

3. @mikebrown (Mike B.)
   💎 1 Month VIP
   📅 Expires: Jan 20, 2026 (15 days) ⚠️
   [View Details] [Revoke Access]

[Load More...] (showing 3 of 127)

⬅️ [Back to Admin Panel]
```

---

**Admin Action:** Clicks "View Details" for subscriber

**Bot Response:**

```
👤 Subscriber Details

**User Info:**
Name: John Smith
Username: @johnsmith
User ID: 123456789
Telegram: [Open Chat]

**Subscription:**
💎 Plan: 3 Month VIP Access
📅 Start Date: Jan 5, 2026
📅 Expiry Date: April 5, 2026
⏰ Days Remaining: 89
🟢 Status: Active

**Payment History:**
1. PAY-12345 - $79.99 - Approved (Jan 5, 2026)

**Access Granted:**
✅ Premium Channel (Joined Jan 5)
✅ VIP Discussion Group (Joined Jan 5)

**Actions:**
🔄 [Extend Subscription]
❌ [Revoke Access]
📝 [Add Admin Note]
📧 [Send Direct Message]

⬅️ [Back to Subscribers]
```

---

#### 6.4.4 Plans Management

**Admin Action:** Clicks "Plans Management" or sends `/plans`

**Bot Response:**

```
💰 Subscription Plans Management

**Active Plans (3):**

1️⃣ **1 Month VIP Access**
   Duration: 30 days | Price: $29.99 USD
   Subscribers: 45 active
   [Edit] [Disable] [View Stats]

2️⃣ **3 Month VIP Access**
   Duration: 90 days | Price: $79.99 USD
   Subscribers: 62 active
   [Edit] [Disable] [View Stats]

3️⃣ **1 Year VIP Access**
   Duration: 365 days | Price: $249.99 USD
   Subscribers: 20 active
   [Edit] [Disable] [View Stats]

**Inactive Plans (1):**
❌ Trial Week (7 days, $9.99) - 0 active
   [Edit] [Enable]

[➕ Add New Plan]

⬅️ [Back to Admin Panel]
```

---

**Admin Action:** Clicks "Add New Plan"

**Bot Response:**

```
➕ Create New Subscription Plan

Step 1 of 5: Plan Name
Enter a descriptive name (e.g., "6 Month Premium"):

⬅️ [Cancel]
```

**Admin Action:** Enters "6 Month Premium"

**Bot Response:**

```
➕ Create New Subscription Plan

✅ Plan Name: 6 Month Premium

Step 2 of 5: Duration
Enter duration in days:

⬅️ [Back] [Cancel]
```

**Admin Action:** Enters "180"

**Bot Response:**

```
➕ Create New Subscription Plan

✅ Plan Name: 6 Month Premium
✅ Duration: 180 days (6 months)

Step 3 of 5: Price
Enter price amount (numbers only):

⬅️ [Back] [Cancel]
```

**Admin Action:** Enters "139.99"

**Bot Response:**

```
➕ Create New Subscription Plan

✅ Plan Name: 6 Month Premium
✅ Duration: 180 days (6 months)
✅ Price: $139.99

Step 4 of 5: Currency
Select currency:

[USD] [EUR] [GBP] [Custom]

⬅️ [Back] [Cancel]
```

**Admin Action:** Selects "USD"

**Bot Response:**

```
➕ Create New Subscription Plan

✅ Plan Name: 6 Month Premium
✅ Duration: 180 days (6 months)
✅ Price: $139.99 USD

Step 5 of 5: Description
Enter what's included (optional, skip with /skip):

⬅️ [Back] [Cancel]
```

**Admin Action:** Enters description or `/skip`

**Bot Response:**

```
✅ Plan Created Successfully!

💎 **6 Month Premium**
   Duration: 180 days
   Price: $139.99 USD
   Status: Active

This plan is now visible to all users.

[View All Plans] [Create Another]

⬅️ [Back to Admin Panel]
```

---

#### 6.4.5 Settings & Configuration

**Admin Action:** Clicks "Settings" or sends `/settings`

**Bot Response:**

```
⚙️ Bot Settings & Configuration

**Access Control:**
📺 [Manage Channels & Groups]
🔐 [Authorized Admins]

**Payment Configuration:**
💳 [Payment Methods & Accounts]
📝 [Payment Instructions]

**Messaging:**
💬 [Welcome Message]
📢 [Renewal Reminders]
❌ [Rejection Reasons]

**Advanced:**
🔧 [Bot Behavior]
🗄️ [Data Export]
📊 [Audit Log]

⬅️ [Back to Admin Panel]
```

---

**Admin Action:** Clicks "Manage Channels & Groups"

**Bot Response:**

```
📺 Channels & Groups Access Control

**Configured Resources (2):**

1. 📺 **Premium Educational Channel**
   ID: @premiumchannel
   Status: 🟢 Enabled
   Members: 115 active subscribers
   [Disable] [Test Access] [Remove]

2. 👥 **VIP Discussion Group**
   ID: @vipdiscussion
   Status: 🟢 Enabled
   Members: 112 active subscribers
   [Disable] [Test Access] [Remove]

[➕ Add Channel/Group]

**Legend:**
🟢 Enabled - New subscribers get access
🔴 Disabled - New subscribers don't get access

⬅️ [Back to Settings]
```

---

**Admin Action:** Clicks "Add Channel/Group"

**Bot Response:**

```
➕ Add Channel or Group

Please provide the channel/group information:

**Option 1:** Forward a message from the channel/group

**Option 2:** Send the @username or invite link

⚠️ Important: Make sure the bot is added as administrator with these permissions:
• Invite users via link
• Manage chat

⬅️ [Cancel]
```

**Admin Action:** Forwards message or sends username

**Bot Response (If Valid):**

```
✅ Channel Added Successfully!

📺 **Premium Content Hub**
   Type: Channel
   ID: @premiumhub
   Members: 0 (new)
   Status: 🟢 Enabled

✅ Bot permissions verified
✅ Invite link generation tested

New subscribers will now receive access to this channel.

**Want to grant access to existing subscribers?**
[Send Retroactive Invites] [Skip]

⬅️ [Back to Channels & Groups]
```

**Bot Response (If Error):**

```
❌ Unable to Add Channel

**Error:** Bot is not an administrator

Please:
1. Add the bot to the channel/group
2. Grant administrator permissions
3. Try again

⬅️ [Back] [Retry]
```

---

#### 6.4.6 Broadcast Messaging

**Admin Action:** Clicks "Broadcast Message" or sends `/broadcast`

**Bot Response:**

```
📢 Broadcast Message

Send a message to all active subscribers (127 users).

**Compose Message:**
Type your message below. You can include:
• Text formatting (bold, italic)
• Links
• Emojis

⚠️ Use responsibly. Spam may cause blocks.

[Cancel]
```

**Admin Action:** Types message

**Bot Response:**

```
📢 Broadcast Preview

**Your Message:**
[Shows formatted preview of message]

**Target Audience:**
👥 Active Subscribers: 127 users

**Estimated Delivery:**
⏰ ~2-3 minutes

Proceed with broadcast?

[✅ Send Now] [📝 Edit] [❌ Cancel]
```

**Admin Action:** Clicks "Send Now"

**Bot Response:**

```
📢 Broadcast in Progress...

Sending to 127 subscribers...

Progress: ████████░░ 85% (108/127)

[View Real-time Stats]
```

**Bot Response (Completion):**

```
✅ Broadcast Complete!

**Results:**
✅ Delivered: 119 (93.7%)
❌ Failed: 6 (4.7%)
🚫 Blocked Bot: 2 (1.6%)

Total Time: 2 min 14 sec

[View Detailed Report]

⬅️ [Back to Admin Panel]
```

---

### 6.5 Error Messages & Edge Case Responses

#### Rate Limiting

```
⏸️ Too Many Requests

Please wait a moment before trying again.

Available in: 30 seconds
```

#### Bot Maintenance

```
🔧 Maintenance Mode

The bot is currently undergoing maintenance.

Expected back online: [TIME]

Sorry for the inconvenience!
Status: [status.example.com]
```

#### Invalid Command

```
❓ Command Not Recognized

I didn't understand "/xyz".

Available commands: /help

Need assistance? /support
```

#### Permission Error (Admin)

```
🔒 Admin Access Required

This command is only available to administrators.

Are you an admin? Contact the bot owner.
```

#### Database Error

```
⚠️ Temporary Issue

We're experiencing technical difficulties.

Please try again in a few moments.

If this persists, use /support
```

---

## 7. Trust & Reliability Framework

### 7.1 Building User Trust

#### 7.1.1 Transparency Principles

**Clear Status Communication:**

- Every subscriber action receives immediate acknowledgment
- Status changes communicated proactively (pending → approved → active → expiring → expired)
- No ambiguity about subscription state or access rights

**Payment Verification Timeline:**

- Set clear expectations: "Verified within 24 hours"
- Send updates if review takes longer than expected
- Provide payment ID for tracking and support inquiries

**Access Control Clarity:**

- Explicitly list which channels/groups are included
- Notify immediately when access is granted or revoked
- Explain why access was revoked (expiry, not payment issues)

---

#### 7.1.2 Human Support Availability

**Support Channels:**

**Tier 1: Bot-Automated**

- `/help` command with FAQ
- `/status` for self-service status checking
- Automated troubleshooting suggestions

**Tier 2: Asynchronous Human Support**

- Email support (24-48 hour response time)
- Support ticket system via `/support`
- Include user context automatically (user ID, subscription status, payment history)

**Tier 3: Direct Communication**

- Telegram direct message to support username
- Available during business hours
- For urgent issues (payment disputes, access problems)

**Escalation Path:**

- Bot identifies keywords indicating frustration or confusion
- Offers immediate human support option
- Flags to admin dashboard for priority handling

---

#### 7.1.3 No Refund Policy (Clear Communication)

**Policy Statement (Displayed at Multiple Touchpoints):**

**During Plan Selection:**

```
⚠️ Please Note:
All sales are final. Refunds are not provided once payment is approved.

Make sure you understand:
• Subscription duration and price
• Access to channels/groups
• Renewal requirements

Questions? Use /support before purchasing.
```

**In Payment Instructions:**

```
💰 Payment Instructions

[Payment details...]

📋 Important:
• Double-check the amount before paying
• All sales are final - no refunds
• Access begins after payment approval

Proceed? [Yes, Continue] [No, Go Back]
```

**In Help/FAQ:**

```
📖 Refund Policy

**Q: Can I get a refund if I change my mind?**
A: No, all sales are final. Please review plan details carefully before purchasing.

**Q: What if I paid the wrong amount?**
A: Contact support immediately via /support. We'll review your case.

**Q: What if I can't access the channels?**
A: Technical access issues are resolved free of charge. Use /support for help.
```

---

### 7.2 Reliability Mechanisms

#### 7.2.1 Status Tracking & Transparency

**Subscriber-Facing Status States:**

|Status|Display|Meaning|User Action Available|
|---|---|---|---|
|`inactive`|🔴 Not Subscribed|Never subscribed or expired long ago|Subscribe, View Plans|
|`pending`|🟡 Pending Verification|Payment submitted, awaiting admin review|Check Status, Contact Support|
|`active`|🟢 Active|Subscription active, access granted|View Access Links, Check Expiry|
|`expiring_soon`|🟠 Expiring Soon|<3 days until expiry|Renew Now|
|`expired`|🔴 Expired|Subscription ended, access revoked|Renew, View Plans|
|`rejected`|❌ Payment Rejected|Payment verification failed|Resubmit Proof, Contact Support|

**Status Transition Notifications:**

- Every status change triggers automatic notification
- Notifications include next steps and available actions
- Timestamps logged for audit trail

---

#### 7.2.2 Automated Reminders & Proactive Communication

**Renewal Reminders:**

- **7 days before expiry:** First reminder with renewal instructions
- **3 days before expiry:** Second reminder with urgency indicator
- **1 day before expiry:** Final reminder with countdown
- **On expiry day:** Access revocation notification

**Payment Follow-ups:**

- **24 hours after submission:** Status check reminder if still pending
- **48 hours after submission:** Escalation alert suggesting support contact

**Welcome Series (Post-Approval):**

- **Immediate:** Access links and welcome message
- **Day 1:** Community guidelines and getting started tips
- **Day 7:** Check-in message: "How's your experience?"

---

#### 7.2.3 Error Recovery & Fault Tolerance

**Graceful Degradation:**

- If database temporarily unavailable: Queue operations, retry automatically
- If file storage fails: Accept payment proof, store temporarily in bot memory, persist when available
- If Telegram API rate-limited: Queue messages, send when rate limit resets

**Idempotency:**

- Payment approval operations are idempotent (can be retried safely)
- Access grant operations check current state before executing
- Prevent double-provisioning through database locks

**User-Friendly Error Handling:**

- Never show technical error messages to users
- Translate errors into actionable guidance
- Examples:
    - Database error → "Please try again in a moment"
    - File upload failed → "Upload didn't complete. Please retry"
    - API timeout → "Taking longer than usual. Check back in a few minutes"

---

#### 7.2.4 Admin Confidence & Control

**Audit Trail:**

- Every admin action logged with timestamp and admin ID
- Payment approvals/rejections include admin notes field
- Access grant/revoke operations fully traceable

**Undo/Rollback Capabilities (Future Enhancement):**

- 5-minute window to undo payment rejection
- Ability to retroactively extend subscription if mistake made

**Admin Alerts:**

- Bot permission errors (removed from channel/group)
- Unusual activity (multiple payment rejections from same user)
- System health issues (database errors, API failures)

**Decision Support:**

- Payment verification panel shows expected vs. submitted amount
- Highlight discrepancies automatically
- Payment history visible during review

---

### 7.3 Data Security & Privacy

#### 7.3.1 Personal Data Protection

**Data Collected:**

- Telegram user ID (required for functionality)
- Username (if public)
- First/last name (from Telegram profile)
- Payment proof images (temporarily stored)
- Subscription history

**Data Usage:**

- Subscription management only
- No third-party sharing
- No marketing without consent

**User Rights:**

- Data export on request
- Account deletion on request
- Anonymized data retention for analytics

---

#### 7.3.2 Payment Data Security

**Storage:**

- Payment proofs encrypted at rest
- Database credentials stored in secure vault
- No credit card or banking credentials stored by bot

**Access Control:**

- Only authorized admins can view payment proofs
- Admin actions logged for accountability
- Regular security audits

**Retention:**

- Payment proofs deleted 90 days after verification
- Transaction records retained 1 year for dispute resolution
- Anonymized analytics retained indefinitely

---

## 8. Technical Requirements

### 8.1 Technology Stack

**Backend:**

- Language: Python 3.10+
- Framework: python-telegram-bot library (v20+)
- Async support: asyncio for concurrent operations

**Database:**

- Primary: PostgreSQL 14+ (production)
- Alternative: SQLite (development/testing)
- ORM: SQLAlchemy 2.0

**File Storage:**

- Local filesystem (MVP)
- Future: AWS S3 or cloud storage

**Infrastructure:**

- Hosting: VPS (minimum 2GB RAM, 2 vCPU)
- Operating System: Ubuntu 22.04 LTS
- Process Management: systemd or supervisor
- Reverse Proxy: Nginx (if webhook mode)

---

### 8.2 Telegram Bot API Requirements

**Bot Configuration:**

- BotFather setup with all commands configured
- Bot token secured inenvironment variables

- Privacy mode: Disabled (to receive all group messages for moderation)

**Required Permissions:**

- Send messages
- Send photos/documents
- Delete messages (for moderation)
- Manage chat (invite/remove members)
- Pin messages (optional, for announcements)

**API Features Used:**

- Inline keyboards for interactive menus
- File uploads (payment proofs)
- Chat member management (invite links, kick)
- Webhook or long polling (webhook preferred for production)

**Rate Limits:**

- Message sending: 30 messages/second globally
- Group admin actions: 20/minute per group
- File uploads: 50 MB max per file (bot enforces 10 MB)

---

### 8.3 Deployment Architecture

**Development Environment:**

```
Local Machine
├── Bot Application (Python)
├── PostgreSQL Database (Docker)
├── ngrok (for webhook testing)
└── Git version control
```

**Production Environment:**

```
VPS/Cloud Server
├── Bot Application (systemd service)
├── PostgreSQL Database
├── Nginx (SSL termination, webhook endpoint)
├── File Storage (/var/bot_data/payment_proofs)
├── Monitoring (Prometheus/Grafana)
└── Backup System (automated daily backups)
```

**Deployment Process:**

1. Git push to main branch
2. SSH to production server
3. Pull latest code
4. Run database migrations
5. Restart bot service
6. Verify health check endpoint

---

### 8.4 Environment Configuration

**Required Environment Variables:**

```bash
# Telegram Bot
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
TELEGRAM_WEBHOOK_URL=https://bot.example.com/webhook  # For webhook mode

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/vip_bot_db

# Admin Configuration
AUTHORIZED_ADMIN_IDS=123456789,987654321  # Comma-separated Telegram user IDs

# File Storage
PAYMENT_PROOF_STORAGE_PATH=/var/bot_data/payment_proofs

# Application Settings
ENVIRONMENT=production  # development, staging, production
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
PAYMENT_VERIFICATION_TIMEOUT_HOURS=24

# External Services (Optional)
SENTRY_DSN=https://...  # Error tracking
ANALYTICS_API_KEY=...  # Analytics service
```

---

### 8.5 Security Requirements

**Authentication:**

- Admin verification via Telegram user ID whitelist
- No password-based authentication (Telegram handles identity)
- Session management not required (stateless per request)

**Authorization:**

- Role-based access: Subscriber vs. Admin
- Command-level permissions enforcement
- Database-level access control

**Data Protection:**

- Environment variables for secrets (never hardcoded)
- Database connection over SSL in production
- HTTPS for webhook endpoint
- File permissions: 600 for sensitive files

**Input Validation:**

- Sanitize all user inputs before database queries
- File type and size validation on uploads
- SQL injection prevention via parameterized queries
- Command injection prevention (no shell execution of user input)

---

### 8.6 Monitoring & Logging

**Application Logging:**

- Structured logging (JSON format)
- Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
- Logged events:
    - User commands
    - Payment submissions
    - Admin actions
    - Access grants/revocations
    - Errors and exceptions

**Log Storage:**

- Rotate logs daily
- Retain 30 days locally
- Archive to external storage (optional)
- Separate log files: app.log, error.log, admin_audit.log

**Health Monitoring:**

- Health check endpoint: `/health` (returns bot status)
- Metrics to track:
    - Uptime
    - Message processing latency
    - Database query performance
    - Failed operations count
    - Active subscribers count

**Alerting:**

- Email/Telegram alerts for critical errors
- Alert conditions:
    - Bot offline >5 minutes
    - Database connection failure
    - File storage full
    - API rate limit exceeded
    - High error rate (>10 errors/minute)

---

### 8.7 Performance Requirements

**Response Time Targets:**

- Command responses: <2 seconds (95th percentile)
- Payment proof upload: <5 seconds
- Admin panel loads: <3 seconds
- Database queries: <500ms average

**Scalability Targets (MVP):**

- Concurrent users: 500
- Messages per second: 50
- Database transactions per second: 100
- Storage capacity: 100 GB

**Optimization Strategies:**

- Database indexing on frequently queried columns
- Connection pooling (max 20 connections)
- Caching static data (plans, settings) in memory
- Async I/O for Telegram API calls
- Batch operations for bulk updates (e.g., expiry checks)

---

### 8.8 Backup & Disaster Recovery

**Backup Strategy:**

- **Database:**
    - Full backup: Daily at 2 AM UTC
    - Incremental backup: Every 6 hours
    - Retention: 30 days full, 7 days incremental
- **Payment Proofs:**
    - Daily sync to external storage
    - Retention: 90 days
- **Configuration:**
    - Version controlled in Git
    - Encrypted backup of environment variables

**Disaster Recovery Plan:**

- RTO (Recovery Time Objective): 2 hours
- RPO (Recovery Point Objective): 6 hours
- Backup restoration procedure documented
- Regular backup restoration tests (monthly)

**Failover:**

- Database replica (optional for MVP, recommended for scale)
- Bot can restart automatically on crash
- Message queue to prevent data loss during downtime

---

## 9. Success Metrics

### 9.1 Business Metrics

**Revenue Metrics:**

- Monthly Recurring Revenue (MRR)
- Average Revenue Per User (ARPU)
- Lifetime Value (LTV)
- Churn rate
- Revenue by plan tier

**Growth Metrics:**

- New subscribers per day/week/month
- Conversion rate (visitors → subscribers)
- Renewal rate
- Plan upgrade rate

**Operational Metrics:**

- Payment verification time (average, median)
- Admin approval rate (accepted vs. rejected)
- Support ticket volume
- Response time to support requests

---

### 9.2 Technical Metrics

**Reliability:**

- Bot uptime (target: 99.5%)
- Message delivery success rate
- Database query success rate
- File upload success rate

**Performance:**

- Average response time per command
- 95th percentile response time
- Database query latency
- API call latency

**User Experience:**

- Command usage frequency
- Error rate per user session
- Bounce rate (users who start but don't complete subscription)
- Time to first payment submission

---

### 9.3 MVP Success Criteria (First 30 Days)

**Quantitative Goals:**

- 50+ active paying subscribers
- 3+ creator communities using the bot
- 95%+ payment verification accuracy
- <5% churn rate
- 90%+ subscriber satisfaction (survey)

**Qualitative Goals:**

- Zero security incidents
- Positive admin feedback on ease of use
- Successful automated access provisioning
- Minimal manual intervention required

**Technical Goals:**

- 99%+ uptime
- <3 second average response time
- Zero data loss incidents
- All critical bugs resolved within 24 hours

---

## 10. Future Considerations

### 10.1 Post-MVP Features (Phase 2)

**Payment Automation:**

- Stripe/PayPal integration
- Cryptocurrency payment support
- Automatic payment verification via webhooks

**Enhanced Admin Tools:**

- Web-based admin dashboard
- Advanced analytics and reporting
- Revenue forecasting
- Subscriber segmentation

**Subscriber Features:**

- Referral program with rewards
- Gift subscriptions
- Multi-tier access (different channel combinations)
- Trial periods (7-day free trial)

**Communication:**

- Multi-language support
- Custom branding per creator
- Automated onboarding sequence
- In-bot content delivery (not just access links)

---

### 10.2 Scalability Considerations

**Technical Scaling:**

- Microservices architecture (separate payment, access, notification services)
- Load balancer for multiple bot instances
- Database sharding for large user bases
- CDN for static content and payment proofs

**Business Scaling:**

- Multi-tenant architecture (multiple creators per instance)
- White-label solution for enterprise clients
- API for third-party integrations
- Marketplace for subscription plans

---

### 10.3 Compliance & Legal

**Data Privacy:**

- GDPR compliance (EU users)
- CCPA compliance (California users)
- Data processing agreements for enterprise clients
- Privacy policy and terms of service

**Financial Compliance:**

- Sales tax collection (jurisdiction-dependent)
- Financial reporting for creators
- Anti-money laundering checks for high-value transactions
- Payment processor compliance (PCI DSS if handling cards)

---

### 10.4 Known Limitations (MVP)

**Technical Limitations:**

- Manual payment verification (not automated)
- Single currency support initially
- Local file storage (not cloud-based)
- No mobile app (Telegram-only interface)
- Limited analytics (basic stats only)

**Feature Limitations:**

- No partial refunds or credits
- No subscription pause/freeze
- No family or group subscriptions
- No content delivery within bot (access only)
- No advanced access control (e.g., time-based channel access)

**Operational Limitations:**

- Single admin timezone for support
- Manual broadcast only (no scheduled messages)
- No A/B testing capabilities
- No customer relationship management (CRM) integration

---

## Appendices

### Appendix A: Database Schema Diagram

```
┌─────────────────┐         ┌──────────────────┐
│   subscribers   │         │      plans       │
├─────────────────┤         ├──────────────────┤
│ id (PK)         │         │ id (PK)          │
│ user_id         │         │ name             │
│ username        │         │ duration_days    │
│ first_name      │         │ price            │
│ last_name       │         │ currency         │
│ status          │         │ description      │
│ current_plan_id │──FK────→│ status           │
│ subscription_   │         │ created_at       │
│   start         │         │ updated_at       │
│ subscription_   │         └──────────────────┘
│   expiry        │
│ last_payment_id │──FK──┐
│ created_at      │      │
│ updated_at      │      │  ┌──────────────────┐
└─────────────────┘      │  │     payments     │
                          │  ├──────────────────┤
                          └→│ id (PK)          │
                             │ subscriber_id ───│──FK─→ subscribers
                             │ plan_id ─────────│──FK─→ plans
                             │ plan_snapshot    │
                             │ amount_expected  │
                             │ currency         │
                             │ proof_file_path  │
                             │ proof_file_hash  │
                             │ status           │
                             │ reviewed_by      │
                             │ review_timestamp │
                             │ rejection_reason │
                             │ submitted_at     │
                             │ notes            │
                             └──────────────────┘

┌──────────────────┐         ┌──────────────────┐
│ admin_settings   │         │  access_grants   │
├──────────────────┤         ├──────────────────┤
│ id (PK)          │         │ id (PK)          │
│ setting_key      │         │ subscriber_id ───│──FK─→ subscribers
│ setting_value    │         │ resource_type    │
│ updated_at       │         │ resource_id      │
└──────────────────┘         │ resource_name    │
                              │ action           │
                              │ granted_at       │
                              │ revoked_at       │
                              │ invite_link      │
                              │ joined           │
                              └──────────────────┘

┌──────────────────┐
│    audit_log     │
├──────────────────┤
│ id (PK)          │
│ admin_user_id    │
│ action_type      │
│ action_details   │
│ target_user_id   │
│ timestamp        │
└──────────────────┘
```

---

### Appendix B: User Flow Diagrams

**Subscriber Onboarding Flow:**

```
START
  ↓
/start command
  ↓
View welcome message
  ↓
Browse plans (/plans)
  ↓
Select plan
  ↓
View payment instructions
  ↓
Upload payment proof
  ↓
Receive confirmation (status: pending)
  ↓
[WAIT for admin approval]
  ↓
Admin approves → Receive access links
  ↓
Join channels/groups
  ↓
Access premium content
  ↓
END (Active subscription)
```

**Admin Verification Flow:**

```
START
  ↓
/admin command
  ↓
View pending payments queue
  ↓
Select payment to review
  ↓
View payment proof
  ↓
Decision point:
  ├─→ Approve
  │     ↓
  │   Grant access to subscriber
  │     ↓
  │   Send invite links
  │     ↓
  │   Update database (status: active)
  │     ↓
  │   END (Approved)
  │
  └─→ Reject
        ↓
      Enter rejection reason
        ↓
      Notify subscriber with reason
        ↓
      Update database (status: rejected)
        ↓
      END (Rejected)
```

---

### Appendix C: API Endpoint Reference (If Webhook Mode)

**Webhook Endpoint:**

```
POST /webhook
Content-Type: application/json

Receives Telegram updates (messages, callbacks, etc.)
```

**Health Check Endpoint:**

```
GET /health

Response:
{
  "status": "healthy",
  "uptime": 86400,
  "database": "connected",
  "last_update": "2026-01-05T14:30:00Z"
}
```

**Admin API (Future):**

```
GET /api/v1/stats
Authorization: Bearer <token>

Response:
{
  "active_subscribers": 127,
  "pending_payments": 8,
  "monthly_revenue": 2479.71,
  "churn_rate": 0.05
}
```

---

### Appendix D: Command Reference Quick Sheet

**Subscriber Commands:**

|Command|Description|
|---|---|
|`/start`|Start bot, view welcome|
|`/plans`|Browse subscription plans|
|`/subscribe`|Begin subscription|
|`/pay`|Upload payment proof|
|`/status`|Check subscription status|
|`/join`|Get access links|
|`/renew`|Renew subscription|
|`/help`|View help menu|
|`/support`|Contact support|

**Admin Commands:**

|Command|Description|
|---|---|
|`/admin`|Open admin panel|
|`/pending`|View pending payments|
|`/subscribers`|List active subscribers|
|`/plans`|Manage plans|
|`/settings`|Configure bot|
|`/broadcast`|Send message to all|
|`/stats`|View analytics|

---

### Appendix E: Testing Checklist

**Functional Testing:**

- [ ] New user can complete full subscription flow
- [ ] Payment proof uploads successfully
- [ ] Admin can approve/reject payments
- [ ] Access links generated correctly
- [ ] Subscriber automatically joins channels/groups
- [ ] Subscription expires on correct date
- [ ] Access revoked upon expiry
- [ ] Renewal flow works correctly
- [ ] All commands respond within time limits
- [ ] Error messages display correctly

**Security Testing:**

- [ ] Unauthorized users cannot access admin commands
- [ ] SQL injection attempts blocked
- [ ] File upload validation prevents malicious files
- [ ] Payment proofs only accessible by admins
- [ ] Database credentials not exposed
- [ ] Environment variables properly secured

**Performance Testing:**

- [ ] Bot handles 100 concurrent users
- [ ] Response time <2 seconds under load
- [ ] Database queries optimized
- [ ] File uploads complete within timeout
- [ ] No memory leaks over 24-hour period

**Integration Testing:**

- [ ] Telegram API integration works correctly
- [ ] Database operations succeed
- [ ] File storage operations succeed
- [ ] Webhook/polling receives updates
- [ ] Notifications sent successfully

**User Acceptance Testing:**

- [ ] Onboarding flow is intuitive
- [ ] Payment instructions are clear
- [ ] Status messages are understandable
- [ ] Admin panel is easy to navigate
- [ ] Support options are accessible

---

## Document Revision History

|Version|Date|Author|Changes|
|---|---|---|---|
|1.0|Jan 5, 2026|AI Product Manager|Initial PRD creation|

---

## Sign-off

**Product Owner:** _____________________ Date: _____

**Technical Lead:** _____________________ Date: _____

**Stakeholders:** _____________________ Date: _____

---

**END OF DOCUMENT**

---

## Summary

This PRD provides a comprehensive blueprint for building a VIP Telegram Subscription Bot MVP. It covers all aspects from product vision through technical implementation, including:

- **Detailed feature specifications** with user stories and acceptance criteria
- **Complete database schema** with relationships and indexes
- **User experience flows** with exact message templates
- **Admin workflows** with panel mockups
- **Edge case handling** for robust operation
- **Trust and reliability frameworks** to build user confidence
- **Technical requirements** for implementation
- **Success metrics** for measuring outcomes

The document is structured to be immediately actionable by developers while providing business stakeholders with clear visibility into product scope, user experience, and expected outcomes.

**Key Highlights:**

- Automated access provisioning with unified access control
- Human-verified payment system (no gateway integration for MVP)
- Comprehensive admin tools for subscription management
- Clear communication and status tracking for subscribers
- Scalable architecture ready for future enhancements

This PRD is ready for development team handoff and can serve as the single source of truth for the MVP build.