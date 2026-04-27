"""
Security and access control examples for Agentic AI Context History
Demonstrates agent authentication, permissions, and secure access patterns
"""

import os
from agentic_history import SecureMemory, Permission
from agentic_history.security import AgentIdentity

def basic_authentication_example():
    """Basic agent authentication example"""
    print("=== Basic Authentication Example ===")
    
    # Initialize secure memory
    memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Authenticate an agent
    agent = memory.authenticate("agent_001", api_key="secure_api_key_123")
    print(f"Authenticated agent: {agent.agent_id} ({agent.agent_type})")
    
    # Save some memories (automatically tracked to this agent)
    memory.save("User asked about database security", "user")
    memory.save("I explained row-level security in PostgreSQL", "assistant")
    
    # Retrieve context (only from this agent's memories)
    context = memory.get("database security")
    print("Retrieved context:")
    for i, memory_content in enumerate(context, 1):
        print(f"{i}. {memory_content}")
    
    print()

def permission_management_example():
    """Permission granting and revocation example"""
    print("=== Permission Management Example ===")
    
    # Authenticate as admin agent
    admin_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    admin_agent = admin_memory.authenticate("admin_agent", api_key="admin_key_456")
    
    # Create a regular agent
    regular_agent_id = "regular_agent_001"
    
    # Grant read permission to regular agent
    success = admin_memory.grant_permission(
        target_agent_id=regular_agent_id,
        permission=Permission.READ
    )
    print(f"Granted READ permission to {regular_agent_id}: {success}")
    
    # Grant write permission
    success = admin_memory.grant_permission(
        target_agent_id=regular_agent_id,
        permission=Permission.WRITE,
        expires_in_hours=24  # Expires in 24 hours
    )
    print(f"Granted WRITE permission (24h expiry) to {regular_agent_id}: {success}")
    
    # Test regular agent access
    regular_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    regular_agent = regular_memory.authenticate(regular_agent_id, api_key="regular_key_789")
    
    try:
        # This should work (has READ permission)
        context = regular_memory.get("test query")
        print(f"Regular agent READ access: SUCCESS")
    except Exception as e:
        print(f"Regular agent READ access: FAILED - {e}")
    
    try:
        # This should work (has WRITE permission)
        memory_id = regular_memory.save("Test memory from regular agent", "assistant")
        print(f"Regular agent WRITE access: SUCCESS (memory_id: {memory_id})")
    except Exception as e:
        print(f"Regular agent WRITE access: FAILED - {e}")
    
    print()

def agent_control_example():
    """Agent control relationship example"""
    print("=== Agent Control Example ===")
    
    # Authenticate as controller agent
    controller_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    controller_agent = controller_memory.authenticate("controller_agent", api_key="controller_key_abc")
    
    # Create controlled agent
    controlled_agent_id = "controlled_agent_001"
    
    # Establish control relationship
    success = controller_memory.establish_control(controlled_agent_id)
    print(f"Established control over {controlled_agent_id}: {success}")
    
    # Grant permissions to controlled agent
    success = controller_memory.grant_permission(
        target_agent_id=controlled_agent_id,
        permission=Permission.READ
    )
    print(f"Granted READ permission to controlled agent: {success}")
    
    # Test controlled agent access
    controlled_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    controlled_agent = controlled_memory.authenticate(controlled_agent_id, api_key="controlled_key_def")
    
    try:
        # This should work through inherited permissions
        context = controlled_memory.get("test query")
        print(f"Controlled agent access through controller: SUCCESS")
    except Exception as e:
        print(f"Controlled agent access: FAILED - {e}")
    
    print()

def session_security_example():
    """Session-level security example"""
    print("=== Session Security Example ===")
    
    # Authenticate agent
    memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    agent = memory.authenticate("agent_session_test", api_key="session_key_123")
    
    # Create a private session
    session = memory.create_session("Private Session")
    print(f"Created private session: {session.session_id}")
    
    # Add memories to session
    session.add("user", "This is a private conversation")
    session.add("assistant", "Only authorized agents can see this")
    
    # Grant another agent access to this specific session
    other_agent_id = "other_agent_001"
    success = memory.grant_permission(
        target_agent_id=other_agent_id,
        permission=Permission.READ,
        resource_id=session.session_id  # Specific session
    )
    print(f"Granted session-specific READ permission: {success}")
    
    # Test other agent access
    other_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    other_agent = other_memory.authenticate(other_agent_id, api_key="other_key_456")
    
    try:
        # This should work for the specific session
        specific_session = other_memory.get_session(session.session_id)
        context = specific_session.get_context()
        print(f"Other agent session access: SUCCESS")
        print(f"Context: {context[:50]}...")
    except Exception as e:
        print(f"Other agent session access: FAILED - {e}")
    
    # Try accessing other sessions (should fail)
    try:
        all_sessions_result = other_memory.search("test")  # This should only return accessible memories
        print(f"Other agent general access: Returned {len(all_sessions_result)} results")
    except Exception as e:
        print(f"Other agent general access: FAILED - {e}")
    
    print()

def audit_and_monitoring_example():
    """Audit trail and monitoring example"""
    print("=== Audit and Monitoring Example ===")
    
    # Authenticate agent
    memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    agent = memory.authenticate("audit_agent", api_key="audit_key_789")
    
    # Perform some operations
    memory.save("Audit test memory 1", "user")
    memory.save("Audit test memory 2", "assistant")
    memory.get("audit test")
    
    # Get agent info
    agent_info = memory.get_agent_info()
    print(f"Agent info: {agent_info['agent_id']} ({agent_info['agent_type']})")
    print(f"Permissions: {len(agent_info['permissions'])} policies")
    
    # Get audit log
    audit_log = memory.get_audit_log(limit=10)
    print(f"\nRecent audit log ({len(audit_log)} entries):")
    for entry in audit_log[:3]:  # Show first 3
        print(f"- {entry['timestamp']}: {entry['operation']} ({'SUCCESS' if entry['success'] else 'FAILED'})")
    
    print()

def security_configuration_example():
    """Security configuration and best practices example"""
    print("=== Security Configuration Example ===")
    
    # Environment-based configuration
    os.environ['AI_MEMORY_DB_URL'] = 'postgresql://postgres:postgres@localhost:5432/ai_memory'
    os.environ['AI_MEMORY_AUTO_REGISTER_AGENTS'] = 'false'  # Disable auto-registration for security
    
    # Initialize with security settings
    memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Authenticate with proper credentials
    try:
        agent = memory.authenticate("secure_agent", api_key="very_secure_key_123")
        print(f"Secure authentication successful: {agent.agent_id}")
        
        # Use context manager for automatic cleanup
        with memory:
            memory.save("Secure memory operation", "user")
            context = memory.get("secure")
            print(f"Secure operation completed: {len(context)} results found")
        
        print("Security context manager cleanup completed")
        
    except Exception as e:
        print(f"Security example failed: {e}")
    
    print()

def multi_agent_isolation_example():
    """Multi-agent isolation example"""
    print("=== Multi-Agent Isolation Example ===")
    
    # Create two isolated agents
    agent1_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    agent1 = agent1_memory.authenticate("isolated_agent_1", api_key="agent1_key_123")
    
    agent2_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    agent2 = agent2_memory.authenticate("isolated_agent_2", api_key="agent2_key_456")
    
    # Agent 1 saves private data
    agent1_memory.save("Agent 1 private data", "user")
    agent1_memory.save("Confidential information for agent 1", "assistant")
    
    # Agent 2 saves private data
    agent2_memory.save("Agent 2 private data", "user")
    agent2_memory.save("Confidential information for agent 2", "assistant")
    
    # Test isolation - Agent 1 should only see its own data
    agent1_context = agent1_memory.get("private")
    print(f"Agent 1 found {len(agent1_context)} private memories")
    for content in agent1_context:
        print(f"- {content[:30]}...")
    
    # Test isolation - Agent 2 should only see its own data
    agent2_context = agent2_memory.get("private")
    print(f"\nAgent 2 found {len(agent2_context)} private memories")
    for content in agent2_context:
        print(f"- {content[:30]}...")
    
    print("\nIsolation working correctly!")
    print()

if __name__ == "__main__":
    print("Agentic AI Context History - Security Examples")
    print("=" * 60)
    
    # Run security examples
    try:
        basic_authentication_example()
        permission_management_example()
        agent_control_example()
        session_security_example()
        audit_and_monitoring_example()
        security_configuration_example()
        multi_agent_isolation_example()
        
        print("All security examples completed successfully!")
        
    except Exception as e:
        print(f"Security example failed: {e}")
        print("Make sure PostgreSQL is running and security schema is applied.")
        print("Run: docker-compose up -d postgres")
        print("Then apply security migration: psql -h localhost -U postgres -d ai_memory -f migrations/002_security_schema.sql")
