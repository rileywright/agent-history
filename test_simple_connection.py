#!/usr/bin/env python3
"""
Simple test of database connection without schema
"""

import os
import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from urllib.parse import urlparse

def test_simple_database_operations():
    """Test basic database operations without full schema"""
    
    database_url = os.getenv('AI_MEMORY_DB_URL')
    print(f"🔗 Testing simple database operations...")
    
    if not database_url:
        print("❌ AI_MEMORY_DB_URL not set")
        return False
    
    try:
        # Create connection pool
        parsed = urlparse(database_url)
        pool = ThreadedConnectionPool(
            minconn=1,
            maxconn=5,
            host=parsed.hostname,
            port=parsed.port or 5432,
            database=parsed.path.lstrip('/'),
            user=parsed.username,
            password=parsed.password,
            sslmode='require'
        )
        
        print("✅ Connection pool created successfully")
        
        # Test basic operations
        with pool.getconn() as conn:
            with conn.cursor() as cursor:
                # Create a simple test table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS test_table (
                        id SERIAL PRIMARY KEY,
                        message TEXT,
                        created_at TIMESTAMP DEFAULT NOW()
                    );
                """)
                
                # Insert test data
                cursor.execute("""
                    INSERT INTO test_table (message) VALUES (%s)
                """, ("Test message from cloud database!",))
                
                # Query test data
                cursor.execute("""
                    SELECT message, created_at FROM test_table ORDER BY id DESC LIMIT 1
                """)
                result = cursor.fetchone()
                
                print(f"✅ Database operations successful!")
                print(f"   Message: {result[0]}")
                print(f"   Time: {result[1]}")
                
                # Clean up
                cursor.execute("DROP TABLE IF EXISTS test_table;")
                
        conn.close()
        pool.closeall()
        return True
        
    except Exception as e:
        print(f"❌ Database operations failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Simple Database Connection Test")
    print("=" * 40)
    
    success = test_simple_database_operations()
    
    if success:
        print("\n🎉 Cloud database is working perfectly!")
        print("   Ready for schema setup and full testing!")
    else:
        print("\n🚨 Database connection issues remain!")
