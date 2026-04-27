"""
Cache management for Agentic AI Context History
PostgreSQL-native caching for context windows and search results
"""

import hashlib
import json
import logging
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta

from .config import MemoryConfig
from .exceptions import CacheError
from .database import DatabaseConnection

logger = logging.getLogger(__name__)


class CacheManager:
    """
    PostgreSQL-native cache management
    
    Handles caching of context windows, similarity search results,
    and embeddings using PostgreSQL tables
    """
    
    def __init__(self, db_manager, config: MemoryConfig):
        """
        Initialize cache manager
        
        Args:
            db_manager: Database manager instance
            config: Memory configuration
        """
        self.db_manager = db_manager
        self.config = config
        
        logger.info("Cache manager initialized")
    
    def get_cached_context(self, cache_key: str) -> Optional[List[str]]:
        """
        Get cached context window
        
        Args:
            cache_key: Cache key for context
            
        Returns:
            Cached context or None if not found/expired
        """
        if not self.config.cache_enabled:
            return None
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT context_window, memory_ids, token_count
                        FROM context_cache
                        WHERE cache_key = %s AND expires_at > NOW()
                    """, (cache_key,))
                    
                    result = cursor.fetchone()
                    if result:
                        # Record cache hit
                        self._record_cache_hit('context_cache', cache_key)
                        
                        # Update access tracking
                        cursor.execute("""
                            UPDATE context_cache 
                            SET hit_count = hit_count + 1, last_accessed = NOW()
                            WHERE cache_key = %s
                        """, (cache_key,))
                        
                        conn.commit()
                        
                        context_window = result[0]
                        if isinstance(context_window, str):
                            # Parse JSON if stored as string
                            context_window = json.loads(context_window)
                        
                        logger.debug(f"Cache hit for context: {cache_key[:16]}...")
                        return context_window
                    
                    return None
                    
        except Exception as e:
            logger.warning(f"Failed to get cached context: {e}")
            return None
    
    def cache_context(self, cache_key: str, context: List[str], 
                     memory_ids: List[str] = None, token_count: int = None):
        """
        Cache context window
        
        Args:
            cache_key: Cache key
            context: Context window content
            memory_ids: List of memory IDs in context
            token_count: Total token count
        """
        if not self.config.cache_enabled:
            return
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    expires_at = datetime.now() + timedelta(seconds=self.config.context_cache_ttl)
                    
                    # Calculate token count if not provided
                    if token_count is None:
                        token_count = sum(len(text) // 4 for text in context)  # Rough estimate
                    
                    cursor.execute("""
                        INSERT INTO context_cache 
                        (cache_key, session_id, query_hash, context_window, memory_ids, 
                         token_count, similarity_threshold, created_at, expires_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW(), %s)
                        ON CONFLICT (cache_key) 
                        DO UPDATE SET 
                            context_window = EXCLUDED.context_window,
                            memory_ids = EXCLUDED.memory_ids,
                            token_count = EXCLUDED.token_count,
                            expires_at = EXCLUDED.expires_at,
                            hit_count = 0
                    """, (
                        cache_key,
                        'global',  # Can be enhanced to track per-session
                        cache_key,  # Use cache_key as query_hash for simplicity
                        json.dumps(context),
                        memory_ids or [],
                        token_count,
                        self.config.similarity_threshold,
                        expires_at
                    ))
                    
                    conn.commit()
                    logger.debug(f"Cached context: {cache_key[:16]}...")
                    
        except Exception as e:
            logger.warning(f"Failed to cache context: {e}")
    
    def get_cached_similarity(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Get cached similarity search results
        
        Args:
            cache_key: Cache key for similarity search
            
        Returns:
            Cached similarity results or None
        """
        if not self.config.cache_enabled:
            return None
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT result_memory_ids, similarity_scores
                        FROM similarity_cache
                        WHERE cache_key = %s AND expires_at > NOW()
                    """, (cache_key,))
                    
                    result = cursor.fetchone()
                    if result:
                        # Record cache hit
                        self._record_cache_hit('similarity_cache', cache_key)
                        
                        # Update hit count
                        cursor.execute("""
                            UPDATE similarity_cache 
                            SET hit_count = hit_count + 1
                            WHERE cache_key = %s
                        """, (cache_key,))
                        
                        conn.commit()
                        
                        memory_ids, scores = result
                        logger.debug(f"Cache hit for similarity: {cache_key[:16]}...")
                        
                        return {
                            'memory_ids': memory_ids,
                            'similarity_scores': scores
                        }
                    
                    return None
                    
        except Exception as e:
            logger.warning(f"Failed to get cached similarity: {e}")
            return None
    
    def cache_similarity_results(self, cache_key: str, memory_ids: List[str], 
                              similarity_scores: List[float]):
        """
        Cache similarity search results
        
        Args:
            cache_key: Cache key
            memory_ids: List of memory IDs
            similarity_scores: Corresponding similarity scores
        """
        if not self.config.cache_enabled:
            return
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    expires_at = datetime.now() + timedelta(seconds=self.config.similarity_cache_ttl)
                    
                    cursor.execute("""
                        INSERT INTO similarity_cache 
                        (cache_key, similarity_threshold, result_memory_ids, 
                         similarity_scores, created_at, expires_at)
                        VALUES (%s, %s, %s, %s, NOW(), %s)
                        ON CONFLICT (cache_key) 
                        DO UPDATE SET 
                            result_memory_ids = EXCLUDED.result_memory_ids,
                            similarity_scores = EXCLUDED.similarity_scores,
                            expires_at = EXCLUDED.expires_at,
                            hit_count = 0
                    """, (
                        cache_key,
                        self.config.similarity_threshold,
                        memory_ids,
                        similarity_scores,
                        expires_at
                    ))
                    
                    conn.commit()
                    logger.debug(f"Cached similarity results: {cache_key[:16]}...")
                    
        except Exception as e:
            logger.warning(f"Failed to cache similarity results: {e}")
    
    def invalidate_session_cache(self, session_id: str):
        """
        Invalidate all cache entries for a session
        
        Args:
            session_id: Session ID to invalidate
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Invalidate context cache for session
                    cursor.execute("""
                        DELETE FROM context_cache WHERE session_id = %s
                    """, (session_id,))
                    
                    context_deleted = cursor.rowcount
                    
                    # Note: Similarity cache is global, so we don't invalidate it here
                    # In a more sophisticated implementation, we could track which
                    # similarity searches include this session
                    
                    conn.commit()
                    
                    if context_deleted > 0:
                        logger.info(f"Invalidated {context_deleted} context cache entries for session {session_id}")
                    
        except Exception as e:
            logger.warning(f"Failed to invalidate session cache: {e}")
    
    def clear_all_caches(self):
        """Clear all cache entries"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Clear all cache tables
                    cursor.execute("TRUNCATE TABLE context_cache, similarity_cache RESTART IDENTITY")
                    
                    conn.commit()
                    logger.info("Cleared all cache entries")
                    
        except Exception as e:
            logger.warning(f"Failed to clear caches: {e}")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache performance statistics
        
        Returns:
            Dictionary with cache statistics
        """
        stats = {}
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Context cache stats
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_entries,
                            COUNT(CASE WHEN expires_at > NOW() THEN 1 END) as active_entries,
                            SUM(hit_count) as total_hits,
                            AVG(hit_count) as avg_hits
                        FROM context_cache
                    """)
                    context_stats = cursor.fetchone()
                    
                    stats['context_cache'] = {
                        'total_entries': context_stats[0] or 0,
                        'active_entries': context_stats[1] or 0,
                        'total_hits': context_stats[2] or 0,
                        'average_hits': float(context_stats[3]) if context_stats[3] else 0
                    }
                    
                    # Similarity cache stats
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_entries,
                            COUNT(CASE WHEN expires_at > NOW() THEN 1 END) as active_entries,
                            SUM(hit_count) as total_hits,
                            AVG(hit_count) as avg_hits
                        FROM similarity_cache
                    """)
                    similarity_stats = cursor.fetchone()
                    
                    stats['similarity_cache'] = {
                        'total_entries': similarity_stats[0] or 0,
                        'active_entries': similarity_stats[1] or 0,
                        'total_hits': similarity_stats[2] or 0,
                        'average_hits': float(similarity_stats[3]) if similarity_stats[3] else 0
                    }
                    
                    # Recent cache operations
                    cursor.execute("""
                        SELECT cache_type, operation, COUNT(*) as count
                        FROM cache_stats
                        WHERE created_at > NOW() - INTERVAL '24 hours'
                        GROUP BY cache_type, operation
                        ORDER BY count DESC
                    """)
                    recent_ops = cursor.fetchall()
                    
                    stats['recent_operations_24h'] = [
                        {
                            'cache_type': row[0],
                            'operation': row[1],
                            'count': row[2]
                        }
                        for row in recent_ops
                    ]
                    
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
        
        return stats
    
    def cleanup_expired_entries(self) -> int:
        """
        Clean up expired cache entries
        
        Returns:
            Number of entries cleaned up
        """
        try:
            return self.db_manager.cleanup_expired_cache()
        except Exception as e:
            logger.error(f"Cache cleanup failed: {e}")
            return 0
    
    def optimize_cache(self):
        """Optimize cache performance"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Update table statistics
                    cursor.execute("ANALYZE context_cache")
                    cursor.execute("ANALYZE similarity_cache")
                    
                    # Reindex if needed (PostgreSQL handles this automatically)
                    
                    conn.commit()
                    logger.info("Cache optimization completed")
                    
        except Exception as e:
            logger.warning(f"Cache optimization failed: {e}")
    
    # Private methods
    
    def _record_cache_hit(self, cache_table: str, cache_key: str):
        """Record cache hit for statistics"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Use database function for consistent tracking
                    cursor.execute("SELECT record_cache_hit(%s, %s)", (cache_table, cache_key))
                    conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record cache hit: {e}")
    
    def _generate_cache_key(self, data: Dict[str, Any]) -> str:
        """Generate cache key from data"""
        # Sort keys for consistent hashing
        sorted_data = json.dumps(data, sort_keys=True)
        return hashlib.md5(sorted_data.encode()).hexdigest()


# Utility functions for cache key generation

def generate_context_cache_key(query: str, session_id: str = None, 
                             limit: int = 10, similarity_threshold: float = 0.7) -> str:
    """Generate cache key for context queries"""
    data = {
        'query': query,
        'session_id': session_id,
        'limit': limit,
        'similarity_threshold': similarity_threshold,
        'type': 'context'
    }
    return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()


def generate_similarity_cache_key(query_embedding: List[float], 
                                similarity_threshold: float = 0.7,
                                limit: int = 10) -> str:
    """Generate cache key for similarity searches"""
    # Convert embedding to string for hashing
    embedding_str = json.dumps(query_embedding)
    data = {
        'embedding': embedding_str,
        'similarity_threshold': similarity_threshold,
        'limit': limit,
        'type': 'similarity'
    }
    return hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
