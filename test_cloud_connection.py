#!/usr/bin/env python3
"""
Test connection to cloud database (Supabase)
"""

import os
from agentic_history import Memory

def test_cloud_connection():
    """Test connection to cloud database"""
    
    # You can set this environment variable or pass directly
    database_url = os.getenv('AI_MEMORY_DB_URL')
    
    if not database_url:
        print("❌ Please set AI_MEMORY_DB_URL environment variable")
        print("Example: export AI_MEMORY_DB_URL='postgresql://postgres:password@db.project.supabase.co:5432/postgres'")
        return False
    
    try:
        print("🔗 Connecting to cloud database...")
        memory = Memory(database_url=database_url)
        
        # Test basic operation
        print("💾 Testing save operation...")
        memory_id = memory.save("Test connection from cloud setup", "user")
        print(f"✅ Successfully saved memory: {memory_id}")
        
        # Test retrieve
        print("🔍 Testing retrieve operation...")
        context = memory.get("test connection")
        print(f"✅ Successfully retrieved {len(context)} memories")
        
        print("🎉 Cloud database connection successful!")
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    test_cloud_connection()
