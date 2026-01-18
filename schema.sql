-- VIP Telegram Subscription Bot - Supabase Schema
-- Run this in your Supabase SQL Editor

-- ============================================================================
-- Subscribers table
-- ============================================================================
CREATE TABLE IF NOT EXISTS subscribers (
    id SERIAL PRIMARY KEY,
    user_id BIGINT UNIQUE NOT NULL,
    username VARCHAR(255),
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    status VARCHAR(20) NOT NULL DEFAULT 'inactive',
    current_plan_id INTEGER,
    subscription_start TIMESTAMP,
    subscription_expiry TIMESTAMP,
    last_payment_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_subscribers_user_id ON subscribers(user_id);
CREATE INDEX IF NOT EXISTS idx_subscribers_status ON subscribers(status);
CREATE INDEX IF NOT EXISTS idx_subscribers_expiry ON subscribers(status, subscription_expiry);

-- ============================================================================
-- Plans table
-- ============================================================================
CREATE TABLE IF NOT EXISTS plans (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    duration_days INTEGER NOT NULL CHECK (duration_days > 0),
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    description TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_plans_status ON plans(status);

-- ============================================================================
-- Payments table
-- ============================================================================
CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    subscriber_id INTEGER REFERENCES subscribers(id) ON DELETE CASCADE NOT NULL,
    plan_id INTEGER REFERENCES plans(id) NOT NULL,
    plan_snapshot JSONB NOT NULL,
    amount_expected DECIMAL(10,2) NOT NULL,
    amount_paid DECIMAL(10,2),
    currency VARCHAR(10) NOT NULL DEFAULT 'USD',
    payment_method VARCHAR(50),
    transaction_id VARCHAR(255),
    proof_file_path VARCHAR(500),
    proof_file_hash VARCHAR(64),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    reviewed_by BIGINT,
    review_timestamp TIMESTAMP,
    rejection_reason TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_payments_subscriber ON payments(subscriber_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
CREATE INDEX IF NOT EXISTS idx_payments_status_submitted ON payments(status, submitted_at);
CREATE INDEX IF NOT EXISTS idx_payments_hash ON payments(proof_file_hash);

-- ============================================================================
-- Admin settings table
-- ============================================================================
CREATE TABLE IF NOT EXISTS admin_settings (
    id SERIAL PRIMARY KEY,
    setting_key VARCHAR(100) UNIQUE NOT NULL,
    setting_value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- Access grants table
-- ============================================================================
CREATE TABLE IF NOT EXISTS access_grants (
    id SERIAL PRIMARY KEY,
    subscriber_id INTEGER REFERENCES subscribers(id) ON DELETE CASCADE NOT NULL,
    resource_type VARCHAR(20) NOT NULL,
    resource_id VARCHAR(255) NOT NULL,
    resource_name VARCHAR(255) NOT NULL,
    action VARCHAR(20) NOT NULL,
    granted_at TIMESTAMP,
    revoked_at TIMESTAMP,
    invite_link TEXT,
    joined BOOLEAN DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_access_grants_subscriber ON access_grants(subscriber_id);
CREATE INDEX IF NOT EXISTS idx_access_grants_subscriber_resource ON access_grants(subscriber_id, resource_id);
CREATE INDEX IF NOT EXISTS idx_access_grants_action ON access_grants(action);

-- ============================================================================
-- Audit log table
-- ============================================================================
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    admin_user_id BIGINT NOT NULL,
    action_type VARCHAR(50) NOT NULL,
    action_details JSONB,
    target_user_id BIGINT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_log_admin ON audit_log(admin_user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON audit_log(action_type);

-- ============================================================================
-- Broker Requests table
-- ============================================================================
CREATE TABLE IF NOT EXISTS broker_requests (
    id SERIAL PRIMARY KEY,
    subscriber_id INTEGER REFERENCES subscribers(id) ON DELETE CASCADE NOT NULL,
    broker_trader_id VARCHAR(100) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    reviewed_by BIGINT,
    review_timestamp TIMESTAMP,
    rejection_reason TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_broker_requests_subscriber ON broker_requests(subscriber_id);
CREATE INDEX IF NOT EXISTS idx_broker_requests_status ON broker_requests(status);

-- ============================================================================
-- Sample Data (Optional)
-- ============================================================================

-- Insert sample plans
INSERT INTO plans (name, duration_days, price, currency, description)
VALUES 
    ('1 Month VIP Access', 30, 29.99, 'USD', 'Perfect for testing the community'),
    ('3 Month VIP Access', 90, 79.99, 'USD', 'Most popular choice - save 11%'),
    ('1 Year VIP Access', 365, 249.99, 'USD', 'Best value - save 31%')
ON CONFLICT DO NOTHING;

-- Insert default settings (customize these)
INSERT INTO admin_settings (setting_key, setting_value)
VALUES 
    ('channels_groups', '[]'),
    ('payment_methods', '{"Mobile Money": "+1-555-123-4567", "Bank Transfer": "Account: 1234567890, Bank: Example Bank"}'),
    ('welcome_message', 'Welcome to our VIP community!')
ON CONFLICT (setting_key) DO NOTHING;
