"""
Session management for Agentic AI Context History
Handles conversation sessions and context retrieval
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from .exceptions import SessionNotFoundError, MemoryError

logger = logging.getLogger(__name__)


class Session:
    """
    Session/conversation management
    
    Represents a conversation session with methods to add messages
    and retrieve context within that session
    """
    
    def __init__(self, 
                 session_id: str,
                 title: str = None,
                 created_at: datetime = None,
                 updated_at: datetime = None,
                 metadata: Dict[str, Any] = None,
                 memory=None):
        """
        Initialize session
        
        Args:
            session_id: Unique session identifier
            title: Optional session title
            created_at: Session creation timestamp
            updated_at: Last update timestamp
            metadata: Additional session metadata
            memory: Memory instance for database operations
        """
        self.session_id = session_id
        self.title = title
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.metadata = metadata or {}
        self.memory = memory
    
    def add(self, role: str, content: str) -> str:
        """
        Add a message to this session
        
        Args:
            role: Message role ('user', 'assistant', 'system')
            content: Message content
            
        Returns:
            Memory ID
        """
        if not self.memory:
            raise MemoryError("Session not connected to Memory instance")
        
        memory_id = self.memory.save(content, role, self.session_id)
        self.updated_at = datetime.now()
        logger.debug(f"Added message to session {self.session_id}")
        
        return memory_id
    
    def get_context(self, query: str = None, limit: int = 10) -> str:
        """
        Get formatted context for this session
        
        Args:
            query: Optional query to find relevant context
            limit: Maximum number of messages to include
            
        Returns:
            Formatted context string
        """
        if not self.memory:
            raise MemoryError("Session not connected to Memory instance")
        
        if query:
            # Get relevant memories based on query
            memories = self.memory.get(query, limit, self.session_id)
        else:
            # Get recent memories from this session
            memories = self._get_recent_memories(limit)
        
        # Format context
        context_parts = []
        for memory_content in memories:
            context_parts.append(f"- {memory_content}")
        
        return "\n".join(context_parts) if context_parts else ""
    
    def get_messages(self, limit: int = None) -> List[Dict]:
        """
        Get all messages in this session
        
        Args:
            limit: Optional limit on number of messages
            
        Returns:
            List of message dictionaries
        """
        if not self.memory:
            raise MemoryError("Session not connected to Memory instance")
        
        try:
            with self.memory.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    query = """
                        SELECT id, role, content, token_count, created_at, metadata
                        FROM memories
                        WHERE session_id = %s
                        ORDER BY created_at ASC
                    """
                    params = [self.session_id]
                    
                    if limit:
                        query += " LIMIT %s"
                        params.append(limit)
                    
                    cursor.execute(query, params)
                    rows = cursor.fetchall()
                    
                    messages = []
                    for row in rows:
                        messages.append({
                            'id': row[0],
                            'role': row[1],
                            'content': row[2],
                            'token_count': row[3],
                            'created_at': row[4],
                            'metadata': row[5]
                        })
                    
                    return messages
                    
        except Exception as e:
            raise MemoryError(f"Failed to get session messages: {e}", "GET_MESSAGES_ERROR", original_error=e)
    
    def get_title(self) -> str:
        """
        Get or generate session title
        
        Returns:
            Session title
        """
        if self.title:
            return self.title
        
        # Generate title from first user message
        try:
            messages = self.get_messages(limit=1)
            for message in messages:
                if message['role'] == 'user':
                    # Use first 50 characters of first user message
                    title = message['content'][:50]
                    if len(message['content']) > 50:
                        title += "..."
                    return title
            
            # Fallback to session ID
            return f"Session {self.session_id[:8]}"
            
        except Exception:
            return f"Session {self.session_id[:8]}"
    
    def update_title(self, title: str):
        """
        Update session title
        
        Args:
            title: New session title
        """
        try:
            with self.memory.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE sessions 
                        SET title = %s, updated_at = NOW()
                        WHERE id = %s
                    """, (title, self.session_id))
                    
                    self.title = title
                    self.updated_at = datetime.now()
                    conn.commit()
                    logger.info(f"Updated session title: {title}")
                    
        except Exception as e:
            raise MemoryError(f"Failed to update session title: {e}", "UPDATE_TITLE_ERROR", original_error=e)
    
    def delete(self) -> bool:
        """
        Delete this session and all its memories
        
        Returns:
            True if deleted successfully
        """
        if not self.memory:
            raise MemoryError("Session not connected to Memory instance")
        
        try:
            with self.memory.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Delete memories (cascades to embeddings)
                    cursor.execute("DELETE FROM memories WHERE session_id = %s", (self.session_id,))
                    
                    # Delete session
                    cursor.execute("DELETE FROM sessions WHERE id = %s", (self.session_id,))
                    
                    # Invalidate caches
                    self.memory.cache_manager.invalidate_session_cache(self.session_id)
                    
                    deleted = cursor.rowcount > 0
                    conn.commit()
                    
                    if deleted:
                        logger.info(f"Deleted session {self.session_id}")
                    
                    return deleted
                    
        except Exception as e:
            raise MemoryError(f"Failed to delete session: {e}", "DELETE_SESSION_ERROR", original_error=e)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get session statistics
        
        Returns:
            Dictionary with session statistics
        """
        try:
            with self.memory.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Memory count
                    cursor.execute("SELECT COUNT(*) FROM memories WHERE session_id = %s", (self.session_id,))
                    memory_count = cursor.fetchone()[0]
                    
                    # Token count
                    cursor.execute("SELECT COALESCE(SUM(token_count), 0) FROM memories WHERE session_id = %s", (self.session_id,))
                    token_count = cursor.fetchone()[0]
                    
                    # Last activity
                    cursor.execute("SELECT MAX(created_at) FROM memories WHERE session_id = %s", (self.session_id,))
                    last_activity = cursor.fetchone()[0]
                    
                    # Role distribution
                    cursor.execute("""
                        SELECT role, COUNT(*) 
                        FROM memories 
                        WHERE session_id = %s 
                        GROUP BY role
                    """, (self.session_id,))
                    role_distribution = dict(cursor.fetchall())
                    
                    return {
                        'session_id': self.session_id,
                        'title': self.title,
                        'memory_count': memory_count,
                        'token_count': token_count,
                        'created_at': self.created_at,
                        'updated_at': self.updated_at,
                        'last_activity': last_activity,
                        'role_distribution': role_distribution
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get session stats: {e}")
            return {}
    
    def export(self, format: str = 'json') -> str:
        """
        Export session data
        
        Args:
            format: Export format ('json', 'txt', 'csv')
            
        Returns:
            Exported data as string
        """
        messages = self.get_messages()
        
        if format.lower() == 'json':
            import json
            export_data = {
                'session_id': self.session_id,
                'title': self.title,
                'created_at': self.created_at.isoformat(),
                'updated_at': self.updated_at.isoformat(),
                'metadata': self.metadata,
                'messages': messages
            }
            return json.dumps(export_data, indent=2)
        
        elif format.lower() == 'txt':
            lines = [
                f"Session: {self.title or self.session_id}",
                f"Created: {self.created_at}",
                f"Updated: {self.updated_at}",
                "",
                "Messages:",
                "-" * 50
            ]
            
            for message in messages:
                lines.append(f"[{message['role'].upper()}] {message['created_at']}")
                lines.append(message['content'])
                lines.append("")
            
            return "\n".join(lines)
        
        elif format.lower() == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Header
            writer.writerow(['id', 'role', 'content', 'token_count', 'created_at'])
            
            # Messages
            for message in messages:
                writer.writerow([
                    message['id'],
                    message['role'],
                    message['content'],
                    message['token_count'],
                    message['created_at']
                ])
            
            return output.getvalue()
        
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def _get_recent_memories(self, limit: int = 10) -> List[str]:
        """Get recent memories from this session"""
        try:
            with self.memory.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT content 
                        FROM memories 
                        WHERE session_id = %s 
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (self.session_id, limit))
                    
                    rows = cursor.fetchall()
                    return [row[0] for row in rows]
                    
        except Exception as e:
            logger.error(f"Failed to get recent memories: {e}")
            return []
    
    def __str__(self) -> str:
        """String representation of session"""
        title = self.title or self.get_title()
        return f"Session(id={self.session_id[:8]}..., title='{title}', memories={len(self.get_messages())})"
    
    def __repr__(self) -> str:
        """Detailed string representation"""
        return f"Session(session_id='{self.session_id}', title='{self.title}', created_at='{self.created_at}')"
