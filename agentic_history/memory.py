"""
Core Memory class for Agentic AI Context History
Main interface like Amazon AgentCore memory system
"""

import hashlib
import json
import logging
import time
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta

from .database import DatabaseManager, DatabaseConnection
from .config import MemoryConfig, setup_logging
from .embeddings import EmbeddingService
from .cache import CacheManager
from .search import SearchEngine
from .session import Session
import psycopg2
from psycopg2.extras import execute_values, Json

from .exceptions import (
    MemoryError, DatabaseConnectionError, EmbeddingError,
    SessionNotFoundError, ValidationError, TokenLimitError
)

logger = logging.getLogger(__name__)


class Memory:
    """
    Main Memory interface - like Amazon AgentCore Memory
    
    Provides simple methods for storing and retrieving contextual memories
    with PostgreSQL + pgvector + intelligent caching
    """
    
    def __init__(self, 
                 database_url: str = None,
                 context_window: int = 4000,
                 similarity_threshold: float = 0.7,
                 config: MemoryConfig = None,
                 **kwargs):
        """
        Initialize Memory system
        
        Args:
            database_url: PostgreSQL connection string (optional if config provided)
            context_window: Maximum tokens in context window
            similarity_threshold: Similarity threshold for semantic search
            config: Complete configuration object (optional)
            **kwargs: Additional configuration parameters
        """
        # Setup configuration
        if config:
            self.config = config
        else:
            # Build config from parameters
            config_dict = {
                'database_url': database_url,
                'context_window': context_window,
                'similarity_threshold': similarity_threshold,
                **kwargs
            }
            self.config = MemoryConfig(**config_dict)
        
        # Setup logging
        setup_logging(self.config)
        
        # Initialize database
        try:
            self.db_manager = DatabaseManager(
                self.config.database_url, 
                self.config.connection_pool_size
            )
            self.db_manager.initialize_database()
            logger.info("Database initialized successfully")
        except Exception as e:
            raise DatabaseConnectionError(
                f"Failed to initialize database: {e}",
                database_url=self.config.database_url,
                original_error=e
            )
        
        # Initialize services
        self.embedding_service = EmbeddingService(self.config)
        self.cache_manager = CacheManager(self.db_manager, self.config)
        self.search_engine = SearchEngine(self.db_manager, self.config)
        
        logger.info("Memory system initialized")
    
    def save(self, content: str, role: str, session_id: str = None) -> str:
        """
        Save a memory/message
        
        Args:
            content: The content/memory to save
            role: Role ('user', 'assistant', 'system')
            session_id: Optional session ID (creates new session if None)
            
        Returns:
            Memory ID
        """
        # Validate input
        if not content or not content.strip():
            raise ValidationError("Content cannot be empty", field="content")
        
        if role not in ['user', 'assistant', 'system']:
            raise ValidationError("Role must be 'user', 'assistant', or 'system'", field="role")
        
        # Create session if needed
        if not session_id:
            session_id = self.create_session().session_id
        
        # Check token count
        token_count = self._count_tokens(content)
        if token_count > self.config.context_window:
            raise TokenLimitError(
                f"Content exceeds token limit: {token_count} > {self.config.context_window}",
                token_count=token_count,
                limit=self.config.context_window
            )
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Insert memory
                    cursor.execute("""
                        INSERT INTO memories (session_id, role, content, token_count, metadata)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id
                    """, (session_id, role, content, token_count, Json({})))
                    
                    memory_id = cursor.fetchone()[0]
                    
                    # Generate and store embedding
                    try:
                        embedding = self.embedding_service.generate_embedding(content)
                        # Convert embedding to vector string for PostgreSQL
                        vector_str = f"[{','.join(map(str, embedding))}]"
                        cursor.execute("""
                            INSERT INTO embeddings (memory_id, embedding, model_name)
                            VALUES (%s, %s::vector, %s)
                        """, (memory_id, vector_str, self.config.embedding_model))
                    except EmbeddingError as e:
                        logger.warning(f"Failed to generate embedding for memory {memory_id}: {e}")
                        # Continue without embedding - memory is still saved
                    
                    # Invalidate relevant caches
                    self.cache_manager.invalidate_session_cache(session_id)
                    
                    conn.commit()
                    logger.info(f"Saved memory {memory_id} in session {session_id}")
                    
                    return memory_id
                    
        except Exception as e:
            raise MemoryError(f"Failed to save memory: {e}", "SAVE_ERROR", original_error=e)
    
    def get(self, query: str, limit: int = 10, session_id: str = None, search_type: str = "keyword") -> List[str]:
        """
        Get relevant memories for a query
        
        Args:
            query: Search query
            limit: Maximum number of memories to return
            session_id: Optional session ID to limit search to
            
        Returns:
            List of memory contents
        """
        if not query or not query.strip():
            raise ValidationError("Query cannot be empty", field="query")
        
        if limit <= 0:
            limit = self.config.max_memories_per_query
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(query, session_id, limit)
            cached_result = self.cache_manager.get_cached_context(cache_key)
            
            if cached_result:
                logger.debug(f"Cache hit for query: {query[:50]}...")
                return cached_result
            
            # Perform search
            start_time = time.time()
            memories = self.search_engine.search(
                query=query,
                limit=limit,
                session_id=session_id,
                search_type=search_type
            )
            execution_time = int((time.time() - start_time) * 1000)
            
            # Extract content
            memory_contents = [memory['content'] for memory in memories]
            
            # Cache result
            self.cache_manager.cache_context(cache_key, memory_contents)
            
            # Log search stats
            self._log_search_stats(query, len(memories), execution_time, False, session_id)
            
            logger.info(f"Retrieved {len(memories)} memories for query: {query[:50]}...")
            return memory_contents
            
        except Exception as e:
            raise MemoryError(f"Failed to get memories: {e}", "GET_ERROR", original_error=e)
    
    def create_session(self, title: str = None) -> Session:
        """
        Create a new session/conversation
        
        Args:
            title: Optional session title
            
        Returns:
            Session object
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO sessions (title, metadata)
                        VALUES (%s, %s)
                        RETURNING id, title, created_at
                    """, (title, Json({})))
                    
                    session_data = cursor.fetchone()
                    conn.commit()
                    
                    session = Session(
                        session_id=session_data[0],
                        title=session_data[1],
                        created_at=session_data[2],
                        memory=self
                    )
                    
                    logger.info(f"Created session {session.session_id}")
                    return session
                    
        except Exception as e:
            raise MemoryError(f"Failed to create session: {e}", "CREATE_SESSION_ERROR", original_error=e)
    
    def get_session_context(self, session_id: str, limit: int = 50) -> List[str]:
        """Get all memories from a session"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT content FROM memories
                        WHERE session_id = %s
                        ORDER BY created_at ASC
                        LIMIT %s
                    """, (session_id, limit))
                    
                    results = cursor.fetchall()
                    return [row[0] for row in results]
                    
        except Exception as e:
            raise MemoryError(f"Failed to get session context: {e}", "GET_SESSION_CONTEXT_ERROR", original_error=e)
    
    def get_sessions(self, limit: int = 50) -> List[Session]:
        """Get all sessions"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, title, created_at, updated_at
                        FROM sessions
                        ORDER BY updated_at DESC
                        LIMIT %s
                    """, (limit,))
                    
                    sessions_data = cursor.fetchall()
                    
                    sessions = []
                    for session_data in sessions_data:
                        session = Session(
                            session_id=session_data[0],
                            title=session_data[1],
                            created_at=session_data[2],
                            memory=self
                        )
                        sessions.append(session)
                    
                    return sessions
                    
        except Exception as e:
            raise MemoryError(f"Failed to get sessions: {e}", "GET_SESSIONS_ERROR", original_error=e)
    
    def get_session(self, session_id: str) -> Session:
        """
        Get an existing session
        
        Args:
            session_id: Session ID
            
        Returns:
            Session object
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT id, title, created_at, updated_at, metadata
                        FROM sessions
                        WHERE id = %s
                    """, (session_id,))
                    
                    result = cursor.fetchone()
                    if not result:
                        raise SessionNotFoundError(session_id)
                    
                    session = Session(
                        session_id=result[0],
                        title=result[1],
                        created_at=result[2],
                        updated_at=result[3],
                        metadata=result[4],
                        memory=self
                    )
                    
                    logger.debug(f"Retrieved session {session_id}")
                    return session
                    
        except SessionNotFoundError:
            raise
        except Exception as e:
            raise MemoryError(f"Failed to get session: {e}", "GET_SESSION_ERROR", original_error=e)
    
    def search(self, query: str, **filters) -> List[Dict]:
        """
        Advanced search with filters
        
        Args:
            query: Search query
            **filters: Additional filters (session_id, role, date_range, etc.)
            
        Returns:
            List of memory dictionaries with metadata
        """
        try:
            memories = self.search_engine.search(query=query, **filters)
            return memories
        except Exception as e:
            raise MemoryError(f"Search failed: {e}", "SEARCH_ERROR", original_error=e)
    
    def delete(self, memory_id: str) -> bool:
        """
        Delete a specific memory
        
        Args:
            memory_id: Memory ID to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Get session_id for cache invalidation
                    cursor.execute("""
                        SELECT session_id FROM memories WHERE id = %s
                    """, (memory_id,))
                    result = cursor.fetchone()
                    
                    if not result:
                        logger.warning(f"Memory {memory_id} not found for deletion")
                        return False
                    
                    session_id = result[0]
                    
                    # Delete memory (cascades to embeddings)
                    cursor.execute("DELETE FROM memories WHERE id = %s", (memory_id,))
                    deleted = cursor.rowcount > 0
                    
                    if deleted:
                        # Invalidate caches
                        self.cache_manager.invalidate_session_cache(session_id)
                        conn.commit()
                        logger.info(f"Deleted memory {memory_id}")
                    
                    return deleted
                    
        except Exception as e:
            raise MemoryError(f"Failed to delete memory: {e}", "DELETE_ERROR", original_error=e)
    
    def clear(self, session_id: str = None) -> bool:
        """
        Clear memories (all or specific session)
        
        Args:
            session_id: Optional session ID to clear (clears all if None)
            
        Returns:
            True if cleared successfully
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    if session_id:
                        # Clear specific session
                        cursor.execute("DELETE FROM memories WHERE session_id = %s", (session_id,))
                        cursor.execute("DELETE FROM sessions WHERE id = %s", (session_id,))
                        logger.info(f"Cleared session {session_id}")
                    else:
                        # Clear all data
                        cursor.execute("TRUNCATE TABLE memories, embeddings, sessions, context_cache, similarity_cache, embedding_cache RESTART IDENTITY CASCADE")
                        logger.info("Cleared all memory data")
                    
                    # Invalidate all caches
                    self.cache_manager.clear_all_caches()
                    
                    conn.commit()
                    return True
                    
        except Exception as e:
            raise MemoryError(f"Failed to clear memories: {e}", "CLEAR_ERROR", original_error=e)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get memory system statistics
        
        Returns:
            Dictionary with statistics
        """
        try:
            stats = {}
            
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Memory counts
                    cursor.execute("SELECT COUNT(*) FROM memories")
                    stats['total_memories'] = cursor.fetchone()[0]
                    
                    cursor.execute("SELECT COUNT(*) FROM sessions")
                    stats['total_sessions'] = cursor.fetchone()[0]
                    
                    cursor.execute("SELECT COUNT(*) FROM embeddings")
                    stats['total_embeddings'] = cursor.fetchone()[0]
                    
                    # Cache stats
                    cursor.execute("""
                        SELECT cache_type, COUNT(*) 
                        FROM cache_stats 
                        WHERE created_at > NOW() - INTERVAL '24 hours'
                        GROUP BY cache_type
                    """)
                    cache_stats = dict(cursor.fetchall())
                    stats['cache_stats_24h'] = cache_stats
                    
                    # Database stats
                    db_stats = self.db_manager.get_database_stats()
                    stats.update(db_stats)
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {}
    
    def cleanup(self) -> int:
        """
        Manual cleanup of expired cache entries
        
        Returns:
            Number of items cleaned up
        """
        try:
            return self.db_manager.cleanup_expired_cache()
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0
    
    def __enter__(self):
        """Context manager support"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup on context exit"""
        self.cleanup()
        self.db_manager.close()
    
    # Private helper methods
    
    def _count_tokens(self, text: str) -> int:
        """Simple token counting (can be replaced with proper tokenizer)"""
        # Rough estimate: ~4 characters per token
        return len(text) // 4
    
    def _generate_cache_key(self, query: str, session_id: str = None, limit: int = None) -> str:
        """Generate cache key for queries"""
        key_data = {
            'query': query,
            'session_id': session_id,
            'limit': limit or self.config.max_memories_per_query,
            'similarity_threshold': self.config.similarity_threshold
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _log_search_stats(self, query: str, result_count: int, execution_time: int, 
                          cache_hit: bool, session_id: str = None):
        """Log search performance statistics"""
        if not self.config.enable_query_logging:
            return
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    query_hash = hashlib.md5(query.encode()).hexdigest()
                    cursor.execute("""
                        INSERT INTO search_stats 
                        (session_id, query_type, query_hash, result_count, execution_time_ms, cache_hit)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (session_id, self.config.default_search_type, query_hash, 
                          result_count, execution_time, cache_hit))
                    conn.commit()
        except Exception as e:
            logger.warning(f"Failed to log search stats: {e}")


# Factory functions for convenience

def create_memory(database_url: str, **kwargs) -> Memory:
    """Factory function to create Memory instance"""
    return Memory(database_url=database_url, **kwargs)


def connect_memory(database_url: str, **kwargs) -> Memory:
    """Factory function to connect to existing memory database"""
    return Memory(database_url=database_url, **kwargs)
