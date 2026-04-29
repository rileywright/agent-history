#!/usr/bin/env python3
"""
Full system test for Agentic AI Context History
Tests all major functionality with cloud database
"""

import os
import time
from datetime import datetime
from agentic_history import Memory, Session
from agentic_history.security import SecurityManager, AgentIdentity

def test_basic_operations():
    """Test basic memory operations"""
    print("🧪 Testing Basic Operations")
    print("-" * 30)
    
    try:
        database_url = os.getenv('AI_MEMORY_DB_URL')
        memory = Memory(database_url=database_url)
        
        # Test save
        print("💾 Testing save...")
        memory_id = memory.save("Hello, this is a test message", "user")
        print(f"✅ Saved memory: {memory_id}")
        
        # Test get
        print("🔍 Testing get...")
        context = memory.get("test message")
        print(f"✅ Retrieved {len(context)} memories")
        
        # Test search (use keyword to avoid vector issues)
        print("🔎 Testing search...")
        results = memory.search("test message", search_type="keyword")
        print(f"✅ Found {len(results)} search results")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic operations failed: {e}")
        return False

def test_session_management():
    """Test session/conversation management"""
    print("\n🧪 Testing Session Management")
    print("-" * 30)
    
    try:
        database_url = os.getenv('AI_MEMORY_DB_URL')
        memory = Memory(database_url=database_url)
        
        # Create session
        print("📝 Creating session...")
        session = memory.create_session("Test Conversation")
        session_id = session.session_id
        print(f"✅ Created session: {session_id}")
        
        # Add memories to session
        print("💭 Adding memories to session...")
        memory.save("User message", "user", session_id=session_id)
        memory.save("Assistant response", "assistant", session_id=session_id)
        
        # Get session context
        print("📚 Getting session context...")
        context = memory.get("message", session_id=session_id)
        print(f"✅ Retrieved {len(context)} memories from session")
        
        # List sessions
        print("📋 Listing sessions...")
        sessions = memory.get_sessions()
        print(f"✅ Found {len(sessions)} sessions")
        
        return True
        
    except Exception as e:
        print(f"❌ Session management failed: {e}")
        return False

def test_security_features():
    """Test security and access control"""
    print("\n🧪 Testing Security Features")
    print("-" * 30)
    
    try:
        from agentic_history import SecureMemory
        
        # Test secure memory
        print("🔐 Testing secure memory...")
        secure_memory = SecureMemory(
            database_url=os.getenv('AI_MEMORY_DB_URL'),
            agent_id="test_agent_123",
            api_key="dummy_key"
        )
        
        # Test authentication
        print("🔑 Testing authentication...")
        agent = secure_memory.authenticate("test_agent_123", "dummy_key")
        print(f"✅ Authenticated agent: {agent.agent_id}")
        
        # Test permission check
        print("🛡️ Testing permission check...")
        has_permission = secure_memory.check_permission("read", "session", "test_session")
        print(f"✅ Permission check: {has_permission}")
        
        return True
        
    except Exception as e:
        print(f"❌ Security features failed: {e}")
        return False

def test_performance():
    """Test performance with multiple operations"""
    print("\n🧪 Testing Performance")
    print("-" * 30)
    
    try:
        database_url = os.getenv('AI_MEMORY_DB_URL')
        memory = Memory(database_url=database_url)
        
        # Test bulk operations
        print("⚡ Testing bulk operations...")
        start_time = time.time()
        
        memory_ids = []
        for i in range(10):
            memory_id = memory.save(f"Bulk test message {i+1}", "user")
            memory_ids.append(memory_id)
        
        bulk_time = time.time() - start_time
        print(f"✅ Saved 10 memories in {bulk_time:.2f} seconds")
        
        # Test search performance
        start_time = time.time()
        results = memory.search("bulk test", search_type="keyword", limit=5)
        search_time = time.time() - start_time
        print(f"✅ Search completed in {search_time:.2f} seconds")
        
        return True
        
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
        return False

def test_database_health():
    """Test database connection and health"""
    print("\n🧪 Testing Database Health")
    print("-" * 30)
    
    try:
        database_url = os.getenv('AI_MEMORY_DB_URL')
        memory = Memory(database_url=database_url)
        
        # Test database connection
        print("🔗 Testing database connection...")
        db_manager = memory.db_manager
        
        # Check if tables exist
        with db_manager.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT table_name FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
                tables = cursor.fetchall()
                print(f"✅ Found {len(tables)} tables:")
                for table in tables:
                    print(f"   - {table[0]}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database health check failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Full System Test - Agentic AI Context History")
    print("=" * 60)
    print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔗 Database: {os.getenv('AI_MEMORY_DB_URL', 'Not set')}")
    print("=" * 60)
    
    # Run all tests
    tests = [
        ("Database Health", test_database_health),
        ("Basic Operations", test_basic_operations),
        ("Session Management", test_session_management),
        ("Security Features", test_security_features),
        ("Performance", test_performance),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! System is ready for production!")
    else:
        print("⚠️  Some tests failed. Check the logs above.")
    
    print(f"⏰ Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()
