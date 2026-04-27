-- Security and Access Control Schema
-- Migration 002: Add security tables for agent-based access control

-- Create security-related types
CREATE TYPE permission_type AS ENUM ('read', 'write', 'delete', 'admin', 'grant');
CREATE TYPE agent_type AS ENUM ('primary', 'controller', 'controlled');
CREATE TYPE security_event_type AS ENUM ('agent_authenticated', 'permission_granted', 'permission_revoked', 'control_established', 'access_denied');

-- Agents table - stores agent identities and authentication
CREATE TABLE agents (
    agent_id VARCHAR(255) PRIMARY KEY,
    agent_type agent_type NOT NULL DEFAULT 'primary',
    name VARCHAR(500),
    metadata JSONB DEFAULT '{}',
    api_key_hash VARCHAR(64),  -- SHA-256 hash of API key
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_login TIMESTAMP WITH TIME ZONE,
    
    -- Indexes for performance
    INDEX idx_agents_agent_type (agent_type),
    INDEX idx_agents_is_active (is_active),
    INDEX idx_agents_created_at (created_at),
    INDEX idx_agents_last_login (last_login)
);

-- Access Policies - defines what agents can do
CREATE TABLE access_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    permissions permission_type[] NOT NULL,  -- Array of permissions
    resource_id VARCHAR(255),  -- Optional: specific resource (session_id, memory_id, etc.)
    granted_by VARCHAR(255) NOT NULL REFERENCES agents(agent_id),
    granted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE,  -- Optional expiration
    revoked_at TIMESTAMP WITH TIME ZONE,
    revoked_by VARCHAR(255) REFERENCES agents(agent_id),
    is_active BOOLEAN DEFAULT true,
    conditions JSONB DEFAULT '{}',  -- Additional conditions for access
    
    -- Indexes for performance
    INDEX idx_access_policies_agent_id (agent_id),
    INDEX idx_access_policies_resource_id (resource_id),
    INDEX idx_access_policies_granted_by (granted_by),
    INDEX idx_access_policies_expires_at (expires_at),
    INDEX idx_access_policies_is_active (is_active),
    UNIQUE (agent_id, resource_id)  -- One policy per agent per resource
);

-- Agent Relationships - defines control hierarchies
CREATE TABLE agent_relationships (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    controller_agent_id VARCHAR(255) NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    controlled_agent_id VARCHAR(255) NOT NULL REFERENCES agents(agent_id) ON DELETE CASCADE,
    established_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_active BOOLEAN DEFAULT true,
    conditions JSONB DEFAULT '{}',
    
    -- Indexes for performance
    INDEX idx_agent_relationships_controller (controller_agent_id),
    INDEX idx_agent_relationships_controlled (controlled_agent_id),
    INDEX idx_agent_relationships_is_active (is_active),
    UNIQUE (controller_agent_id, controlled_agent_id)
);

-- Security Events - audit trail for security operations
CREATE TABLE security_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type security_event_type NOT NULL,
    agent_id VARCHAR(255) REFERENCES agents(agent_id),
    details JSONB NOT NULL DEFAULT '{}',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ip_address INET,
    user_agent TEXT,
    
    -- Indexes for performance
    INDEX idx_security_events_event_type (event_type),
    INDEX idx_security_events_agent_id (agent_id),
    INDEX idx_security_events_timestamp (timestamp),
    INDEX idx_security_events_details_gin (details)
);

-- Access Audit Log - detailed audit of all access attempts
CREATE TABLE access_audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(agent_id),
    operation VARCHAR(100) NOT NULL,
    resource_id VARCHAR(255),
    resource_type VARCHAR(50),  -- 'session', 'memory', 'policy', etc.
    success BOOLEAN NOT NULL,
    details JSONB DEFAULT '{}',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    execution_time_ms INTEGER,  -- Time taken for operation
    
    -- Indexes for performance
    INDEX idx_access_audit_agent_id (agent_id),
    INDEX idx_access_audit_operation (operation),
    INDEX idx_access_audit_timestamp (timestamp),
    INDEX idx_access_audit_success (success),
    INDEX idx_access_audit_resource_type (resource_type)
);

-- Update existing tables to include agent ownership

-- Add agent_id to sessions table
ALTER TABLE sessions ADD COLUMN agent_id VARCHAR(255) REFERENCES agents(agent_id);
ALTER TABLE sessions ADD COLUMN created_by_agent VARCHAR(255) REFERENCES agents(agent_id);
ALTER TABLE sessions ADD COLUMN access_policy_id UUID REFERENCES access_policies(id);

-- Add indexes for session security
CREATE INDEX idx_sessions_agent_id (sessions.agent_id);
CREATE INDEX idx_sessions_created_by_agent (sessions.created_by_agent);

-- Add agent_id to memories table for row-level security
ALTER TABLE memories ADD COLUMN created_by_agent VARCHAR(255) REFERENCES agents(agent_id);

-- Add index for memory security
CREATE INDEX idx_memories_created_by_agent (memories.created_by_agent);

-- Row Level Security (RLS) Policies

-- Enable RLS on sensitive tables
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE access_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_relationships ENABLE ROW LEVEL SECURITY;

-- Session access policy - agents can only access sessions they created or have permission for
CREATE POLICY session_access_policy ON sessions
    USING (
        created_by_agent = current_setting('app.current_agent_id', true) OR
        EXISTS (
            SELECT 1 FROM access_policies ap
            WHERE ap.agent_id = current_setting('app.current_agent_id', true)
            AND 'read' = ANY(ap.permissions)
            AND (ap.resource_id IS NULL OR ap.resource_id = sessions.id)
            AND (ap.expires_at IS NULL OR ap.expires_at > NOW())
            AND ap.is_active = true
        )
    );

-- Memory access policy - agents can only access memories they created or have permission for
CREATE POLICY memory_access_policy ON memories
    USING (
        created_by_agent = current_setting('app.current_agent_id', true) OR
        EXISTS (
            SELECT 1 FROM access_policies ap
            WHERE ap.agent_id = current_setting('app.current_agent_id', true)
            AND 'read' = ANY(ap.permissions)
            AND (ap.resource_id IS NULL OR ap.resource_id = memories.id)
            AND (ap.expires_at IS NULL OR ap.expires_at > NOW())
            AND ap.is_active = true
        )
    );

-- Access policy access policy - agents can only see their own policies unless they're admins
CREATE POLICY access_policy_access_policy ON access_policies
    USING (
        agent_id = current_setting('app.current_agent_id', true) OR
        granted_by = current_setting('app.current_agent_id', true) OR
        EXISTS (
            SELECT 1 FROM access_policies ap2
            WHERE ap2.agent_id = current_setting('app.current_agent_id', true)
            AND 'admin' = ANY(ap2.permissions)
            AND ap2.is_active = true
        )
    );

-- Agent relationship access policy
CREATE POLICY agent_relationship_access_policy ON agent_relationships
    USING (
        controller_agent_id = current_setting('app.current_agent_id', true) OR
        controlled_agent_id = current_setting('app.current_agent_id', true) OR
        EXISTS (
            SELECT 1 FROM access_policies ap
            WHERE ap.agent_id = current_setting('app.current_agent_id', true)
            AND 'admin' = ANY(ap.permissions)
            AND ap.is_active = true
        )
    );

-- Security Functions

-- Function to set current agent context
CREATE OR REPLACE FUNCTION set_agent_context(agent_id VARCHAR(255))
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_agent_id', agent_id, true);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to clear agent context
CREATE OR REPLACE FUNCTION clear_agent_context()
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_agent_id', '', true);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to check if agent has specific permission
CREATE OR REPLACE FUNCTION check_agent_permission(
    agent_id VARCHAR(255),
    required_permission permission_type,
    resource_id VARCHAR(255) DEFAULT NULL
)
RETURNS BOOLEAN AS $$
DECLARE
    has_permission BOOLEAN := false;
BEGIN
    -- Check direct permissions
    SELECT EXISTS (
        SELECT 1 FROM access_policies
        WHERE agent_id = check_agent_permission.agent_id
        AND required_permission = ANY(permissions)
        AND (resource_id IS NULL OR resource_id = check_agent_permission.resource_id)
        AND (expires_at IS NULL OR expires_at > NOW())
        AND is_active = true
    ) INTO has_permission;
    
    IF has_permission THEN
        RETURN true;
    END IF;
    
    -- Check inherited permissions through control relationships
    SELECT EXISTS (
        SELECT 1 FROM agent_relationships ar
        JOIN access_policies ap ON ar.controller_agent_id = ap.agent_id
        WHERE ar.controlled_agent_id = check_agent_permission.agent_id
        AND required_permission = ANY(ap.permissions)
        AND (ap.resource_id IS NULL OR ap.resource_id = check_agent_permission.resource_id)
        AND (ap.expires_at IS NULL OR ap.expires_at > NOW())
        AND ar.is_active = true
        AND ap.is_active = true
    ) INTO has_permission;
    
    RETURN has_permission;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Trigger to automatically set agent context on session creation
CREATE OR REPLACE FUNCTION set_session_agent_context()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.created_by_agent IS NOT NULL THEN
        PERFORM set_agent_context(NEW.created_by_agent);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_set_session_agent_context
    BEFORE INSERT ON sessions
    FOR EACH ROW EXECUTE FUNCTION set_session_agent_context();

-- Trigger to automatically set agent context on memory creation
CREATE OR REPLACE FUNCTION set_memory_agent_context()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.created_by_agent IS NOT NULL THEN
        PERFORM set_agent_context(NEW.created_by_agent);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_set_memory_agent_context
    BEFORE INSERT ON memories
    FOR EACH ROW EXECUTE FUNCTION set_memory_agent_context();

-- Update schema version
INSERT INTO schema_version (version, description) 
VALUES (2, 'Added security and access control schema');

-- Create default admin agent for system operations
INSERT INTO agents (agent_id, agent_type, name, metadata)
VALUES ('system_admin', 'controller', 'System Administrator', '{"system": true}')
ON CONFLICT (agent_id) DO NOTHING;

-- Grant admin permissions to system admin
INSERT INTO access_policies (agent_id, permissions, granted_by)
VALUES ('system_admin', ARRAY['read', 'write', 'delete', 'admin', 'grant'], 'system_admin')
ON CONFLICT (agent_id, resource_id) DO NOTHING;
