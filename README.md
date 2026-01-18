# VIP Telegram Subscription Bot

A robust, production-ready Telegram bot designed for **community monetization**
and **access control**. This system is specifically tailored for Forex/Trading
groups (with **Broker ID Verification**) but works perfectly for any premium
community requiring subscription management.

## 🚀 Key Features

### 💎 For Subscribers

- **Flexible Plans**: Subscribe to Monthly, Yearly, or Lifetime access tiers.
- **Broker ID Verification**: Unique feature allowing users to submit a Trader
  ID for **free 30-day access** (admin verified).
- **Manual Payment**: Upload payment proofs (screenshots/PDFs) for admin review.
- **Instant Access Control**: AUTOMATICALLY receive generic or one-time invite
  links upon approval.
- **Smart Status Dashboard**: Check subscription status, expiry date, and
  renewal options via `/status`.
- **Support System**: Built-in specialized support commands for email or
  Telegram contact.

### 🔐 For Admins

- **Unified Admin Panel**: Manage everything from Telegram.
  - 📊 **Quick Stats**: Revenue, active users, pending verifications.
  - 📝 **Pending Queue**: Approve/Reject standard payments and Broker ID
    requests.
  - 👥 **Subscriber Management**: View details, manually revoke access, or
    extend subscriptions.
  - ⚙️ **Settings**: Toggle channels/groups, manage admin IDs.
- **Security Auditor**:
  - **Auto-Kick**: Automatically removes users who join without an active
    subscription.
  - **Global Audit**: Run `/audit` to sweep and remove all unauthorized members.
- **Smart Gatekeeper**:
  - Handles `ChatJoinRequest` events to auto-approve valid subscribers (no link
    leakage).
- **Broadcasting**: Send announcements to all active subscribers or specific
  groups.

## 🛠️ Tech Stack

- **Core**: Python 3.10+, `python-telegram-bot` v20 (Async)
- **Database**: Supabase (PostgreSQL)
- **Data Model**: Pydantic v2 (Validation & Settings)
- **Scheduling**: APScheduler (Expiry checks & Daily reminders)
- **Storage**: Supabase Storage (for payment proofs)

## 📂 Project Structure

```text
vip-telegram-bot/
├── contracts/          # Smart contract interfaces (if any) or text templates
├── database/           # DB connection & repository logic
├── handlers/           # Telegram command/callback handlers
│   ├── admin/          # Admin-side logic (panel, audit, payments)
│   └── subscriber/     # User-side logic (join, pay, broker)
├── services/           # Core business logic
│   ├── access_control.py  # Link generation & kicking logic
│   ├── scheduler.py       # Cron jobs
│   └── notification.py    # Alerting system
├── utils/              # Helpers (keyboards, messages, decorators)
├── .env.example        # Environment variable template
├── config.py           # Pydantic settings loading
├── main.py             # Entry point
└── schema.sql          # Database schema
```

## 📦 Setup & Installation

### Prerequisites

- Python 3.10 or higher
- A Supabase account (Free tier works great)
- A Telegram Bot Token (from @BotFather)

### 1. proper clone and setup

```bash
git clone <repository_url>
cd vip-telegram-bot
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment Configuration

Copy `.env.example` to `.env` and fill in your credentials:

```ini
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Supabase (Database & Storage)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_anon_key
SUPABASE_SERVICE_KEY=your_service_role_key

# Admin Access (Comma-separated Telegram IDs)
AUTHORIZED_ADMIN_IDS=123456789,987654321

# App Settings
ENVIRONMENT=development
LOG_LEVEL=INFO
PAYMENT_VERIFICATION_TIMEOUT_HOURS=24
COMMUNITY_NAME="VIP Trading Signals"
SUPPORT_EMAIL=support@example.com
SUPPORT_TELEGRAM=@AdminUser
```

### 3. Database Setup (Supabase)

1. Go to your Supabase Project -> **SQL Editor**.
2. Copy the contents of `schema.sql` and run it.
3. Go to **Storage** -> Create a new bucket named `payment-proofs`.
   - Toggle **"Public bucket"** to OFF (Private).
   - Add a Policy to allow AUTHENTICATED/ANON uploads (or configure via Service
     Key).

## 🚀 Running the Bot

```bash
python main.py
```

## 📜 Command Reference

### Subscriber Commands

| Command    | Description                         |
| :--------- | :---------------------------------- |
| `/start`   | Welcome menu & identification       |
| `/plans`   | View pricing & subscribe (Standard) |
| `/pay`     | shortcut to upload payment proof    |
| `/join`    | Get invite links (if active)        |
| `/status`  | Check subscription expiry & plan    |
| `/renew`   | Extend current subscription         |
| `/support` | Contact support info                |

> **Note**: Users can also click "Broker ID Verification" in the menu to join
> for free if they have a Trader ID.

### Admin Commands

| Command                | Description                                  |
| :--------------------- | :------------------------------------------- |
| `/admin`               | Open the Main Admin Panel                    |
| `/audit`               | Force run security sweep (check all members) |
| `/announce <id> <msg>` | Send direct message to a specific user       |

## 🛡️ Access Control & Security

- **Strict Mode**: The bot monitors `ChatMember` updates. If a user joins who is
  NOT in the `active_subscribers` table, they are **instantly banned and
  unbanned** (kicked).
- **Gatekeeper**: Recommended to set your Private Channel/Group to "Approve Join
  Requests". The bot will auto-approve requests from valid subscribers.

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to
discuss what you would like to change.

## ⚖️ License

[MIT](https://choosealicense.com/licenses/mit/)
