"""
Simple LLM Integration Example
Shows how to use your actual LLM API keys with Agentic AI Context History
"""

import os
from agentic_history import Memory

def setup_with_real_llm():
    """Setup memory system with your actual LLM keys"""
    print("=== Setting up with Real LLM Integration ===")
    
    # Check your environment variables
    db_url = os.getenv('AI_MEMORY_DB_URL')
    embedding_model = os.getenv('AI_MEMORY_EMBEDDING_MODEL', 'openai')
    openai_key = os.getenv('OPENAI_API_KEY')
    
    print(f"📊 Database URL: {'✅ Set' if db_url else '❌ Missing AI_MEMORY_DB_URL'}")
    print(f"🤖 Embedding Model: {embedding_model}")
    print(f"🔑 OpenAI Key: {'✅ Set' if openai_key else '❌ Missing OPENAI_API_KEY'}")
    
    if not db_url:
        print("❌ Please set AI_MEMORY_DB_URL environment variable")
        return None
        
    if embedding_model == 'openai' and not openai_key:
        print("❌ Please set OPENAI_API_KEY for OpenAI embeddings")
        return None
    
    # Initialize memory with real LLM integration
    memory = Memory(
        database_url=db_url,
        embedding_model=embedding_model  # This will use your LLM keys!
    )
    
    print("✅ Memory system initialized with real LLM integration!")
    return memory

def demonstrate_real_embeddings():
    """Demonstrate real embeddings using your LLM API"""
    print("\n=== Real Embeddings Demonstration ===")
    
    memory = setup_with_real_llm()
    if not memory:
        return
    
    # Save some test memories (will generate real embeddings)
    print("💾 Saving memories with real embeddings...")
    memory.save("I love Python programming and data science", "user")
    memory.save("Python is excellent for machine learning projects", "assistant") 
    memory.save("Machine learning requires good understanding of algorithms", "assistant")
    memory.save("Data science involves statistics and programming", "assistant")
    
    # Test semantic search (now works with real embeddings!)
    print("🔍 Testing semantic search with real embeddings...")
    try:
        # This will use semantic search with real embeddings
        context = memory.get("machine learning", search_type="semantic")
        print(f"✅ Found {len(context)} memories using semantic search!")
        
        for i, memory_content in enumerate(context, 1):
            print(f"  {i}. {memory_content}")
            
    except Exception as e:
        print(f"❌ Semantic search failed: {e}")
        print("💡 Falling back to keyword search...")
        context = memory.get("machine learning", search_type="keyword")
        print(f"✅ Found {len(context)} memories using keyword search")

def compare_search_methods():
    """Compare keyword vs semantic search"""
    print("\n=== Search Method Comparison ===")
    
    memory = setup_with_real_llm()
    if not memory:
        return
    
    query = "Python programming"
    
    # Keyword search
    print(f"🔤 Keyword search for: '{query}'")
    keyword_results = memory.search(query, search_type="keyword", limit=3)
    for result in keyword_results:
        print(f"  - {result['content']}")
    
    # Semantic search (if available)
    if os.getenv('OPENAI_API_KEY'):
        print(f"\n🧠 Semantic search for: '{query}'")
        try:
            semantic_results = memory.search(query, search_type="semantic", limit=3)
            for result in semantic_results:
                print(f"  - {result['content']}")
        except Exception as e:
            print(f"  ❌ Semantic search failed: {e}")

if __name__ == "__main__":
    print("🚀 Agentic AI Context History - Real LLM Integration")
    print("=" * 60)
    
    print("\n📝 Required Environment Variables:")
    print("   AI_MEMORY_DB_URL=postgresql://user:pass@host:5432/db")
    print("   OPENAI_API_KEY=your-openai-api-key")
    print("   AI_MEMORY_EMBEDDING_MODEL=openai  (or 'dummy' for testing)")
    print()
    
    try:
        demonstrate_real_embeddings()
        compare_search_methods()
        
        print("\n🎉 Real LLM integration completed!")
        print("💡 Try different embedding models:")
        print("   export AI_MEMORY_EMBEDDING_MODEL=openai")
        print("   export AI_MEMORY_EMBEDDING_MODEL=sentence-transformers")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("💡 Make sure your environment variables are set correctly")
