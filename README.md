# Agentic AI Context History System

> **Note:** If code blocks appear with low contrast in your viewer:
> - **VS Code:** Enable dark mode or install a syntax highlighting extension
> - **GitHub:** Use dark mode or zoom in (Ctrl +)
> - **Local viewers:** Adjust your syntax highlighting theme

A PostgreSQL-based system for storing, retrieving, and managing Agentic AI conversation context history with semantic search capabilities.

## Overview

This system provides a robust, scalable solution for maintaining conversation history across AI interactions, enabling context continuity and intelligent context retrieval using vector similarity search.

## Key Features

- **Semantic Context Search**: Uses pgvector for finding similar context based on embeddings
- **LLM Agnostic**: Works with any AI model or framework (OpenAI, Anthropic, HuggingFace, etc.)
- **Enterprise Security**: Agent-based access control with row-level security
- **Intelligent Caching**: PostgreSQL-native caching for blazing fast context retrieval
- **Session Management**: Maintain conversation continuity across multiple interactions
- **Performance Optimized**: Materialized views, connection pooling, and analytics
- **Flexible Deployment**: Local development, network, or cloud-ready
- **AgentCore-Style API**: Simple interface like Amazon AgentCore memory system

## Architecture

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    LLM Integration Layer                    │
├─────────────────────────────────────────────────────────────┤
│  LLM Interfaces  │  Context Manager  │  Security Manager    │
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                   Python Abstraction Layer                   │
├─────────────────────────────────────────────────────────────┤
│  Memory/Session  │  Search Engine  │  Cache Manager  │  Config│
└─────────────────────────────────────────────────────────────┘
                                │
┌─────────────────────────────────────────────────────────────┐
│                    Database Layer                           │
├─────────────────────────────────────────────────────────────┤
│  PostgreSQL + pgvector  │  Security RLS  │  Caching Tables   │
└─────────────────────────────────────────────────────────────┘
```

### Database Schema Overview

The system uses a comprehensive PostgreSQL schema with three main components:

#### 1. Core Memory Tables
- **sessions**: Conversation/session management
- **memories**: Individual messages with full-text search
- **embeddings**: Vector storage with pgvector similarity search

#### 2. Security & Access Control
- **agents**: Agent identities and authentication
- **access_policies**: Permission-based access control
- **agent_relationships**: Control hierarchies
- **security_events**: Audit trail

#### 3. Performance & Caching
- **context_cache**: Pre-computed context windows
- **similarity_cache**: Cached vector search results
- **embedding_cache**: Frequently used embeddings
- **Materialized views**: Fast access to recent data

### Complete Database Schema (PostgreSQL + pgvector + Caching + Security)

#### Core Memory Tables

**sessions** (Conversations)
<div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
<pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">CREATE TABLE sessions (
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
);</pre>
</div>

**memories** (Messages)
```sql
CREATE TABLE memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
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
```

**embeddings** (Vector Storage)
```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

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
```

#### PostgreSQL-Native Caching Tables

**context_cache** (Pre-computed context windows)
```sql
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
```

**similarity_cache** (Cached similarity search results)
```sql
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
```

**session_aggregates** (Pre-computed session-level data)
```sql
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
```

**embedding_cache** (Frequently accessed embeddings)
```sql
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
```

#### Performance Optimization Tables

**search_stats** (Search performance tracking)
```sql
CREATE TABLE search_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES sessions(id),
    query_type VARCHAR(50) NOT NULL,  -- 'semantic', 'keyword', 'hybrid'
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
```

**cache_stats** (Cache performance tracking)
```sql
CREATE TABLE cache_stats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_type VARCHAR(50) NOT NULL,  -- 'context', 'similarity', 'embedding'
    operation VARCHAR(20) NOT NULL,   -- 'hit', 'miss', 'set', 'invalidate'
    cache_key VARCHAR(255),
    session_id UUID REFERENCES sessions(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Indexes for analytics
    INDEX idx_cache_stats_cache_type (cache_type),
    INDEX idx_cache_stats_operation (operation),
    INDEX idx_cache_stats_created_at (created_at)
);
```

#### Materialized Views for Fast Access

**recent_sessions_view** (Frequently accessed sessions)
```sql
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

-- Function to refresh materialized view
CREATE OR REPLACE FUNCTION refresh_recent_sessions()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY recent_sessions_view;
END;
$$ LANGUAGE plpgsql;
```

**popular_content_view** (Most frequently accessed content)
```sql
CREATE MATERIALIZED VIEW popular_content_view AS
SELECT 
    m.id,
    m.session_id,
    m.content,
    m.role,
    m.created_at,
    ec.usage_count as embedding_usage,
    cs.hit_count as context_hits
FROM memories m
LEFT JOIN embedding_cache ec ON md5(m.content) = ec.content_hash
LEFT JOIN context_cache cs ON m.id = ANY(cs.memory_ids)
WHERE ec.usage_count > 0 OR cs.hit_count > 0
ORDER BY COALESCE(ec.usage_count, 0) + COALESCE(cs.hit_count, 0) DESC;

-- Index for materialized view
CREATE INDEX idx_popular_content_view_usage ON popular_content_view(
    COALESCE(embedding_usage, 0) + COALESCE(context_hits, 0) DESC
);
```

#### Database Functions for Cache Management

**Cache Cleanup Function**
```sql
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
    
    -- Clean old embedding cache (keep for 30 days)
    DELETE FROM embedding_cache 
    WHERE last_used < NOW() - INTERVAL '30 days' AND usage_count < 2;
    GET DIAGNOSTICS embedding_deleted = ROW_COUNT;
    
    RETURN context_deleted + similarity_deleted + embedding_deleted;
END;
$$ LANGUAGE plpgsql;
```

**Cache Hit Tracking Function**
```sql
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
```

#### Automated Maintenance

**Scheduled Cleanup Job**
```sql
-- Create pg_cron extension if not exists
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- Schedule cache cleanup every hour
SELECT cron.schedule(
    'cleanup-expired-cache',
    '0 * * * *',  -- Every hour at minute 0
    'SELECT cleanup_expired_cache();'
);

-- Schedule materialized view refresh every 5 minutes
SELECT cron.schedule(
    'refresh-recent-sessions',
    '*/5 * * * *',  -- Every 5 minutes
    'SELECT refresh_recent_sessions();'
);
```

This comprehensive schema provides:
- **Core Memory Storage**: Sessions, memories, and embeddings
- **Intelligent Caching**: Context windows, similarity results, embeddings
- **Performance Optimization**: Materialized views, indexes, aggregation tables
- **Analytics & Monitoring**: Search stats, cache stats, usage tracking
- **Automated Maintenance**: Scheduled cleanup and refresh jobs

All caching is native to PostgreSQL - no external dependencies needed!

### Python Layer Architecture

#### Core Modules

**models/** - SQLAlchemy ORM models
- `conversation.py`
- `message.py`
- `embedding.py`
- `user.py`
- `session.py`

**services/** - Business logic layer
- `context_manager.py` - Context retrieval and windowing
- `search_engine.py` - Semantic and keyword search
- `session_manager.py` - Session lifecycle
- `embedding_service.py` - Vector generation and storage
- `cache_manager.py` - PostgreSQL-native caching operations

**interfaces/** - LLM-agnostic interfaces
- `llm_interface.py` - Abstract base class for LLM integration
- `context_provider.py` - Context injection interface
- `storage_interface.py` - Storage abstraction

**utils/** - Utilities and helpers
- `database.py` - Database connection and setup
- `config.py` - Configuration management
- `migrations.py` - Database migrations
- `logging.py` - Structured logging

#### Key Classes

```python
class ContextManager:
    def get_relevant_context(self, query: str, conversation_id: str, limit: int = 10)
    def create_context_window(self, conversation_id: str, window_type: str)
    def update_context(self, message: Message)

class SearchEngine:
    def semantic_search(self, query_embedding: Vector, limit: int = 10)
    def keyword_search(self, query: str, limit: int = 10)
    def hybrid_search(self, query: str, limit: int = 10)

class CacheManager:
    def get_cached_context(self, conversation_id: str, window_type: str) -> Optional[List[Message]]
    def cache_context_window(self, conversation_id: str, context: List[Message], ttl: int = 3600)
    def get_cached_similarity(self, query_hash: str) -> Optional[List[Message]]
    def cache_similarity_results(self, query_hash: str, results: List[Message], ttl: int = 1800)
    def invalidate_conversation_cache(self, conversation_id: str)

class LLMInterface:
    def generate_embedding(self, text: str) -> Vector
    def inject_context(self, context: List[Message]) -> str
    def extract_context(self, response: str) -> Dict
```

### Integration Patterns

#### Context Injection Flow with Caching

1. **Input Processing**: Receive user query/message
2. **Cache Check**: Check for cached context/similarity results
3. **Embedding Generation**: Create vector representation of input (if not cached)
4. **Similarity Search**: Find semantically similar past messages (cache results)
5. **Context Windowing**: Select optimal context subset (cache windows)
6. **Context Injection**: Format and inject into LLM prompt
7. **Response Processing**: Store interaction and update context
8. **Cache Update**: Store new context windows and similarity results

#### Cache-First Retrieval Strategy

```python
def get_relevant_context_with_cache(query: str, conversation_id: str):
    # 1. Check cache first
    cache_key = generate_cache_key(query, conversation_id)
    cached_context = cache_manager.get_cached_context(conversation_id, "recent")
    
    if cached_context and not is_cache_expired(cached_context):
        return cached_context
    
    # 2. Perform search if cache miss
    context = context_manager.get_relevant_context(query, conversation_id)
    
    # 3. Update cache
    cache_manager.cache_context_window(conversation_id, context)
    
    return context
```

#### Session Management

1. **Session Creation**: Initialize new session or resume existing
2. **Context Loading**: Load relevant conversation history
3. **Interaction Tracking**: Store all messages and metadata
4. **Context Updates**: Maintain semantic embeddings
5. **Session Persistence**: Save state for future interactions

### Deployment Architecture

#### Local Development
```
Docker Compose:
- PostgreSQL + pgvector
- Python application
- Web UI (optional)
- pgBouncer (connection pooling)
```

#### Network Deployment
```
Kubernetes/Docker Swarm:
- PostgreSQL cluster
- Application pods
- Load balancer
- Monitoring stack
```

#### Cloud Deployment
```
Managed Services:
- AWS RDS PostgreSQL + pgvector
- Azure Database for PostgreSQL
- Google Cloud SQL
- Container orchestration
```

### Configuration Management

#### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost/agentic_history
VECTOR_DIMENSION=1536

# Embedding Model
EMBEDDING_MODEL=text-embedding-ada-002
EMBEDDING_API_KEY=your_api_key

# Application
CONTEXT_WINDOW_SIZE=4000
SIMILARITY_THRESHOLD=0.7
CACHE_TTL=3600
```

#### Configuration File
```yaml
database:
  host: localhost
  port: 5432
  name: agentic_history
  pool_size: 10

embedding:
  model: text-embedding-ada-002
  dimension: 1536
  batch_size: 100

context:
  window_size: 4000
  similarity_threshold: 0.7
  max_context_messages: 50

search:
  semantic_weight: 0.7
  keyword_weight: 0.3
  max_results: 20
```

### API Design

#### REST Endpoints

```
POST /api/conversations          # Create new conversation
GET /api/conversations/{id}      # Get conversation details
POST /api/conversations/{id}/messages  # Add message
GET /api/conversations/{id}/context    # Get relevant context
POST /api/search/semantic        # Semantic search
POST /api/search/hybrid          # Hybrid search
GET /api/sessions/{id}           # Get session info
POST /api/sessions               # Create session
```

#### Python API

```python
from agentic_history import ContextManager, SearchEngine

# Initialize
context_manager = ContextManager(database_url="postgres://...")
search_engine = SearchEngine(database_url="postgres://...")

# Use in application
relevant_context = context_manager.get_relevant_context(
    query="What did we discuss about database design?",
    conversation_id="conv-123",
    limit=10
)

# Search across all conversations
similar_messages = search_engine.semantic_search(
    query_embedding=embedding,
    limit=20
)
```

### Performance Considerations

#### Indexing Strategy
- **Vector Index**: HNSW index on embeddings table
- **Time Index**: Composite index on timestamp + conversation_id
- **Full-text Search**: GIN index on message content
- **JSON Index**: GIN index on metadata fields

#### PostgreSQL-Native Caching Strategy

**Materialized Views for Context Windows**
```sql
-- Frequently accessed context windows
CREATE MATERIALIZED VIEW recent_context_windows AS
SELECT 
    cw.conversation_id,
    cw.message_ids,
    cw.window_type,
    cw.created_at
FROM context_windows cw
WHERE cw.created_at > NOW() - INTERVAL '24 hours'
WITH DATA;

-- Refresh strategy
CREATE OR REPLACE FUNCTION refresh_context_windows()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY recent_context_windows;
END;
$$ LANGUAGE plpgsql;
```

**Table-Based Caching**
```sql
-- Cache table for pre-computed similarity results
CREATE TABLE similarity_cache (
    cache_key VARCHAR(255) PRIMARY KEY,
    query_vector VECTOR(1536),
    result_message_ids UUID[],
    similarity_scores FLOAT[],
    created_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP,
    hit_count INTEGER DEFAULT 0
);

-- Cache table for embedding aggregations
CREATE TABLE conversation_embeddings (
    conversation_id UUID PRIMARY KEY,
    aggregated_embedding VECTOR(1536),
    message_count INTEGER,
    last_updated TIMESTAMP DEFAULT NOW()
);
```

**PostgreSQL Caching Features**
- **Shared Buffers**: PostgreSQL's internal buffer cache (typically 25% of RAM)
- **Query Plan Caching**: Reuse execution plans for repeated queries
- **Connection Pooling**: pgBouncer for efficient connection management
- **Prepared Statements**: Reduce query parsing overhead

**Application-Level Caching with PostgreSQL**
```python
class PostgresCache:
    def cache_context_window(self, conversation_id: str, context: List[Message])
    def get_cached_context(self, conversation_id: str, window_type: str)
    def cache_similarity_results(self, query_hash: str, results: List[Message])
    def invalidate_cache(self, conversation_id: str)
```

#### Scaling Strategies
- **Read Replicas**: Distribute search queries
- **Partitioning**: Time-based partitioning for large datasets
- **Connection Pooling**: Efficient database connection management

### Security Considerations

#### Data Protection
- **Encryption at Rest**: PostgreSQL encryption
- **Encryption in Transit**: TLS for all connections
- **Access Control**: Row-level security policies
- **Audit Logging**: Track all data access

#### Privacy Features
- **Data Anonymization**: Optional user data hashing
- **Retention Policies**: Automatic data cleanup
- **Consent Management**: User-controlled data deletion
- **Compliance**: GDPR/CCPA considerations

### Monitoring and Observability

#### Metrics
- **Query Performance**: Database query times
- **Search Accuracy**: Relevance scores and feedback
- **Usage Statistics**: API calls and storage usage
- **System Health**: Resource utilization

#### Logging
- **Structured Logging**: JSON format with correlation IDs
- **Performance Logging**: Query execution times
- **Error Tracking**: Detailed error context
- **Audit Trail**: Data access and modifications

## Quick Start

### AgentCore-Style Setup (Recommended)

```python
# Just like AgentCore - minimal parameters, maximum power
from agentic_history import Memory

memory = Memory(
    database_url="postgresql://user:pass@localhost/ai_memory",
    context_window=4000,  # Max tokens in context
    similarity_threshold=0.7  # How similar to search for
)

# Save and retrieve memories instantly
memory.save("User asked about Python errors", "user")
memory.save("Python has try-except blocks", "assistant")
context = memory.get("Python programming")  # Returns relevant context
```

### Secure Setup (Enterprise)

```python
# Enterprise-grade with access control
from agentic_history import SecureMemory, Permission

secure_memory = SecureMemory(
    database_url="postgresql://user:pass@localhost/ai_memory",
    agent_id="agent_001",
    api_key="secure_api_key"
)

# All operations are now authenticated and controlled
secure_memory.save("Confidential project data", "user")
```

### LLM Integration

```python
# Works with any LLM - OpenAI, Anthropic, HuggingFace
from agentic_history.llm_integration import create_openai_integration

llm_integration = create_openai_integration(memory, "your-api-key")
response = llm_integration.chat("How do I handle exceptions?")
# Context automatically retrieved and injected!
```

### Minimal Required Parameters

**Only 3 Parameters Needed:**
```python
memory = Memory(
    database_url="your_postgres_connection_string",  # REQUIRED
    context_window=4000,  # OPTIONAL: defaults to 4000 tokens
    similarity_threshold=0.7  # OPTIONAL: defaults to 0.7
)
```

### What Happens Automatically

**Zero-Setup PostgreSQL Configuration:**
- ✅ **Database Creation**: Creates database if it doesn't exist
- ✅ **pgvector Extension**: Installs and enables pgvector automatically
- ✅ **Schema Migration**: Sets up all tables and indexes
- ✅ **Optimal Defaults**: Pre-configured for best performance
- ✅ **Connection Pooling**: Efficient database connections
- ✅ **Caching**: PostgreSQL-native caching enabled

### Usage Patterns

#### Basic Memory Operations
```python
from agentic_history import Memory

memory = Memory(
    database_url="postgresql://localhost/ai_memory"
)

# Add memories (like AgentCore)
memory.save("user asked about Python errors", "user")
memory.save("I explained Python exception handling", "assistant")

# Retrieve relevant context
context = memory.get("Python errors")  # Returns relevant memories
```

#### Session-Based Memory
```python
# Create a session (conversation)
session = memory.create_session("Chat about database design")

# Add messages to session
session.add("user", "How do I design a user table?")
session.add("assistant", "Here's how to design a user table...")

# Get context for this session
context = session.get_context("Tell me more about user tables")
```

#### LLM Integration (AgentCore Style)
```python
from agentic_history import Memory
import openai

memory = Memory(database_url="postgresql://localhost/ai_memory")

def chat_with_memory(user_input):
    # Get relevant memories automatically
    relevant_context = memory.get(user_input)
    
    # Build prompt with context
    prompt = f"Relevant context: {relevant_context}\n\nUser: {user_input}"
    
    # Get AI response
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}]
    )
    
    ai_response = response.choices[0].message.content
    
    # Save the interaction
    memory.save(user_input, "user")
    memory.save(ai_response, "assistant")
    
    return ai_response
```

### Configuration Options (All Optional)

```python
# Advanced configuration (still simple)
memory = Memory(
    database_url="postgresql://localhost/ai_memory",
    
    # Context Management
    context_window=4000,           # Max tokens in context
    similarity_threshold=0.7,      # Similarity threshold for search
    max_memories_per_query=10,     # Max memories to retrieve
    
    # Embedding Settings
    embedding_model="text-embedding-ada-002",  # OpenAI model
    embedding_dimension=1536,       # Vector dimension
    
    # Performance
    cache_enabled=True,             # Enable PostgreSQL caching
    connection_pool_size=10,        # Database connection pool
    
    # Cleanup
    auto_cleanup=True,              # Auto-cleanup old memories
    retention_days=30               # Keep memories for 30 days
)
```

### One-Command Docker Setup

```bash
# PostgreSQL with pgvector ready to go
docker run -d \
  --name ai-memory-postgres \
  -e POSTGRES_PASSWORD=mypassword \
  -e POSTGRES_DB=ai_memory \
  -p 5432:5432 \
  agentic-history/postgres-pgvector

# Then just connect:
memory = Memory(database_url="postgresql://postgres:mypassword@localhost/ai_memory")
```

### Environment Variables (Optional)

```bash
# Set once, use everywhere
export AI_MEMORY_DB_URL="postgresql://localhost/ai_memory"
export AI_MEMORY_CONTEXT_WINDOW="4000"
export AI_MEMORY_SIMILARITY_THRESHOLD="0.7"

# Then in code:
memory = Memory()  # Uses environment variables automatically
```

## Python Class Design & Imports

### Package Structure

```
agentic_history/
├── __init__.py              # Main imports
├── memory.py               # Core Memory class
├── session.py              # Session management
├── database.py             # Database operations
├── embeddings.py           # Vector operations
├── cache.py                # PostgreSQL caching
├── config.py               # Configuration management
└── exceptions.py           # Custom exceptions
```

### Clean Import Design

#### Main Import (Like AgentCore)
```python
# Single import - everything you need
from agentic_history import Memory, Session

# Alternative: Everything in one place
from agentic_history import *
# Gives you: Memory, Session, MemoryConfig, etc.
```

#### Granular Imports
```python
# Import specific components
from agentic_history import Memory
from agentic_history.memory import MemoryConfig
from agentic_history.session import Session
from agentic_history.exceptions import MemoryError
```

### Core Class Design

#### Main Memory Class
```python
# agentic_history/memory.py
class Memory:
    """Main memory interface - like AgentCore Memory"""
    
    def __init__(self, 
                 database_url: str = None,
                 context_window: int = 4000,
                 similarity_threshold: float = 0.7,
                 **kwargs):
        """Initialize memory with optional configuration"""
        
    def save(self, content: str, role: str, session_id: str = None) -> str:
        """Save a memory/message, returns memory ID"""
        
    def get(self, query: str, limit: int = 10, session_id: str = None) -> List[str]:
        """Get relevant memories for a query"""
        
    def create_session(self, title: str = None) -> 'Session':
        """Create a new session/conversation"""
        
    def get_session(self, session_id: str) -> 'Session':
        """Get an existing session"""
        
    def search(self, query: str, **filters) -> List[Dict]:
        """Advanced search with filters"""
        
    def delete(self, memory_id: str) -> bool:
        """Delete a specific memory"""
        
    def clear(self, session_id: str = None) -> bool:
        """Clear memories (all or specific session)"""
```

#### Session Class
```python
# agentic_history/session.py
class Session:
    """Session/conversation management"""
    
    def __init__(self, session_id: str, memory: Memory):
        self.session_id = session_id
        self.memory = memory
        
    def add(self, role: str, content: str) -> str:
        """Add message to session"""
        
    def get_context(self, query: str = None, limit: int = 10) -> str:
        """Get formatted context for this session"""
        
    def get_messages(self, limit: int = None) -> List[Dict]:
        """Get all messages in this session"""
        
    def title(self) -> str:
        """Get or generate session title"""
        
    def delete(self) -> bool:
        """Delete this session"""
```

### Usage Examples

#### Basic Usage
```python
# Single import - ready to use
from agentic_history import Memory

memory = Memory(database_url="postgresql://localhost/ai_memory")

# Save and retrieve
memory_id = memory.save("User asked about Python", "user")
context = memory.get("Python programming")
```

#### Session-Based Usage
```python
from agentic_history import Memory, Session

memory = Memory(database_url="postgresql://localhost/ai_memory")
session = memory.create_session("Python help session")

# Add messages
session.add("user", "How do I handle exceptions?")
session.add("assistant", "Use try-except blocks...")

# Get context
context = session.get_context("Tell me more about exceptions")
```

#### Advanced Usage with Configuration
```python
from agentic_history import Memory, MemoryConfig

# Configuration object
config = MemoryConfig(
    database_url="postgresql://localhost/ai_memory",
    context_window=4000,
    similarity_threshold=0.7,
    embedding_model="text-embedding-ada-002"
)

memory = Memory(config=config)
```

### Factory Pattern Support
```python
# agentic_history/__init__.py
def create_memory(database_url: str, **kwargs) -> Memory:
    """Factory function to create Memory instance"""
    return Memory(database_url=database_url, **kwargs)

def connect_memory(database_url: str) -> Memory:
    """Connect to existing memory database"""
    return Memory(database_url=database_url)

# Usage
from agentic_history import create_memory, connect_memory

memory = create_memory("postgresql://localhost/ai_memory", context_window=2000)
existing = connect_memory("postgresql://localhost/ai_memory")
```

### Context Manager Support
```python
# agentic_history/memory.py
class Memory:
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()

# Usage
from agentic_history import Memory

with Memory(database_url="postgresql://localhost/ai_memory") as memory:
    memory.save("Test message", "user")
    # Auto cleanup when exiting context
```

### Exception Handling
```python
# agentic_history/exceptions.py
class MemoryError(Exception):
    """Base memory exception"""
    pass

class DatabaseConnectionError(MemoryError):
    """Database connection failed"""
    pass

class EmbeddingError(MemoryError):
    """Embedding generation failed"""
    pass

class SessionNotFoundError(MemoryError):
    """Session not found"""
    pass

# Usage
from agentic_history import Memory, MemoryError, DatabaseConnectionError

try:
    memory = Memory(database_url="invalid_url")
except DatabaseConnectionError as e:
    print(f"Failed to connect: {e}")
```

### Package __init__.py Design
```python
# agentic_history/__init__.py
from .memory import Memory, MemoryConfig
from .session import Session
from .exceptions import (
    MemoryError,
    DatabaseConnectionError,
    EmbeddingError,
    SessionNotFoundError
)
from .database import create_memory, connect_memory

# Version
__version__ = "1.0.0"

# What gets imported with "from agentic_history import *"
__all__ = [
    "Memory",
    "MemoryConfig", 
    "Session",
    "MemoryError",
    "DatabaseConnectionError",
    "EmbeddingError",
    "SessionNotFoundError",
    "create_memory",
    "connect_memory"
]
```

### Migration Path

**Start Simple, Scale Later**
```python
# Start with default setup
memory = Memory(database_url="postgresql://localhost/ai_memory")

# Later, migrate to production database
memory = Memory(database_url="postgresql://prod-db/ai_memory")

# All your data migrates automatically
```


## Getting Started (Traditional)

### Prerequisites
- PostgreSQL 14+ with pgvector extension (optional for advanced use)
- Python 3.9+
- Docker (optional, for local development)

### Installation

### Basic Installation
```bash
pip install agentic-history
```

### With LLM Providers
```bash
pip install agentic-history[openai,anthropic]  # For OpenAI/Anthropic
pip install agentic-history[local-embeddings]  # For local embeddings
pip install agentic-history[all]  # All optional features
```

### Docker Setup (Recommended)
```bash
# Start PostgreSQL with pgvector
docker-compose up -d postgres

# Install and run
pip install agentic-history
python examples/basic_usage.py
```

### Quick Start (Traditional)
```python
from agentic_history import ContextManager

# Initialize with your database
context_manager = ContextManager(
    database_url="postgresql://user:pass@localhost/agentic_history"
)

# Create a conversation and start storing context
conversation_id = context_manager.create_conversation(
    user_id="user-123",
    title="Database Design Discussion"
)

# Add messages
context_manager.add_message(
    conversation_id=conversation_id,
    role="user",
    content="What's the best way to design a schema for user data?"
)

# Get relevant context for new queries
context = context_manager.get_relevant_context(
    query="Tell me more about the user schema",
    conversation_id=conversation_id
)
```

## Examples & Documentation

### Basic Usage Examples
```bash
python examples/basic_usage.py          # Core functionality
python examples/security_examples.py    # Security & access control
python examples/llm_integration_examples.py  # LLM integration patterns
python examples/real_world_integration.py   # Real-world use cases
```

### Key Examples

#### **Customer Support Chatbot**
```python
# Full conversation history with context
session = memory.create_session("Customer Support - John Doe")
session.add("customer", "My internet keeps disconnecting")
response = llm_integration.chat("Still not working, send technician?", 
                               session_id=session.session_id)
```

#### **Secure Multi-Agent System**
```python
# Agent isolation and controlled access
secure_memory.grant_permission("support_agent", Permission.READ, "medical_session")
# Only authorized agents can access sensitive data
```

#### **Code Assistant with Context**
```python
# Technical context automatically included
memory.save("User building Flask app with SQLAlchemy", "user")
response = llm_integration.chat("How to implement password reset in Flask?")
```

## Development Status

### ✅ Completed Features
- [x] **Core Memory System**: PostgreSQL + pgvector + caching
- [x] **Security Layer**: Agent-based access control with RLS
- [x] **LLM Integration**: OpenAI, Anthropic, HuggingFace support
- [x] **Performance Optimization**: Caching, indexing, materialized views
- [x] **AgentCore-Style API**: Simple, intuitive interface
- [x] **Docker Support**: Ready-to-run containers
- [x] **Comprehensive Examples**: Real-world integration patterns

### Current Status: Production Ready

The system is complete and ready for production use with enterprise-grade security, performance optimization, and comprehensive LLM integration.

## Contributing

This project is designed to be a foundational component for Agentic AI systems. Contributions are welcome in areas of:

- **Database Optimization**: Query performance, indexing strategies
- **Search Algorithms**: Advanced semantic search techniques
- **Integration Patterns**: New LLM providers, frameworks
- **Performance Improvements**: Caching strategies, optimization
- **Security Enhancements**: Additional security features
- **Documentation**: Examples, tutorials, guides

### Development Setup
```bash
git clone https://github.com/agentic-ai/agentic-history
cd agentic-history
pip install -e ".[dev]"
docker-compose up -d postgres
python examples/basic_usage.py
```

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- **PostgreSQL + pgvector**: Powerful vector database foundation
- **Amazon AgentCore**: Inspiration for simple, intuitive API design
- **OpenAI, Anthropic, HuggingFace**: LLM integration patterns
