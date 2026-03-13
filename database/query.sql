-- Active: 1770655912994@@72.60.220.164@6001@prompt-generation
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ==================== USERS TABLE ====================
CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone_number VARCHAR(20),
    avatar_url TEXT,
    password_hash TEXT NOT NULL DEFAULT '',
    otp VARCHAR(6),
    otp_created_at TIMESTAMP,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login_at TIMESTAMP
);

-- Index for email lookups (used by find_by_email)
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- ==================== PROMPT HISTORY TABLE ====================
CREATE TABLE IF NOT EXISTS prompt_history (
    prompt_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    query TEXT NOT NULL,
    prompt_type VARCHAR(10) NOT NULL DEFAULT 'video',
    video_duration INT DEFAULT NULL,
    attachments JSONB DEFAULT '[]',
    response JSONB NOT NULL DEFAULT '{}',
    input_tokens INT DEFAULT 0,
    output_tokens INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Index for prompt history lookups
CREATE INDEX IF NOT EXISTS idx_prompt_history_user_id ON prompt_history(user_id);
CREATE INDEX IF NOT EXISTS idx_prompt_history_created_at ON prompt_history(created_at DESC);
