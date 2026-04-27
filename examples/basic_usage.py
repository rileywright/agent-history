"""
Basic usage examples for Agentic AI Context History
Demonstrates the simple AgentCore-style interface
"""

import os
from agentic_history import Memory, Session

# Example 1: Basic memory operations
def basic_memory_example():
    """Simple memory save and retrieve"""
    print("=== Basic Memory Example ===")
    
    # Initialize memory (like AgentCore)
    memory = Memory(
        database_url="postgresql://postgres:postgres@localhost:5432/ai_memory",
        context_window=4000,
        similarity_threshold=0.7
    )
    
    # Save memories
    memory.save("I need help with Python error handling", "user")
    memory.save("Python has try-except blocks for error handling", "assistant")
    memory.save("Use specific exception types like ValueError", "assistant")
    
    # Retrieve relevant context
    context = memory.get("Python errors")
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
