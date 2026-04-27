-- Agentic AI Context History Database Schema
-- Migration 001: Initial Schema Setup
-- PostgreSQL + pgvector + Caching

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create custom types
CREATE TYPE memory_role AS ENUM ('user', 'assistant', 'system');
CREATE TYPE cache_type AS ENUM ('context', 'similarity', 'embedding');
CREATE TYPE query_type AS ENUM ('semantic', 'keyword', 'hybrid');
CREATE TYPE cache_operation AS ENUM ('hit', 'miss', 'set', 'invalidate');

-- ========================================
-- CORE MEMORY TABLES
-- ========================================

-- Sessions (Conversations)
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(500),
    user_identifier VARCHAR(255),  -- Optional user identification
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}',
    
    -- Indexes for performance
    INDEX idx_sessions_created_at (created_at),
    INDEX idx_sessions_updated_at (updated_at),
    INDEX idx_sessions_user_identifier (user_identifier)
);

-- Memories (Messages)
CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role memory_role NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}',
    
    -- Indexes for fast lookups
    INDEX idx_memories_session_id (session_id),
    INDEX idx_memories_created_at (created_at),
    INDEX idx_memories_role (role),
    INDEX idx_memories_session_created (session_id, created_at DESC),
    
    -- Full-text search index
    INDEX idx_memories_content_gin (to_tsvector('english', content))
);

-- Embeddings (Vector Storage)
CREATE TABLE embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    embedding VECTOR(1536) NOT NULL,  -- OpenAI ada-002 dimension
    model_name VARCHAR(100) NOT NULL DEFAULT 'text-embedding-ada-002',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Vector similarity index (HNSW for fast approximate search)
    INDEX idx_embeddings_vector (embedding vector_hnsw_ops),
    INDEX idx_embeddings_memory_id (memory_id),
    UNIQUE (memory_id, model_name)
);

-- ========================================
-- POSTGRESQL-NATIVE CACHING TABLES
-- ========================================

-- Context Cache (Pre-computed context windows)
CREATE TABLE context_cache (
    cache_key VARCHAR(255) PRIMARY KEY,
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    query_hash VARCHAR(64) NOT NULL,  -- Hash of the query for cache invalidation
    context_window JSONB NOT NULL,     -- Pre-computed context data
    memory_ids UUID[] NOT NULL,        -- Array of memory IDs in this context
    token_count INTEGER NOT NULL,
    similarity_threshold FLOAT DEFAULT 0.7,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT (NOW() + INTERVAL '1 hour'),
    hit_count INTEGER DEFAULT 0,
    last_accessed TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Indexes for cache lookups
    INDEX idx_context_cache_session_id (session_id),
    INDEX idx_context_cache_query_hash (query_hash),
    INDEX idx_context_cache_expires_at (expires_at),
    INDEX idx_context_cache_last_accessed (last_accessed)
);

-- Similarity Cache (Cached similarity search results)
CREATE TABLE similarity_cache (
    cache_key VARCHAR(255) PRIMARY KEY,
    query_vector VECTOR(1536) NOT NULL,
    similarity_threshold FLOAT NOT NULL,
    result_memory_ids UUID[] NOT NULL,
    similarity_scores FLOAT[] NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT (NOW() + INTERVAL '30 minutes'),
    hit_count INTEGER DEFAULT 0,
    
    -- Indexes for cache lookups
    INDEX idx_similarity_cache_threshold (similarity_threshold),
    INDEX idx_similarity_cache_expires_at (expires_at)
);

-- Session Aggregates (Pre-computed session-level data)
CREATE TABLE session_aggregates (
    session_id UUID PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
    total_memories INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    last_memory_id UUID REFERENCES memories(id),
    aggregated_embedding VECTOR(1536),  -- Average embedding for the session
    embedding_model VARCHAR(100) DEFAULT 'text-embedding-ada-002',
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Index for fast session lookups
    INDEX idx_session_aggregates_last_updated (last_updated)
);

-- Embedding Cache (Frequently accessed embeddings)
CREATE TABLE embedding_cache (
    content_hash VARCHAR(64) PRIMARY KEY,  -- Hash of content for deduplication
    embedding VECTOR(1536) NOT NULL,
    model_name VARCHAR(100) NOT NULL DEFAULT 'text-embedding-ada-002',
    token_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Index for content-based lookups
    INDEX idx_embedding_cache_model_name (model_name),
    INDEX idx_embedding_cache_last_used (last_used)
);

-- ========================================
-- PERFORMANCE OPTIMIZATION TABLES
-- ========================================

-- Search Stats (Search performance tracking)
CREATE TABLE search_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id),
    query_type query_type NOT NULL,
    query_hash VARCHAR(64) NOT NULL,
    result_count INTEGER NOT NULL,
    execution_time_ms INTEGER NOT NULL,
    cache_hit BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Indexes for analytics
    INDEX idx_search_stats_session_id (session_id),
    INDEX idx_search_stats_query_type (query_type),
    INDEX idx_search_stats_created_at (created_at)
);

-- Cache Stats (Cache performance tracking)
CREATE TABLE cache_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_type cache_type NOT NULL,
    operation cache_operation NOT NULL,
    cache_key VARCHAR(255),
    session_id UUID REFERENCES sessions(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Indexes for analytics
    INDEX idx_cache_stats_cache_type (cache_type),
    INDEX idx_cache_stats_operation (operation),
    INDEX idx_cache_stats_created_at (created_at)
);

-- ========================================
-- MATERIALIZED VIEWS FOR FAST ACCESS
-- ========================================

-- Recent Sessions View (Frequently accessed sessions)
CREATE MATERIALIZED VIEW recent_sessions_view AS
SELECT 
    s.id,
    s.title,
    s.user_identifier,
    s.created_at,
    s.updated_at,
    sa.total_memories,
    sa.total_tokens,
    sa.last_memory_id
FROM sessions s
LEFT JOIN session_aggregates sa ON s.id = sa.session_id
WHERE s.updated_at > NOW() - INTERVAL '7 days'
ORDER BY s.updated_at DESC;

-- Index for materialized view
CREATE UNIQUE INDEX idx_recent_sessions_view_id ON recent_sessions_view(id);
CREATE INDEX idx_recent_sessions_view_updated ON recent_sessions_view(updated_at DESC);

-- ========================================
-- DATABASE FUNCTIONS FOR CACHE MANAGEMENT
-- ========================================

-- Cache Cleanup Function
CREATE OR REPLACE FUNCTION cleanup_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    context_deleted INTEGER;
    similarity_deleted INTEGER;
    embedding_deleted INTEGER;
BEGIN
    -- Clean expired context cache
    DELETE FROM context_cache WHERE expires_at < NOW();
    GET DIAGNOSTICS context_deleted = ROW_COUNT;
    
    -- Clean expired similarity cache
    DELETE FROM similarity_cache WHERE expires_at < NOW();
    GET DIAGNOSTICS similarity_deleted = ROW_COUNT;
    
    -- Clean old embedding cache (keep for 30 days, but only if rarely used)
    DELETE FROM embedding_cache 
    WHERE last_used < NOW() - INTERVAL '30 days' AND usage_count < 2;
    GET DIAGNOSTICS embedding_deleted = ROW_COUNT;
    
    -- Record cleanup stats
    INSERT INTO cache_stats (cache_type, operation, created_at)
    VALUES ('context', 'invalidate', NOW()),
           ('similarity', 'invalidate', NOW()),
           ('embedding', 'invalidate', NOW());
    
    RETURN context_deleted + similarity_deleted + embedding_deleted;
END;
$$ LANGUAGE plpgsql;

-- Cache Hit Tracking Function
CREATE OR REPLACE FUNCTION record_cache_hit(cache_table TEXT, cache_key TEXT)
RETURNS void AS $$
BEGIN
    IF cache_table = 'context_cache' THEN
        UPDATE context_cache 
        SET hit_count = hit_count + 1, last_accessed = NOW()
        WHERE cache_key = context_cache.cache_key;
    ELSIF cache_table = 'similarity_cache' THEN
        UPDATE similarity_cache 
        SET hit_count = hit_count + 1
        WHERE cache_key = similarity_cache.cache_key;
    ELSIF cache_table = 'embedding_cache' THEN
        UPDATE embedding_cache 
        SET usage_count = usage_count + 1, last_used = NOW()
        WHERE content_hash = embedding_cache.content_hash;
    END IF;
    
    -- Record cache statistics
    INSERT INTO cache_stats (cache_type, operation, cache_key, created_at)
    VALUES (cache_table, 'hit', cache_key, NOW());
END;
$$ LANGUAGE plpgsql;

-- Refresh Recent Sessions Function
CREATE OR REPLACE FUNCTION refresh_recent_sessions()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY recent_sessions_view;
END;
$$ LANGUAGE plpgsql;

-- Update Session Aggregates Function
CREATE OR REPLACE FUNCTION update_session_aggregates(session_uuid UUID)
RETURNS void AS $$
DECLARE
    total_mems INTEGER;
    total_toks INTEGER;
    last_mem_id UUID;
BEGIN
    -- Calculate aggregates
    SELECT COUNT(*), COALESCE(SUM(token_count), 0), MAX(id)
    INTO total_mems, total_toks, last_mem_id
    FROM memories
    WHERE session_id = session_uuid;
    
    -- Update or insert aggregates
    INSERT INTO session_aggregates (session_id, total_memories, total_tokens, last_memory_id, last_updated)
    VALUES (session_uuid, total_mems, total_toks, last_mem_id, NOW())
    ON CONFLICT (session_id) 
    DO UPDATE SET 
        total_memories = EXCLUDED.total_memories,
        total_tokens = EXCLUDED.total_tokens,
        last_memory_id = EXCLUDED.last_memory_id,
        last_updated = NOW();
END;
$$ LANGUAGE plpgsql;

-- ========================================
-- TRIGGERS FOR AUTOMATIC UPDATES
-- ========================================

-- Trigger to update session aggregates when memories change
CREATE OR REPLACE FUNCTION trigger_update_session_aggregates()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' OR TG_OP = 'DELETE' THEN
        PERFORM update_session_aggregates(NEW.session_id);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_session_aggregates
    AFTER INSERT OR UPDATE OR DELETE ON memories
    FOR EACH ROW EXECUTE FUNCTION trigger_update_session_aggregates();

-- Trigger to update session timestamp
CREATE OR REPLACE FUNCTION trigger_update_session_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE sessions 
    SET updated_at = NOW() 
    WHERE id = NEW.session_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_session_timestamp
    AFTER INSERT ON memories
    FOR EACH ROW EXECUTE FUNCTION trigger_update_session_timestamp();

-- ========================================
-- AUTOMATED MAINTENANCE FUNCTIONS
-- ========================================

-- Setup Automated Maintenance (requires pg_cron)
-- Note: This will be set up in the Python initialization code
-- since pg_cron might not be available in all PostgreSQL setups

-- Function to create scheduled jobs if pg_cron is available
CREATE OR REPLACE FUNCTION setup_maintenance_jobs()
RETURNS TEXT AS $$
DECLARE
    cron_available BOOLEAN;
    job_result TEXT;
BEGIN
    -- Check if pg_cron is available
    SELECT EXISTS (
        SELECT 1 FROM pg_extension WHERE extname = 'pg_cron'
    ) INTO cron_available;
    
    IF cron_available THEN
        -- Schedule cache cleanup every hour
        PERFORM cron.schedule(
            'cleanup-expired-cache',
            '0 * * * *',  -- Every hour at minute 0
            'SELECT cleanup_expired_cache();'
        );
        
        -- Schedule materialized view refresh every 5 minutes
        PERFORM cron.schedule(
            'refresh-recent-sessions',
            '*/5 * * * *',  -- Every 5 minutes
            'SELECT refresh_recent_sessions();'
        );
        
        job_result := 'Maintenance jobs scheduled successfully';
    ELSE
        job_result := 'pg_cron not available - manual cleanup required';
    END IF;
    
    RETURN job_result;
END;
$$ LANGUAGE plpgsql;

-- ========================================
-- INITIAL SETUP COMPLETE
-- ========================================

-- Record schema version
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    description TEXT
);

INSERT INTO schema_version (version, description) 
VALUES (1, 'Initial schema with PostgreSQL + pgvector + caching');

-- Setup maintenance jobs
SELECT setup_maintenance_jobs() as maintenance_status;
