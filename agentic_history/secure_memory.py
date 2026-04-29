"""
Secure Memory class with access control
Extends the base Memory class with comprehensive security features
"""

import logging
from typing import List, Optional, Dict, Any

from .memory import Memory
from .security import SecurityManager, AgentIdentity, Permission, require_permission
from .config import MemoryConfig
from .exceptions import PermissionError, AuthenticationError

logger = logging.getLogger(__name__)


class SecureMemory(Memory):
    """
    Secure Memory class with agent-based access control
    
    Extends the base Memory class to include:
    - Agent authentication
    - Permission-based access control
    - Audit trails
    - Row-level security
    """
    
    def __init__(self, 
                 database_url: str = None,
                 context_window: int = 4000,
                 similarity_threshold: float = 0.7,
                 config: MemoryConfig = None,
                 agent_id: str = None,
                 api_key: str = None,
                 **kwargs):
        """
        Initialize Secure Memory with authentication
        
        Args:
            database_url: PostgreSQL connection string
            context_window: Maximum tokens in context window
            similarity_threshold: Similarity threshold for semantic search
            config: Complete configuration object
            agent_id: Agent ID for authentication
            api_key: API key for authentication
            **kwargs: Additional configuration parameters
        """
        # Initialize base Memory class
        super().__init__(database_url, context_window, similarity_threshold, config, **kwargs)
        
        # Initialize security manager
        self._security_manager = SecurityManager(self.db_manager, self.config)
        
        # Authenticate agent if credentials provided
        self._current_agent = None
        if agent_id:
            self.authenticate(agent_id, api_key)
        
        logger.info("Secure Memory initialized")
    
    def authenticate(self, agent_id: str, api_key: str = None, token: str = None) -> AgentIdentity:
        """
        Authenticate an agent
        
        Args:
            agent_id: Unique agent identifier
            api_key: Optional API key
            token: Optional authentication token
            
        Returns:
            Agent identity object
        """
        self._current_agent = self._security_manager.authenticate_agent(agent_id, api_key, token)
        
        # Set database context for row-level security
        self._set_agent_context(self._current_agent.agent_id)
        
        logger.info(f"Agent {agent_id} authenticated and context set")
        return self._current_agent
    
    def _set_agent_context(self, agent_id: str):
        """Set agent context in database for row-level security"""
        try:
            with self.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT set_agent_context(%s)", (agent_id,))
                    conn.commit()
        except Exception as e:
            logger.error(f"Failed to set agent context: {e}")
    
    def _require_authentication(self):
        """Ensure agent is authenticated"""
        if not self._current_agent:
            raise AuthenticationError("Agent authentication required", operation="access")
    
    def _check_permission(self, permission: Permission, resource_id: str = None):
        """Check if current agent has permission"""
        if not self._current_agent:
            raise AuthenticationError("Agent authentication required", operation="access")
        
        if not self._security_manager.check_permission(
            self._current_agent.agent_id, permission, resource_id
        ):
            raise PermissionError(
                f"Agent {self._current_agent.agent_id} lacks {permission.value} permission",
                operation="access_denied",
                resource=resource_id
            )
    
    def check_permission(self, permission: str, resource_type: str, resource_id: str = None) -> bool:
        """
        Check if current agent has permission (public method for testing)
        
        Args:
            permission: Permission string ('read', 'write', etc.)
            resource_type: Type of resource ('session', 'memory', etc.)
            resource_id: Optional resource ID
            
        Returns:
            True if has permission, False otherwise
        """
        try:
            permission_enum = Permission(permission)
            return self._security_manager.check_permission(
                self._current_agent.agent_id, permission_enum, resource_id
            )
        except Exception:
            return False
    
    # Override Memory methods with security checks
    
    @require_permission(Permission.WRITE)
    def save(self, content: str, role: str, session_id: str = None) -> str:
        """
        Save a memory with security check
        
        Args:
            content: The content/memory to save
            role: Role ('user', 'assistant', 'system')
            session_id: Optional session ID
            
        Returns:
            Memory ID
        """
        self._require_authentication()
        
        # If creating new session, set agent ownership
        if not session_id:
            session_id = self.create_session().session_id
        
        # Call parent method with agent context
        memory_id = super().save(content, role, session_id)
        
        # Update memory with agent ownership
        try:
            with self.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE memories 
                        SET created_by_agent = %s 
                        WHERE id = %s
                    """, (self._current_agent.agent_id, memory_id))
                    conn.commit()
        except Exception as e:
            logger.warning(f"Failed to set memory ownership: {e}")
        
        return memory_id
    
    @require_permission(Permission.READ)
    def get(self, query: str, limit: int = 10, session_id: str = None) -> List[str]:
        """
        Get relevant memories with security check
        
        Args:
            query: Search query
            limit: Maximum number of memories to return
            session_id: Optional session ID
            
        Returns:
            List of memory contents
        """
        self._require_authentication()
        
        # Additional check for session-specific access
        if session_id:
            self._check_permission(Permission.READ, session_id)
        
        return super().get(query, limit, session_id)
    
    @require_permission(Permission.WRITE)
    def create_session(self, title: str = None):
        """
        Create a new session with agent ownership
        
        Args:
            title: Optional session title
            
        Returns:
            Session object
        """
        self._require_authentication()
        
        # Create session with agent ownership
        try:
            with self.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO sessions (title, agent_id, created_by_agent, metadata)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id, title, created_at, updated_at, metadata
                    """, (title, self._current_agent.agent_id, self._current_agent.agent_id, {}))
                    
                    session_data = cursor.fetchone()
                    conn.commit()
                    
                    from .session import Session
                    session = Session(
                        session_id=session_data[0],
                        title=session_data[1],
                        created_at=session_data[2],
                        updated_at=session_data[3],
                        metadata=session_data[4],
                        memory=self
                    )
                    
                    logger.info(f"Created secure session {session.session_id} for agent {self._current_agent.agent_id}")
                    return session
                    
        except Exception as e:
            raise PermissionError(f"Failed to create session: {e}", operation="create_session", original_error=e)
    
    @require_permission(Permission.READ)
    def get_session(self, session_id: str):
        """
        Get an existing session with security check
        
        Args:
            session_id: Session ID
            
        Returns:
            Session object
        """
        self._require_authentication()
        self._check_permission(Permission.READ, session_id)
        
        return super().get_session(session_id)
    
    @require_permission(Permission.READ)
    def search(self, query: str, **filters) -> List[Dict]:
        """
        Advanced search with security check
        
        Args:
            query: Search query
            **filters: Additional filters
            
        Returns:
            List of memory dictionaries
        """
        self._require_authentication()
        
        # Check resource-specific permissions if provided
        if 'session_id' in filters:
            self._check_permission(Permission.READ, filters['session_id'])
        
        return super().search(query, **filters)
    
    @require_permission(Permission.DELETE)
    def delete(self, memory_id: str) -> bool:
        """
        Delete a specific memory with security check
        
        Args:
            memory_id: Memory ID to delete
            
        Returns:
            True if deleted successfully
        """
        self._require_authentication()
        self._check_permission(Permission.DELETE, memory_id)
        
        return super().delete(memory_id)
    
    @require_permission(Permission.DELETE)
    def clear(self, session_id: str = None) -> bool:
        """
        Clear memories with security check
        
        Args:
            session_id: Optional session ID to clear
            
        Returns:
            True if cleared successfully
        """
        self._require_authentication()
        
        if session_id:
            self._check_permission(Permission.DELETE, session_id)
        else:
            # Clear all requires admin permission
            self._check_permission(Permission.ADMIN)
        
        return super().clear(session_id)
    
    # Security management methods
    
    def grant_permission(self, target_agent_id: str, permission: Permission, 
                        resource_id: str = None, expires_in_hours: int = None) -> bool:
        """
        Grant permission to another agent
        
        Args:
            target_agent_id: Agent to grant permission to
            permission: Permission to grant
            resource_id: Optional resource ID
            expires_in_hours: Optional expiration in hours
            
        Returns:
            True if granted successfully
        """
        self._require_authentication()
        
        from datetime import timedelta
        expires_in = timedelta(hours=expires_in_hours) if expires_in_hours else None
        
        return self._security_manager.grant_permission(
            self._current_agent.agent_id,
            target_agent_id,
            permission,
            resource_id,
            expires_in
        )
    
    def revoke_permission(self, target_agent_id: str, permission: Permission, 
                         resource_id: str = None) -> bool:
        """
        Revoke permission from another agent
        
        Args:
            target_agent_id: Agent to revoke permission from
            permission: Permission to revoke
            resource_id: Optional resource ID
            
        Returns:
            True if revoked successfully
        """
        self._require_authentication()
        
        return self._security_manager.revoke_permission(
            self._current_agent.agent_id,
            target_agent_id,
            permission,
            resource_id
        )
    
    def establish_control(self, controlled_agent_id: str) -> bool:
        """
        Establish control over another agent
        
        Args:
            controlled_agent_id: Agent to control
            
        Returns:
            True if control established successfully
        """
        self._require_authentication()
        
        return self._security_manager.establish_control_relationship(
            self._current_agent.agent_id,
            controlled_agent_id
        )
    
    def get_agent_info(self) -> Dict[str, Any]:
        """
        Get information about current agent
        
        Returns:
            Agent information dictionary
        """
        if not self._current_agent:
            return {"error": "No agent authenticated"}
        
        permissions = self._security_manager.get_agent_permissions(self._current_agent.agent_id)
        
        return {
            "agent_id": self._current_agent.agent_id,
            "agent_type": self._current_agent.agent_type,
            "name": self._current_agent.name,
            "metadata": self._current_agent.metadata,
            "permissions": permissions
        }
    
    def get_audit_log(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get audit log for current agent
        
        Args:
            limit: Maximum number of entries
            
        Returns:
            List of audit log entries
        """
        if not self._current_agent:
            return []
        
        try:
            with self.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT operation, resource_id, success, details, timestamp, execution_time_ms
                        FROM access_audit_log
                        WHERE agent_id = %s
                        ORDER BY timestamp DESC
                        LIMIT %s
                    """, (self._current_agent.agent_id, limit))
                    
                    entries = []
                    for row in cursor.fetchall():
                        entries.append({
                            "operation": row[0],
                            "resource_id": row[1],
                            "success": row[2],
                            "details": row[3],
                            "timestamp": row[4],
                            "execution_time_ms": row[5]
                        })
                    
                    return entries
                    
        except Exception as e:
            logger.error(f"Failed to get audit log: {e}")
            return []
    
    def __enter__(self):
        """Context manager support with authentication"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup on context exit"""
        # Clear agent context
        try:
            with self.db_manager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT clear_agent_context()")
                    conn.commit()
        except Exception as e:
            logger.error(f"Failed to clear agent context: {e}")
        
        # Call parent cleanup
        super().__exit__(exc_type, exc_val, exc_tb)


# Factory functions for secure memory

def create_secure_memory(database_url: str, agent_id: str, api_key: str = None, **kwargs) -> SecureMemory:
    """Factory function to create authenticated SecureMemory instance"""
    return SecureMemory(database_url=database_url, agent_id=agent_id, api_key=api_key, **kwargs)


def connect_secure_memory(database_url: str, agent_id: str, api_key: str = None, **kwargs) -> SecureMemory:
    """Factory function to connect to existing secure memory database"""
    return SecureMemory(database_url=database_url, agent_id=agent_id, api_key=api_key, **kwargs)
