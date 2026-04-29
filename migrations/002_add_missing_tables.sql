-- Add missing tables and columns for complete functionality

-- Add agents table if it doesn't exist
CREATE TABLE IF NOT EXISTS agents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) UNIQUE NOT NULL,
    agent_type VARCHAR(50) NOT NULL DEFAULT 'primary',
    name VARCHAR(500),
    api_key_hash VARCHAR(255),  -- Hashed API key
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_active TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'
);

-- Create indexes for agents if they don't exist
CREATE INDEX IF NOT EXISTS idx_agents_agent_id ON agents(agent_id);
CREATE INDEX IF NOT EXISTS idx_agents_type ON agents(agent_type);
CREATE INDEX IF NOT EXISTS idx_agents_last_active ON agents(last_active);

-- Add token_count column to embedding_cache if it doesn't exist
ALTER TABLE embedding_cache 
ADD COLUMN IF NOT EXISTS token_count INTEGER DEFAULT 0;

-- Insert a test agent for security testing
INSERT INTO agents (agent_id, agent_type, name, metadata)
VALUES ('test_agent_123', 'primary', 'Test Agent', '{"test": true}')
ON CONFLICT (agent_id) DO NOTHING;
