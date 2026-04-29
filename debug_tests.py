#!/usr/bin/env python3
"""
Debug individual test components to see what's actually failing
"""

import os
from agentic_history import Memory

def test_basic_save_and_get():
    """Test basic save and get operations"""
    print("🧪 Testing Basic Save and Get")
    print("-" * 30)
    
    try:
        database_url = os.getenv('AI_MEMORY_DB_URL')
        memory = Memory(database_url=database_url)
        
        # Test save
        print("💾 Testing save...")
        memory_id = memory.save("Hello, this is a test message", "user")
        print(f"✅ Saved memory: {memory_id}")
        
        # Test get (use keyword search to avoid vector issues)
        print("🔍 Testing get...")
        context = memory.get("test message", search_type="keyword")
        print(f"✅ Retrieved {len(context)} memories")
        
        # Test search
        print("🔎 Testing search...")
        results = memory.search("test message", search_type="keyword")
        print(f"✅ Found {len(results)} search results")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic operations failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_session_operations():
    """Test session operations"""
    print("\n🧪 Testing Session Operations")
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
        context = memory.get_session_context(session_id)
        print(f"✅ Retrieved {len(context)} memories from session")
        
        return True
        
    except Exception as e:
        print(f"❌ Session operations failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔍 Debug Test Components")
    print("=" * 50)
    
    success1 = test_basic_save_and_get()
    success2 = test_session_operations()
    
    print("\n" + "=" * 50)
    print(f"Basic Operations: {'✅' if success1 else '❌'}")
    print(f"Session Operations: {'✅' if success2 else '❌'}")
    
    if success1 and success2:
        print("🎉 Core functionality is working!")
    else:
        print("🚨 Issues found in core functionality")
