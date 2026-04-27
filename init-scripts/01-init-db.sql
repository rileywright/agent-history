-- Initialize database for Agentic AI Context History
-- This script runs when the PostgreSQL container starts

-- Create database if it doesn't exist
CREATE DATABASE ai_memory;

-- Connect to the database
\c ai_memory;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create user for the application (optional, for better security)
-- Uncomment if you want to use a dedicated user
-- CREATE USER ai_memory_user WITH PASSWORD 'secure_password';
-- GRANT ALL PRIVILEGES ON DATABASE ai_memory TO ai_memory_user;
-- GRANT ALL ON SCHEMA public TO ai_memory_user;

-- Set default permissions
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO postgres;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Agentic AI History database initialized successfully';
END $$;
