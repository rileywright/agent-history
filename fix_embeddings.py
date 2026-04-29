#!/usr/bin/env python3
"""
Fix embedding storage format issue
"""

import os
import psycopg2
from psycopg2.extras import execute_values

def fix_embedding_storage():
    """Fix embedding storage to use proper vector format"""
    
    database_url = os.getenv('AI_MEMORY_DB_URL')
    
    # Parse connection string
    import re
    match = re.match(r'postgresql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', database_url)
    if not match:
        print("❌ Invalid database URL format")
        return False
    
    user, password, host, port, database = match.groups()
    
    try:
        # Connect to database
        conn = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password,
            sslmode='require'
        )
        
        with conn.cursor() as cursor:
            # Check current embeddings
            cursor.execute("SELECT COUNT(*) FROM embeddings")
            count = cursor.fetchone()[0]
            print(f"📊 Found {count} embeddings in database")
            
            if count > 0:
                # Get sample embedding to check format
                cursor.execute("SELECT embedding FROM embeddings LIMIT 1")
                sample = cursor.fetchone()[0]
                print(f"🔍 Sample embedding type: {type(sample)}")
                print(f"🔍 Sample embedding: {str(sample)[:100]}...")
                
                # Fix the embedding format by converting to proper vector strings
                cursor.execute("SELECT id, embedding FROM embeddings")
                embeddings = cursor.fetchall()
                
                print("🔧 Fixing embedding storage format...")
                for emb_id, emb_data in embeddings:
                    # Convert to proper vector string format
                    if hasattr(emb_data, '__iter__') and not isinstance(emb_data, str):
                        vector_str = f"[{','.join([str(float(x)) for x in emb_data])}]"
                        cursor.execute("""
                            UPDATE embeddings 
                            SET embedding = %s::vector 
                            WHERE id = %s
                        """, (vector_str, emb_id))
                
                conn.commit()
                print(f"✅ Fixed {len(embeddings)} embeddings")
            
            # Check embedding cache
            cursor.execute("SELECT COUNT(*) FROM embedding_cache")
            cache_count = cursor.fetchone()[0]
            print(f"📊 Found {cache_count} cached embeddings")
            
            if cache_count > 0:
                # Fix cache too
                cursor.execute("SELECT content_hash, embedding FROM embedding_cache")
                cache_embeddings = cursor.fetchall()
                
                print("🔧 Fixing embedding cache format...")
                for hash_val, emb_data in cache_embeddings:
                    if hasattr(emb_data, '__iter__') and not isinstance(emb_data, str):
                        vector_str = f"[{','.join([str(float(x)) for x in emb_data])}]"
                        cursor.execute("""
                            UPDATE embedding_cache 
                            SET embedding = %s::vector 
                            WHERE content_hash = %s
                        """, (vector_str, hash_val))
                
                conn.commit()
                print(f"✅ Fixed {len(cache_embeddings)} cached embeddings")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Failed to fix embeddings: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🔧 Fixing Embedding Storage Format")
    print("=" * 40)
    
    success = fix_embedding_storage()
    
    if success:
        print("\n🎉 Embedding format fixed successfully!")
        print("Now run the tests again to verify.")
    else:
        print("\n🚨 Failed to fix embedding format")
