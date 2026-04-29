#!/usr/bin/env python3
"""
Debug database connection issues
"""

import os
import psycopg2
from urllib.parse import urlparse

def test_direct_connection():
    """Test direct PostgreSQL connection"""
    
    database_url = os.getenv('AI_MEMORY_DB_URL')
    print(f"🔗 Testing connection to: {database_url}")
    
    if not database_url:
        print("❌ AI_MEMORY_DB_URL not set")
        return False
    
    try:
        # Parse URL
        parsed = urlparse(database_url)
        print(f"📍 Parsed URL:")
        print(f"   Host: {parsed.hostname}")
        print(f"   Port: {parsed.port}")
        print(f"   Database: {parsed.path.lstrip('/')}")
        print(f"   User: {parsed.username}")
        print(f"   Password: {'*' * len(parsed.password) if parsed.password else 'None'}")
        
        # Test direct connection
        print("\n🔌 Testing direct psycopg2 connection...")
        conn = psycopg2.connect(
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=parsed.path.lstrip('/'),
            user=parsed.username,
            password=parsed.password,
            sslmode='require'
        )
        
        # Test query
        with conn.cursor() as cursor:
            cursor.execute("SELECT version(), current_database(), current_user;")
            result = cursor.fetchone()
            print(f"✅ Connected successfully!")
            print(f"   PostgreSQL: {result[0]}")
            print(f"   Database: {result[1]}")
            print(f"   User: {result[2]}")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

def test_connection_pool():
    """Test connection pool creation"""
    
    database_url = os.getenv('AI_MEMORY_DB_URL')
    
    try:
        print("\n🏊 Testing connection pool...")
        
        # Test pool creation
        pool = psycopg2.pool.ThreadedConnectionPool(
            minconn=1,
            maxconn=5,
            host=urlparse(database_url).hostname,
            port=urlparse(database_url).port or 5432,
            database=urlparse(database_url).path.lstrip('/'),
            user=urlparse(database_url).username,
            password=urlparse(database_url).password,
            sslmode='require'
        )
        
        # Get connection from pool
        conn = pool.getconn()
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 as test;")
            result = cursor.fetchone()
            print(f"✅ Pool connection successful: {result}")
        
        pool.putconn(conn)
        pool.closeall()
        return True
        
    except Exception as e:
        print(f"❌ Pool connection failed: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Database Connection Debug")
    print("=" * 50)
    
    success1 = test_direct_connection()
    success2 = test_connection_pool()
    
    print("\n📊 Results:")
    print(f"   Direct connection: {'✅' if success1 else '❌'}")
    print(f"   Connection pool: {'✅' if success2 else '❌'}")
    
    if success1 and success2:
        print("\n🎉 Database connection is working!")
    else:
        print("\n🚨 Database connection has issues!")
