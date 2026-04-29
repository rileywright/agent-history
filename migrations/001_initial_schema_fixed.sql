-- Initial Schema for Agentic AI Context History
-- PostgreSQL 15+ with pgvector extension

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Custom types
CREATE TYPE memory_role AS ENUM ('user', 'assistant', 'system');
CREATE TYPE cache_type AS ENUM ('context', 'similarity', 'embedding');

-- Security: Agents (for access control)
CREATE TABLE agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) UNIQUE NOT NULL,
    agent_type VARCHAR(50) NOT NULL DEFAULT 'primary',
    name VARCHAR(500),
    api_key_hash VARCHAR(255),  -- Hashed API key
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_active TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Create indexes for agents
CREATE INDEX idx_agents_agent_id ON agents(agent_id);
CREATE INDEX idx_agents_type ON agents(agent_type);
CREATE INDEX idx_agents_last_active ON agents(last_active);

-- Sessions (Conversations)
CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(500),
    user_identifier VARCHAR(255),  -- Optional user identification
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Create indexes for sessions
CREATE INDEX idx_sessions_created_at ON sessions(created_at);
CREATE INDEX idx_sessions_updated_at ON sessions(updated_at);
CREATE INDEX idx_sessions_user_identifier ON sessions(user_identifier);

-- Memories (Messages)
CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role memory_role NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Create indexes for memories
CREATE INDEX idx_memories_session_id ON memories(session_id);
CREATE INDEX idx_memories_created_at ON memories(created_at);
CREATE INDEX idx_memories_role ON memories(role);
CREATE INDEX idx_memories_session_created ON memories(session_id, created_at DESC);

-- Full-text search index
CREATE INDEX idx_memories_content_gin ON memories USING gin(to_tsvector('english', content));

-- Embeddings (Vector Storage)
CREATE TABLE embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    memory_id UUID NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
    embedding VECTOR(1536) NOT NULL,  -- OpenAI ada-002 dimension
    model_name VARCHAR(100) NOT NULL DEFAULT 'text-embedding-ada-002',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Vector similarity index (HNSW for fast approximate search)
CREATE INDEX idx_embeddings_vector ON embeddings USING hnsw(embedding vector_cosine_ops);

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
    last_accessed TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for context_cache
CREATE INDEX idx_context_cache_session_id ON context_cache(session_id);
CREATE INDEX idx_context_cache_query_hash ON context_cache(query_hash);
CREATE INDEX idx_context_cache_expires_at ON context_cache(expires_at);
CREATE INDEX idx_context_cache_last_accessed ON context_cache(last_accessed);

-- Similarity Cache (Cached vector search results)
CREATE TABLE similarity_cache (
    cache_key VARCHAR(255) PRIMARY KEY,
    query_vector VECTOR(1536) NOT NULL,
    similarity_threshold FLOAT NOT NULL,
    result_memory_ids UUID[] NOT NULL,
    result_scores FLOAT[] NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT (NOW() + INTERVAL '30 minutes'),
    hit_count INTEGER DEFAULT 0
);

-- Create indexes for similarity_cache
CREATE INDEX idx_similarity_cache_threshold ON similarity_cache(similarity_threshold);
CREATE INDEX idx_similarity_cache_expires_at ON similarity_cache(expires_at);

-- Embedding Cache (Frequently used embeddings)
CREATE TABLE embedding_cache (
    content_hash VARCHAR(64) PRIMARY KEY,
    content TEXT NOT NULL,
    embedding VECTOR(1536) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    token_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_accessed TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    access_count INTEGER DEFAULT 0
);

-- Create indexes for embedding_cache
CREATE INDEX idx_embedding_cache_model_name ON embedding_cache(model_name);
CREATE INDEX idx_embedding_cache_last_accessed ON embedding_cache(last_accessed);

-- Session Aggregates (Performance optimization)
CREATE TABLE session_aggregates (
    session_id UUID PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
    total_memories INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Role breakdown
    user_memories INTEGER DEFAULT 0,
    assistant_memories INTEGER DEFAULT 0,
    system_memories INTEGER DEFAULT 0
);

-- Create indexes for session_aggregates
CREATE INDEX idx_session_aggregates_last_updated ON session_aggregates(last_updated);

-- Search Statistics
CREATE TABLE search_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id),
    query_text TEXT NOT NULL,
    search_type VARCHAR(20) NOT NULL,  -- 'semantic', 'keyword', 'hybrid'
    results_count INTEGER NOT NULL,
    execution_time_ms INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for search_stats
CREATE INDEX idx_search_stats_session_id ON search_stats(session_id);
CREATE INDEX idx_search_stats_created_at ON search_stats(created_at);
CREATE INDEX idx_search_stats_type ON search_stats(search_type);

-- Cache Statistics
CREATE TABLE cache_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_type cache_type NOT NULL,
    operation VARCHAR(20) NOT NULL,  -- 'hit', 'miss', 'set', 'evict'
    cache_key VARCHAR(255),
    execution_time_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for cache_stats
CREATE INDEX idx_cache_stats_cache_type ON cache_stats(cache_type);
CREATE INDEX idx_cache_stats_created_at ON cache_stats(created_at);

-- Materialized Views for Performance
CREATE MATERIALIZED VIEW recent_sessions_view AS
SELECT 
    s.id,
    s.title,
    s.user_identifier,
    s.created_at,
    s.updated_at,
    sa.total_memories,
    sa.total_tokens
FROM sessions s
LEFT JOIN session_aggregates sa ON s.id = sa.session_id
WHERE s.updated_at >= NOW() - INTERVAL '7 days'
ORDER BY s.updated_at DESC;

-- Create unique index on materialized view
CREATE UNIQUE INDEX idx_recent_sessions_view_id ON recent_sessions_view(id);

-- Database Functions

-- Function to update session aggregates
CREATE OR REPLACE FUNCTION update_session_aggregates()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO session_aggregates (session_id, total_memories, total_tokens, last_updated, user_memories, assistant_memories, system_memories)
        VALUES (NEW.session_id, 1, COALESCE(NEW.token_count, 0), NOW(), 
                CASE WHEN NEW.role = 'user' THEN 1 ELSE 0 END,
                CASE WHEN NEW.role = 'assistant' THEN 1 ELSE 0 END,
                CASE WHEN NEW.role = 'system' THEN 1 ELSE 0 END)
        ON CONFLICT (session_id) DO UPDATE SET
            total_memories = session_aggregates.total_memories + 1,
            total_tokens = session_aggregates.total_tokens + COALESCE(NEW.token_count, 0),
            last_updated = NOW(),
            user_memories = session_aggregates.user_memories + CASE WHEN NEW.role = 'user' THEN 1 ELSE 0 END,
            assistant_memories = session_aggregates.assistant_memories + CASE WHEN NEW.role = 'assistant' THEN 1 ELSE 0 END,
            system_memories = session_aggregates.system_memories + CASE WHEN NEW.role = 'system' THEN 1 ELSE 0 END;
        RETURN NEW;
    END IF;
    
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Trigger to automatically update session aggregates
CREATE TRIGGER trigger_update_session_aggregates
    AFTER INSERT ON memories
    FOR EACH ROW
    EXECUTE FUNCTION update_session_aggregates();

-- Function to clean expired cache entries
CREATE OR REPLACE FUNCTION cleanup_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    cleaned_count INTEGER := 0;
    temp_count INTEGER;
BEGIN
    -- Clean expired context cache
    DELETE FROM context_cache WHERE expires_at < NOW();
    GET DIAGNOSTICS temp_count = ROW_COUNT;
    cleaned_count := cleaned_count + temp_count;
    
    -- Clean expired similarity cache
    DELETE FROM similarity_cache WHERE expires_at < NOW();
    GET DIAGNOSTICS temp_count = ROW_COUNT;
    cleaned_count := cleaned_count + temp_count;
    
    -- Clean old search stats (keep last 30 days)
    DELETE FROM search_stats WHERE created_at < NOW() - INTERVAL '30 days';
    GET DIAGNOSTICS temp_count = ROW_COUNT;
    cleaned_count := cleaned_count + temp_count;
    
    -- Clean old cache stats (keep last 7 days)
    DELETE FROM cache_stats WHERE created_at < NOW() - INTERVAL '7 days';
    GET DIAGNOSTICS temp_count = ROW_COUNT;
    cleaned_count := cleaned_count + temp_count;
    
    -- Refresh materialized view
    REFRESH MATERIALIZED VIEW CONCURRENTLY recent_sessions_view;
    
    RETURN cleaned_count;
END;
$$ LANGUAGE plpgsql;

-- Function to refresh materialized view
CREATE OR REPLACE FUNCTION refresh_recent_sessions()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY recent_sessions_view;
END;
$$ LANGUAGE plpgsql;

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    description TEXT
);

-- Insert initial version
INSERT INTO schema_version (version, description) 
VALUES (1, 'Initial schema with core tables, caching, and performance optimizations')
ON CONFLICT (version) DO NOTHING;

-- Setup automatic maintenance (if pg_cron is available)
DO $$
BEGIN
    -- Try to create the pg_cron extension
    BEGIN
        CREATE EXTENSION IF NOT EXISTS pg_cron;
        
        -- Schedule cache cleanup every hour
        SELECT cron.schedule('cleanup-expired-cache', '0 * * * *', 'SELECT cleanup_expired_cache();');
        
        -- Schedule materialized view refresh every 15 minutes
        SELECT cron.schedule('refresh-recent-sessions', '*/15 * * * *', 'SELECT refresh_recent_sessions();');
        
    EXCEPTION WHEN OTHERS THEN
        -- pg_cron not available, manual cleanup required
        INSERT INTO schema_version (version, description) 
        VALUES (0, 'pg_cron not available - manual cleanup required')
        ON CONFLICT (version) DO NOTHING;
    END;
END $$;
