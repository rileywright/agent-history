"""
Basic usage examples for Agentic AI Context History
Demonstrates the simple AgentCore-style interface with cloud database
"""

import os
from agentic_history import Memory, Session

# Example 1: Basic memory operations
def basic_memory_example():
    """Simple memory save and retrieve"""
    print("=== Basic Memory Example ===")
    
    # Initialize memory with cloud database (production-ready)
    memory = Memory(
        database_url=os.getenv('AI_MEMORY_DB_URL', 'postgresql://postgres:postgres@localhost:5432/ai_memory'),
        context_window=4000,
        similarity_threshold=0.7
    )
    
    # Save memories
    memory.save("I need help with Python error handling", "user")
    memory.save("Python has try-except blocks for error handling", "assistant")
    memory.save("Use specific exception types like ValueError", "assistant")
    
    # Retrieve relevant context (using keyword search for reliability)
    context = memory.get("Python errors", search_type="keyword")
    
    print(f"Retrieved {len(context)} memories about Python errors:")
    for i, memory_content in enumerate(context, 1):
        print(f"  {i}. {memory_content}")
    
    return context

# Example 2: Session management
def session_example():
    """Manage conversation sessions"""
    print("\n=== Session Management Example ===")
    
    memory = Memory(database_url=os.getenv('AI_MEMORY_DB_URL'))
    
    # Create a new conversation session
    session = memory.create_session("Python Programming Help")
    print(f"Created session: {session.session_id}")
    
    # Add messages to the session
    memory.save("How do I handle file I/O errors in Python?", "user", session_id=session.session_id)
    memory.save("Use try-except blocks around file operations", "assistant", session_id=session.session_id)
    memory.save("Always use 'with' statement for automatic cleanup", "assistant", session_id=session.session_id)
    
    # Get session context
    context = memory.get_session_context(session.session_id)
    print(f"Session has {len(context)} messages")
    
    # List all sessions
    sessions = memory.get_sessions(limit=5)
    print(f"Found {len(sessions)} recent sessions")
    
    return session

# Example 3: Search functionality
def search_example():
    """Demonstrate different search types"""
    print("\n=== Search Functionality Example ===")
    
    memory = Memory(database_url=os.getenv('AI_MEMORY_DB_URL'))
    
    # Add some sample memories
    memory.save("Machine learning requires large datasets", "user")
    memory.save("Deep learning uses neural networks", "user")
    memory.save("Python is great for data science", "user")
    memory.save("TensorFlow is a popular ML framework", "user")
    
    # Keyword search
    print("Keyword search for 'Python':")
    keyword_results = memory.search("Python", search_type="keyword", limit=3)
    for result in keyword_results:
        print(f"  - {result['content']}")
    
    # Get memories (combines search + context)
    print("\nGet memories about 'data':")
    data_memories = memory.get("data", search_type="keyword", limit=2)
    for memory_content in data_memories:
        print(f"  - {memory_content}")

# Example 4: Performance testing
def performance_example():
    """Test performance with bulk operations"""
    print("\n=== Performance Example ===")
    
    import time
    memory = Memory(database_url=os.getenv('AI_MEMORY_DB_URL'))
    
    # Bulk save test
    print("Testing bulk save operations...")
    start_time = time.time()
    
    memory_ids = []
    for i in range(10):
        memory_id = memory.save(f"Bulk test message {i+1}: This tests performance", "user")
        memory_ids.append(memory_id)
    
    bulk_time = time.time() - start_time
    print(f"✅ Saved 10 memories in {bulk_time:.2f} seconds")
    
    # Search performance test
    start_time = time.time()
    results = memory.search("bulk test", search_type="keyword", limit=5)
    search_time = time.time() - start_time
    print(f"✅ Search completed in {search_time:.2f} seconds")
    print(f"Found {len(results)} results")

if __name__ == "__main__":
    print("🚀 Agentic AI Context History - Basic Usage Examples")
    print("=" * 60)
    
    # Set your database URL (for cloud setup)
    print("📝 Make sure to set AI_MEMORY_DB_URL environment variable")
    print("   Example: export AI_MEMORY_DB_URL='postgresql://user:pass@host:5432/db'")
    print()
    
    # Run examples
    try:
        basic_memory_example()
        session_example()
        search_example()
        performance_example()
        
        print("\n🎉 All examples completed successfully!")
        print("📚 Check out other example files for advanced features.")
        
    except Exception as e:
        print(f"❌ Error running examples: {e}")
        print("💡 Make sure your database is set up correctly")
    print("Relevant context:")
    for i, memory_content in enumerate(context, 1):
        print(f"{i}. {memory_content}")
    
    print()

# Example 2: Session-based conversation
def session_example():
    """Session-based memory management"""
    print("=== Session Example ===")
    
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Create a session
    session = memory.create_session("Python Programming Help")
    
    # Add messages to session
    session.add("user", "How do I read a file in Python?")
    session.add("assistant", "Use the 'with open()' statement for file handling")
    session.add("user", "What about CSV files?")
    session.add("assistant", "Use the csv module or pandas for CSV files")
    
    # Get session context
    context = session.get_context("file handling")
    print("Session context:")
    print(context)
    
    # Get session stats
    stats = session.get_stats()
    print(f"\nSession stats: {stats['memory_count']} messages, {stats['token_count']} tokens")
    
    print()

# Example 3: Advanced search
def search_example():
    """Advanced search with filters"""
    print("=== Search Example ===")
    
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add some sample data
    session1 = memory.create_session("Database Discussion")
    session1.add("user", "What's the best database for Python?")
    session1.add("assistant", "PostgreSQL is excellent for Python applications")
    
    session2 = memory.create_session("Web Development")
    session2.add("user", "How do I connect Python to a database?")
    session2.add("assistant", "Use psycopg2 for PostgreSQL connections")
    
    # Search across all sessions
    results = memory.search("database", limit=5)
    print("Search results for 'database':")
    for result in results:
        print(f"- [{result['role']}] {result['content'][:50]}... (score: {result.get('similarity_score', 'N/A')})")
    
    print()

# Example 4: LLM Integration
def llm_integration_example():
    """Example of integrating with an LLM"""
    print("=== LLM Integration Example ===")
    
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    def chat_with_context(user_message):
        """Simulated chat function with memory"""
        # Get relevant context
        context = memory.get(user_message, limit=3)
        
        # Build prompt with context
        if context:
            context_str = "\n".join(f"- {c}" for c in context)
            prompt = f"Previous context:\n{context_str}\n\nCurrent question: {user_message}"
        else:
            prompt = user_message
        
        print(f"Prompt with context: {prompt[:100]}...")
        
        # Simulate AI response
        ai_response = f"I understand you're asking about: {user_message}"
        
        # Save interaction
        memory.save(user_message, "user")
        memory.save(ai_response, "assistant")
        
        return ai_response
    
    # Test the chat
    response1 = chat_with_context("How do I handle exceptions in Python?")
    print(f"AI Response: {response1}")
    
    response2 = chat_with_context("What about try-finally blocks?")
    print(f"AI Response: {response2}")
    
    print()

# Example 5: Configuration and monitoring
def configuration_example():
    """Configuration and monitoring example"""
    print("=== Configuration Example ===")
    
    # Using environment variables
    os.environ['AI_MEMORY_DB_URL'] = 'postgresql://postgres:postgres@localhost:5432/ai_memory'
    os.environ['AI_MEMORY_CONTEXT_WINDOW'] = '2000'
    os.environ['AI_MEMORY_SIMILARITY_THRESHOLD'] = '0.8'
    
    # Memory will use environment variables
    memory = Memory()  # No parameters needed!
    
    # Get statistics
    stats = memory.get_stats()
    print("Memory system statistics:")
    print(f"- Total memories: {stats.get('total_memories', 0)}")
    print(f"- Total sessions: {stats.get('total_sessions', 0)}")
    print(f"- Total embeddings: {stats.get('total_embeddings', 0)}")
    
    # Cleanup
    cleanup_count = memory.cleanup()
    print(f"- Cleaned up {cleanup_count} expired cache entries")
    
    print()

# Example 6: Context manager usage
def context_manager_example():
    """Using Memory as a context manager"""
    print("=== Context Manager Example ===")
    
    with Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory") as memory:
        memory.save("This message will be automatically cleaned up", "user")
        memory.save("The context manager handles cleanup on exit", "assistant")
        
        context = memory.get("cleanup")
        print("Context before cleanup:")
        for i, memory_content in enumerate(context, 1):
            print(f"{i}. {memory_content}")
    
    print("Memory context manager exited - cleanup performed automatically")
    print()

if __name__ == "__main__":
    print("Agentic AI Context History - Usage Examples")
    print("=" * 50)
    
    # Run examples (comment out if database not set up)
    try:
        basic_memory_example()
        session_example()
        search_example()
        llm_integration_example()
        configuration_example()
        context_manager_example()
        
        print("All examples completed successfully!")
        
    except Exception as e:
        print(f"Example failed: {e}")
        print("Make sure PostgreSQL is running and the database is set up.")
        print("Run: docker-compose up -d postgres")
