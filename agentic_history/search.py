"""
Search engine for Agentic AI Context History
Handles semantic, keyword, and hybrid search with pgvector
"""

import hashlib
import logging
from datetime import datetime
import psycopg2
from psycopg2.extras import execute_values, Json
from typing import List, Dict, Any, Optional, Tuple
import numpy as np

from .config import MemoryConfig
from .exceptions import SearchError, EmbeddingError
from .database import DatabaseConnection
from .embeddings import EmbeddingService

logger = logging.getLogger(__name__)


class SearchEngine:
    """
    Advanced search engine with semantic, keyword, and hybrid capabilities
    
    Uses PostgreSQL + pgvector for vector similarity search and
    full-text search for keyword matching
    """
    
    def __init__(self, db_manager, config: MemoryConfig):
        """
        Initialize search engine
        
        Args:
            db_manager: Database manager instance
            config: Memory configuration
        """
        self.db_manager = db_manager
        self.config = config
        
        logger.info("Search engine initialized")
    
    def search(self, 
               query: str,
               limit: int = 10,
               session_id: str = None,
               search_type: str = 'semantic',
               role_filter: str = None,
               date_range: Tuple[datetime, datetime] = None) -> List[Dict[str, Any]]:
        """
        Perform search with specified parameters
        
        Args:
            query: Search query
            limit: Maximum number of results
            session_id: Optional session ID filter
            search_type: Type of search ('semantic', 'keyword', 'hybrid')
            role_filter: Optional role filter ('user', 'assistant', 'system')
            date_range: Optional date range filter
            
        Returns:
            List of memory dictionaries with metadata
        """
        if not query or not query.strip():
            raise SearchError("Query cannot be empty", query=query)
        
        if search_type not in ['semantic', 'keyword', 'hybrid']:
            raise SearchError(f"Invalid search type: {search_type}", search_type=search_type)
        
        try:
            if search_type == 'semantic':
                return self._semantic_search(query, limit, session_id, role_filter, date_range)
            elif search_type == 'keyword':
                return self._keyword_search(query, limit, session_id, role_filter, date_range)
            else:  # hybrid
                return self._hybrid_search(query, limit, session_id, role_filter, date_range)
                
        except Exception as e:
            raise SearchError(f"Search failed: {e}", query=query, search_type=search_type, original_error=e)
    
    def _semantic_search(self, query: str, limit: int, session_id: str = None,
                        role_filter: str = None, date_range: Tuple[datetime, datetime] = None) -> List[Dict[str, Any]]:
        """Perform semantic similarity search using pgvector"""
        try:
            # Generate query embedding
            embedding_service = EmbeddingService(self.config)
            embedding_service.set_database_manager(self.db_manager)
            query_embedding = embedding_service.generate_embedding(query)
            
            # Check cache first
            from .cache import generate_similarity_cache_key
            cache_key = generate_similarity_cache_key(query_embedding, self.config.similarity_threshold, limit)
            
            # This would be implemented in the search method
            cached_result = self._get_cached_similarity(cache_key)
            if cached_result:
                return self._fetch_memories_by_ids(cached_result['memory_ids'], cached_result['similarity_scores'])
            
            # Perform vector similarity search
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Build query with filters
                    base_query = """
                        SELECT 
                            m.id, m.session_id, m.role, m.content, m.token_count, 
                            m.created_at, m.metadata,
                            1 - (e.embedding <=> %s::vector) as similarity_score
                        FROM memories m
                        JOIN embeddings e ON m.id = e.memory_id
                        WHERE 1=1
                    """
                    # Use proper vector format without extra quotes
                    vector_str = f"[{','.join([str(float(x)) for x in query_embedding])}]"
                    params = [vector_str]
                    
                    # Debug: print the vector string
                    logger.debug(f"Query embedding vector string: {vector_str[:100]}...")
                    
                    # Add session filter
                    if session_id:
                        base_query += " AND m.session_id = %s"
                        params.append(session_id)
                    
                    # Add role filter
                    if role_filter:
                        base_query += " AND m.role = %s"
                        params.append(role_filter)
                    
                    # Add date range filter
                    if date_range:
                        base_query += " AND m.created_at BETWEEN %s AND %s"
                        params.extend(date_range)
                    
                    # Add similarity threshold and ordering
                    base_query += """
                        AND 1 - (e.embedding <=> %s) >= %s
                        ORDER BY similarity_score DESC
                        LIMIT %s
                    """
                    params.extend([query_embedding, self.config.similarity_threshold, limit])
                    
                    cursor.execute(base_query, params)
                    results = cursor.fetchall()
                    
                    memories = []
                    memory_ids = []
                    similarity_scores = []
                    
                    for row in results:
                        memory_data = {
                            'id': row[0],
                            'session_id': row[1],
                            'role': row[2],
                            'content': row[3],
                            'token_count': row[4],
                            'created_at': row[5],
                            'metadata': row[6],
                            'similarity_score': float(row[7]),
                            'search_type': 'semantic'
                        }
                        memories.append(memory_data)
                        memory_ids.append(row[0])
                        similarity_scores.append(float(row[7]))
                    
                    # Cache results
                    if memory_ids:
                        self._cache_similarity_results(cache_key, memory_ids, similarity_scores)
                    
                    logger.debug(f"Semantic search returned {len(memories)} results")
                    return memories
                    
        except EmbeddingError:
            raise
        except Exception as e:
            raise SearchError(f"Semantic search failed: {e}", original_error=e)
    
    def _keyword_search(self, query: str, limit: int, session_id: str = None,
                       role_filter: str = None, date_range: Tuple[datetime, datetime] = None) -> List[Dict[str, Any]]:
        """Perform keyword search using PostgreSQL full-text search"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Build full-text search query
                    base_query = """
                        SELECT 
                            id, session_id, role, content, token_count, created_at, metadata,
                            ts_rank(to_tsvector('english', content), plainto_tsquery('english', %s)) as keyword_score
                        FROM memories
                        WHERE to_tsvector('english', content) @@ plainto_tsquery('english', %s)
                    """
                    params = [query, query]
                    
                    # Add session filter
                    if session_id:
                        base_query += " AND session_id = %s"
                        params.append(session_id)
                    
                    # Add role filter
                    if role_filter:
                        base_query += " AND role = %s"
                        params.append(role_filter)
                    
                    # Add date range filter
                    if date_range:
                        base_query += " AND created_at BETWEEN %s AND %s"
                        params.extend(date_range)
                    
                    # Add ordering and limit
                    base_query += """
                        ORDER BY keyword_score DESC, created_at DESC
                        LIMIT %s
                    """
                    params.append(limit)
                    
                    cursor.execute(base_query, params)
                    results = cursor.fetchall()
                    
                    memories = []
                    for row in results:
                        memory_data = {
                            'id': row[0],
                            'session_id': row[1],
                            'role': row[2],
                            'content': row[3],
                            'token_count': row[4],
                            'created_at': row[5],
                            'metadata': row[6],
                            'keyword_score': float(row[7]),
                            'search_type': 'keyword'
                        }
                        memories.append(memory_data)
                    
                    logger.debug(f"Keyword search returned {len(memories)} results")
                    return memories
                    
        except Exception as e:
            raise SearchError(f"Keyword search failed: {e}", original_error=e)
    
    def _hybrid_search(self, query: str, limit: int, session_id: str = None,
                      role_filter: str = None, date_range: Tuple[datetime, datetime] = None) -> List[Dict[str, Any]]:
        """Perform hybrid search combining semantic and keyword results"""
        try:
            # Get semantic results (70% weight)
            semantic_results = self._semantic_search(
                query, limit * 2, session_id, role_filter, date_range
            )
            
            # Get keyword results (30% weight)
            keyword_results = self._keyword_search(
                query, limit * 2, session_id, role_filter, date_range
            )
            
            # Combine and deduplicate results
            combined_results = self._combine_search_results(semantic_results, keyword_results)
            
            # Sort by combined score and limit
            combined_results.sort(key=lambda x: x['combined_score'], reverse=True)
            
            return combined_results[:limit]
            
        except Exception as e:
            raise SearchError(f"Hybrid search failed: {e}", original_error=e)
    
    def _combine_search_results(self, semantic_results: List[Dict], 
                              keyword_results: List[Dict]) -> List[Dict]:
        """Combine semantic and keyword search results"""
        combined = {}
        
        # Add semantic results (70% weight)
        for result in semantic_results:
            memory_id = result['id']
            combined[memory_id] = result.copy()
            combined[memory_id]['combined_score'] = result['similarity_score'] * 0.7
        
        # Add or update with keyword results (30% weight)
        for result in keyword_results:
            memory_id = result['id']
            keyword_score = result['keyword_score'] * 0.3
            
            if memory_id in combined:
                # Combine scores
                combined[memory_id]['combined_score'] += keyword_score
                combined[memory_id]['keyword_score'] = result['keyword_score']
            else:
                # Add new result
                combined[memory_id] = result.copy()
                combined[memory_id]['combined_score'] = keyword_score
        
        return list(combined.values())
    
    def _fetch_memories_by_ids(self, memory_ids: List[str], 
                              similarity_scores: List[float] = None) -> List[Dict[str, Any]]:
        """Fetch memories by their IDs with scores"""
        if not memory_ids:
            return []
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Build query for multiple IDs
                    placeholders = ','.join(['%s'] * len(memory_ids))
                    query = f"""
                        SELECT id, session_id, role, content, token_count, created_at, metadata
                        FROM memories
                        WHERE id IN ({placeholders})
                        ORDER BY id
                    """
                    
                    cursor.execute(query, memory_ids)
                    results = cursor.fetchall()
                    
                    memories = []
                    for i, row in enumerate(results):
                        memory_data = {
                            'id': row[0],
                            'session_id': row[1],
                            'role': row[2],
                            'content': row[3],
                            'token_count': row[4],
                            'created_at': row[5],
                            'metadata': row[6],
                            'search_type': 'semantic'
                        }
                        
                        # Add similarity score if provided
                        if similarity_scores and i < len(similarity_scores):
                            memory_data['similarity_score'] = similarity_scores[i]
                        
                        memories.append(memory_data)
                    
                    return memories
                    
        except Exception as e:
            logger.error(f"Failed to fetch memories by IDs: {e}")
            return []
    
    def _get_cached_similarity(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached similarity search results"""
        # This would use the cache manager
        # For now, return None to disable caching in this method
        return None
    
    def _cache_similarity_results(self, cache_key: str, memory_ids: List[str], 
                                similarity_scores: List[float]):
        """Cache similarity search results"""
        # This would use the cache manager
        # For now, just log
        logger.debug(f"Would cache similarity results for key: {cache_key[:16]}...")
    
    def get_search_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """
        Get search suggestions based on partial query
        
        Args:
            partial_query: Partial search query
            limit: Maximum number of suggestions
            
        Returns:
            List of suggested queries
        """
        if not partial_query or len(partial_query) < 2:
            return []
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Simple suggestion based on frequent terms
                    cursor.execute("""
                        SELECT DISTINCT 
                            word,
                            COUNT(*) as frequency
                        FROM (
                            SELECT regexp_split_to_table(lower(content), '\\s+') as word
                            FROM memories
                            WHERE content ILIKE %s
                        ) words
                        WHERE length(word) > 2 AND word ILIKE %s
                        GROUP BY word
                        ORDER BY frequency DESC
                        LIMIT %s
                    """, (f"%{partial_query}%", f"%{partial_query}%", limit))
                    
                    results = cursor.fetchall()
                    return [row[0] for row in results]
                    
        except Exception as e:
            logger.warning(f"Failed to get search suggestions: {e}")
            return []
    
    def get_search_stats(self) -> Dict[str, Any]:
        """
        Get search performance statistics
        
        Returns:
            Dictionary with search statistics
        """
        stats = {}
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Recent search stats
                    cursor.execute("""
                        SELECT 
                            query_type,
                            COUNT(*) as total_searches,
                            AVG(result_count) as avg_results,
                            AVG(execution_time_ms) as avg_time_ms,
                            COUNT(CASE WHEN cache_hit THEN 1 END) as cache_hits
                        FROM search_stats
                        WHERE created_at > NOW() - INTERVAL '24 hours'
                        GROUP BY query_type
                    """)
                    
                    recent_stats = cursor.fetchall()
                    stats['recent_24h'] = [
                        {
                            'query_type': row[0],
                            'total_searches': row[1],
                            'average_results': float(row[2]) if row[2] else 0,
                            'average_time_ms': float(row[3]) if row[3] else 0,
                            'cache_hits': row[4]
                        }
                        for row in recent_stats
                    ]
                    
                    # Total search count
                    cursor.execute("SELECT COUNT(*) FROM search_stats")
                    stats['total_searches'] = cursor.fetchone()[0]
                    
        except Exception as e:
            logger.error(f"Failed to get search stats: {e}")
        
        return stats
