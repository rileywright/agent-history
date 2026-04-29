"""
Security and access control for Agentic AI Context History
Implements agent-based access control with permissions and audit trails
"""

import hashlib
import hmac
import json
import logging
import secrets
from typing import Optional, Dict, Any, List, Set
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from .config import MemoryConfig
from .exceptions import PermissionError, ValidationError
from .database import DatabaseConnection

logger = logging.getLogger(__name__)


class Permission(Enum):
    """Permission types for access control"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"
    GRANT = "grant"


@dataclass
class AgentIdentity:
    """Agent identity information"""
    agent_id: str
    agent_type: str  # 'primary', 'controller', 'controlled'
    name: Optional[str] = None
    metadata: Dict[str, Any] = None


@dataclass
class AccessPolicy:
    """Access policy for agents"""
    agent_id: str
    permissions: Set[Permission]
    granted_by: str
    granted_at: datetime
    resource_id: Optional[str] = None  # None means global access
    expires_at: Optional[datetime] = None
    conditions: Dict[str, Any] = None


class SecurityManager:
    """
    Security manager for agent-based access control
    
    Ensures that only authorized agents can access memory data
    with proper audit trails and permission enforcement
    """
    
    def __init__(self, db_manager, config: MemoryConfig):
        """
        Initialize security manager
        
        Args:
            db_manager: Database manager instance
            config: Memory configuration
        """
        self.db_manager = db_manager
        self.config = config
        self._current_agent = None
        
        logger.info("Security manager initialized")
    
    def authenticate_agent(self, agent_id: str, api_key: str = None, 
                          token: str = None) -> AgentIdentity:
        """
        Authenticate an agent and return its identity
        
        Args:
            agent_id: Unique agent identifier
            api_key: Optional API key for authentication
            token: Optional authentication token
            
        Returns:
            Agent identity object
            
        Raises:
            PermissionError: If authentication fails
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Check if agent exists
                    cursor.execute("""
                        SELECT agent_id, agent_type, name, metadata, api_key_hash, is_active
                        FROM agents
                        WHERE agent_id = %s
                    """, (agent_id,))
                    
                    result = cursor.fetchone()
                    if not result:
                        # Auto-register new agent (can be disabled for stricter security)
                        if self.config.get('auto_register_agents', True):
                            return self._register_agent(agent_id, api_key, token)
                        else:
                            raise PermissionError(f"Agent {agent_id} not found", operation="authenticate")
                    
                    agent_data = result
                    if not agent_data[5]:  # is_active
                        raise PermissionError(f"Agent {agent_id} is inactive", operation="authenticate")
                    
                    # Verify authentication
                    stored_api_key_hash = agent_data[4]
                    if stored_api_key_hash:
                        if not api_key:
                            raise PermissionError("API key required", operation="authenticate")
                        
                        if not self._verify_api_key(api_key, stored_api_key_hash):
                            raise PermissionError("Invalid API key", operation="authenticate")
                    
                    # Create agent identity
                    metadata = agent_data[3] if agent_data[3] else {}
                    # If metadata is a string, parse it as JSON
                    if isinstance(metadata, str):
                        metadata = json.loads(metadata)
                    
                    identity = AgentIdentity(
                        agent_id=agent_data[0],
                        agent_type=agent_data[1],
                        name=agent_data[2],
                        metadata=metadata
                    )
                    
                    # Set current agent for this session
                    self._current_agent = identity
                    
                    # Log authentication
                    self._log_security_event("agent_authenticated", {
                        "agent_id": agent_id,
                        "agent_type": identity.agent_type,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    logger.info(f"Agent {agent_id} authenticated successfully")
                    return identity
                    
        except PermissionError:
            raise
        except Exception as e:
            raise PermissionError(f"Authentication failed: {e}", operation="authenticate", original_error=e)
    
    def _register_agent(self, agent_id: str, api_key: str = None, 
                        token: str = None) -> AgentIdentity:
        """Register a new agent"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Generate API key if not provided
                    if not api_key:
                        api_key = secrets.token_urlsafe(32)
                    
                    api_key_hash = self._hash_api_key(api_key)
                    
                    # Register agent
                    cursor.execute("""
                        INSERT INTO agents (agent_id, agent_type, name, metadata, api_key_hash, created_at)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                        RETURNING agent_id, agent_type, name, metadata
                    """, (agent_id, 'primary', f"Agent {agent_id}", '{}', api_key_hash))
                    
                    result = cursor.fetchone()
                    conn.commit()
                    
                    metadata = result[3] if result[3] else {}
                    # If metadata is a string, parse it as JSON
                    if isinstance(metadata, str):
                        metadata = json.loads(metadata)
                    
                    identity = AgentIdentity(
                        agent_id=result[0],
                        agent_type=result[1],
                        name=result[2],
                        metadata=metadata
                    )
                    
                    self._current_agent = identity
                    
                    logger.info(f"Auto-registered new agent: {agent_id}")
                    return identity
                    
        except Exception as e:
            raise PermissionError(f"Agent registration failed: {e}", operation="register", original_error=e)
    
    def check_permission(self, agent_id: str, permission: Permission, 
                        resource_id: str = None) -> bool:
        """
        Check if an agent has a specific permission
        
        Args:
            agent_id: Agent ID to check
            permission: Permission required
            resource_id: Optional resource ID (session, memory, etc.)
            
        Returns:
            True if permission granted, False otherwise
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Check direct permissions
                    cursor.execute("""
                        SELECT COUNT(*) FROM access_policies
                        WHERE agent_id = %s
                        AND %s = ANY(permissions)
                        AND (resource_id IS NULL OR resource_id = %s)
                        AND (expires_at IS NULL OR expires_at > NOW())
                        AND is_active = true
                    """, (agent_id, permission.value, resource_id))
                    
                    direct_permission = cursor.fetchone()[0] > 0
                    
                    if direct_permission:
                        return True
                    
                    # Check inherited permissions (for controller agents)
                    cursor.execute("""
                        SELECT COUNT(*) FROM agent_relationships ar
                        JOIN access_policies ap ON ar.controller_agent_id = ap.agent_id
                        WHERE ar.controlled_agent_id = %s
                        AND %s = ANY(ap.permissions)
                        AND (ap.resource_id IS NULL OR ap.resource_id = %s)
                        AND (ap.expires_at IS NULL OR ap.expires_at > NOW())
                        AND ar.is_active = true
                        AND ap.is_active = true
                    """, (agent_id, permission.value, resource_id))
                    
                    inherited_permission = cursor.fetchone()[0] > 0
                    
                    return inherited_permission
                    
        except Exception as e:
            logger.error(f"Permission check failed: {e}")
            return False
    
    def grant_permission(self, granting_agent_id: str, target_agent_id: str,
                       permission: Permission, resource_id: str = None,
                       expires_in: timedelta = None) -> bool:
        """
        Grant permission to an agent
        
        Args:
            granting_agent_id: Agent granting the permission
            target_agent_id: Agent receiving the permission
            permission: Permission to grant
            resource_id: Optional resource ID
            expires_in: Optional expiration time
            
        Returns:
            True if permission granted successfully
        """
        # Check if granting agent has GRANT permission
        if not self.check_permission(granting_agent_id, Permission.GRANT, resource_id):
            raise PermissionError(f"Agent {granting_agent_id} lacks GRANT permission", 
                                operation="grant_permission")
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    expires_at = datetime.now() + expires_in if expires_in else None
                    
                    cursor.execute("""
                        INSERT INTO access_policies 
                        (agent_id, permissions, resource_id, granted_by, granted_at, expires_at)
                        VALUES (%s, %s, %s, %s, NOW(), %s)
                        ON CONFLICT (agent_id, resource_id) 
                        DO UPDATE SET 
                            permissions = access_policies.permissions || EXCLUDED.permissions,
                            granted_by = EXCLUDED.granted_by,
                            granted_at = EXCLUDED.granted_at,
                            expires_at = EXCLUDED.expires_at
                    """, (target_agent_id, [permission.value], resource_id, 
                          granting_agent_id, expires_at))
                    
                    conn.commit()
                    
                    # Log permission grant
                    self._log_security_event("permission_granted", {
                        "granting_agent": granting_agent_id,
                        "target_agent": target_agent_id,
                        "permission": permission.value,
                        "resource_id": resource_id,
                        "expires_at": expires_at.isoformat() if expires_at else None
                    })
                    
                    logger.info(f"Permission {permission.value} granted to {target_agent_id} by {granting_agent_id}")
                    return True
                    
        except Exception as e:
            raise PermissionError(f"Failed to grant permission: {e}", operation="grant_permission", original_error=e)
    
    def revoke_permission(self, revoking_agent_id: str, target_agent_id: str,
                         permission: Permission, resource_id: str = None) -> bool:
        """
        Revoke permission from an agent
        
        Args:
            revoking_agent_id: Agent revoking the permission
            target_agent_id: Agent losing the permission
            permission: Permission to revoke
            resource_id: Optional resource ID
            
        Returns:
            True if permission revoked successfully
        """
        # Check if revoking agent has ADMIN permission or granted the original permission
        if not (self.check_permission(revoking_agent_id, Permission.ADMIN, resource_id) or
                self._was_permission_granted_by(revoking_agent_id, target_agent_id, permission, resource_id)):
            raise PermissionError(f"Agent {revoking_agent_id} cannot revoke this permission", 
                                operation="revoke_permission")
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        UPDATE access_policies
                        SET is_active = false, revoked_at = NOW(), revoked_by = %s
                        WHERE agent_id = %s
                        AND %s = ANY(permissions)
                        AND (resource_id IS NULL OR resource_id = %s)
                        AND is_active = true
                    """, (revoking_agent_id, target_agent_id, permission.value, resource_id))
                    
                    revoked = cursor.rowcount > 0
                    conn.commit()
                    
                    if revoked:
                        # Log permission revocation
                        self._log_security_event("permission_revoked", {
                            "revoking_agent": revoking_agent_id,
                            "target_agent": target_agent_id,
                            "permission": permission.value,
                            "resource_id": resource_id
                        })
                        
                        logger.info(f"Permission {permission.value} revoked from {target_agent_id} by {revoking_agent_id}")
                    
                    return revoked
                    
        except Exception as e:
            raise PermissionError(f"Failed to revoke permission: {e}", operation="revoke_permission", original_error=e)
    
    def establish_control_relationship(self, controller_agent_id: str, 
                                     controlled_agent_id: str) -> bool:
        """
        Establish a control relationship between agents
        
        Args:
            controller_agent_id: Controlling agent
            controlled_agent_id: Controlled agent
            
        Returns:
            True if relationship established successfully
        """
        # Check if controller has ADMIN permission
        if not self.check_permission(controller_agent_id, Permission.ADMIN):
            raise PermissionError(f"Agent {controller_agent_id} lacks ADMIN permission", 
                                operation="establish_control")
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO agent_relationships 
                        (controller_agent_id, controlled_agent_id, established_at, is_active)
                        VALUES (%s, %s, NOW(), true)
                        ON CONFLICT (controller_agent_id, controlled_agent_id)
                        DO UPDATE SET is_active = true, established_at = NOW()
                    """, (controller_agent_id, controlled_agent_id))
                    
                    conn.commit()
                    
                    # Log relationship establishment
                    self._log_security_event("control_established", {
                        "controller_agent": controller_agent_id,
                        "controlled_agent": controlled_agent_id
                    })
                    
                    logger.info(f"Control relationship established: {controller_agent_id} -> {controlled_agent_id}")
                    return True
                    
        except Exception as e:
            raise PermissionError(f"Failed to establish control relationship: {e}", 
                                operation="establish_control", original_error=e)
    
    def get_agent_permissions(self, agent_id: str) -> List[Dict[str, Any]]:
        """
        Get all permissions for an agent
        
        Args:
            agent_id: Agent ID
            
        Returns:
            List of permission dictionaries
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT permissions, resource_id, granted_by, granted_at, expires_at, is_active
                        FROM access_policies
                        WHERE agent_id = %s
                        ORDER BY granted_at DESC
                    """, (agent_id,))
                    
                    permissions = []
                    for row in cursor.fetchall():
                        permissions.append({
                            'permissions': row[0],
                            'resource_id': row[1],
                            'granted_by': row[2],
                            'granted_at': row[3],
                            'expires_at': row[4],
                            'is_active': row[5]
                        })
                    
                    return permissions
                    
        except Exception as e:
            logger.error(f"Failed to get agent permissions: {e}")
            return []
    
    def audit_access(self, agent_id: str, operation: str, resource_id: str = None,
                    success: bool = True, details: Dict[str, Any] = None):
        """
        Log access attempt for audit trail
        
        Args:
            agent_id: Agent ID
            operation: Operation attempted
            resource_id: Optional resource ID
            success: Whether operation was successful
            details: Additional details
        """
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO access_audit_log
                        (agent_id, operation, resource_id, success, details, timestamp)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                    """, (agent_id, operation, resource_id, success, 
                          json.dumps(details, default=str) if details else '{}'))
                    
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Failed to log access audit: {e}")
    
    # Private helper methods
    
    def _hash_api_key(self, api_key: str) -> str:
        """Hash API key for secure storage"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def _verify_api_key(self, api_key: str, stored_hash: str) -> bool:
        """Verify API key against stored hash"""
        return hmac.compare_digest(self._hash_api_key(api_key), stored_hash)
    
    def _was_permission_granted_by(self, granting_agent_id: str, target_agent_id: str,
                                  permission: Permission, resource_id: str = None) -> bool:
        """Check if a permission was originally granted by a specific agent"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT COUNT(*) FROM access_policies
                        WHERE agent_id = %s
                        AND %s = ANY(permissions)
                        AND (resource_id IS NULL OR resource_id = %s)
                        AND granted_by = %s
                        AND is_active = true
                    """, (target_agent_id, permission.value, resource_id, granting_agent_id))
                    
                    return cursor.fetchone()[0] > 0
                    
        except Exception:
            return False
    
    def _log_security_event(self, event_type: str, details: Dict[str, Any]):
        """Log security event"""
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO security_events
                        (event_type, details, created_at)
                        VALUES (%s, %s, NOW())
                    """, (event_type, json.dumps(details, default=str)))
                    
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"Failed to log security event: {e}")


# Security decorator for methods
def require_permission(permission: Permission, resource_id_param: str = None):
    """Decorator to require specific permission for method access"""
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            # Get current agent
            if not hasattr(self, '_security_manager') or not self._security_manager._current_agent:
                raise PermissionError("No authenticated agent", operation="access_denied")
            
            current_agent = self._security_manager._current_agent
            
            # Get resource ID from parameters if specified
            resource_id = None
            if resource_id_param:
                if resource_id_param in kwargs:
                    resource_id = kwargs[resource_id_param]
                elif args and len(args) > 0:
                    # Try to get from positional arguments
                    arg_index = list(func.__code__.co_varnames).index(resource_id_param)
                    if arg_index < len(args):
                        resource_id = args[arg_index]
            
            # Check permission
            if not self._security_manager.check_permission(current_agent.agent_id, permission, resource_id):
                raise PermissionError(
                    f"Agent {current_agent.agent_id} lacks {permission.value} permission",
                    operation=func.__name__,
                    resource=resource_id
                )
            
            # Log access attempt
            self._security_manager.audit_access(
                current_agent.agent_id,
                func.__name__,
                resource_id,
                success=True
            )
            
            return func(self, *args, **kwargs)
        return wrapper
    return decorator
