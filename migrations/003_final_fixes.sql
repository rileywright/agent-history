-- Final schema fixes for complete functionality

-- Add missing is_active column to agents table
ALTER TABLE agents 
ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT true;

-- Add missing usage_count column to embedding_cache table  
ALTER TABLE embedding_cache
ADD COLUMN IF NOT EXISTS usage_count INTEGER DEFAULT 0;

-- Update the test agent to be active
UPDATE agents SET is_active = true WHERE agent_id = 'test_agent_123';
