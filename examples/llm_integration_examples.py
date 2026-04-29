"""
LLM Integration Examples for Agentic AI Context History
Demonstrates various integration patterns with different LLM providers
Uses your actual LLM API keys and cloud database
"""

import os
from agentic_history import Memory, SecureMemory, Permission
from agentic_history.llm_integration import (
    LLMIntegration, ContextManager, ContextFormat, with_context,
    create_openai_integration, create_anthropic_integration
)

def basic_context_injection_example():
    """Basic context injection pattern with real LLM"""
    print("=== Basic Context Injection Example ===")
    
    # Initialize memory with your cloud database
    memory = Memory(database_url=os.getenv('AI_MEMORY_DB_URL'))
    
    # Add some context
    memory.save("User asked about Python error handling", "user")
    memory.save("Python has try-except blocks for error handling", "assistant")
    memory.save("Use specific exception types like ValueError", "assistant")
    memory.save("Always include finally blocks for cleanup", "assistant")
    
    # Create context manager
    context_manager = ContextManager(memory, ContextFormat.MARKDOWN)
    
    # Get context for query
    query = "How do I handle file errors in Python?"
    context = context_manager.get_context_for_query(query)
    formatted_context = context_manager.format_context(context, query)
    
    print("Query:", query)
    print("\nRetrieved Context:")
    print(formatted_context)
    
    # Build complete prompt
    system_prompt = "You are a helpful Python programming assistant."
    full_prompt = context_manager.build_prompt(query, context, system_prompt)
    
    print("\nFull Prompt:")
    print(full_prompt[:200] + "...")
    
    print()

def openai_integration_example():
    """OpenAI integration example with real API"""
    print("=== OpenAI Integration Example ===")
    
    # Initialize memory with cloud database
    memory = Memory(database_url=os.getenv('AI_MEMORY_DB_URL'))
    
    # Add some programming context
    memory.save("User asked about React hooks", "user")
    memory.save("React hooks allow state and lifecycle in functional components", "assistant")
    memory.save("useState is for state management", "assistant")
    memory.save("useEffect is for side effects", "assistant")
    
    # Create OpenAI integration (uses your actual API key)
    api_key = os.getenv("OPENAI_API_KEY")
    
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            # Create LLM integration
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Chat with context
            response = llm_integration.chat(
                "How do I use useEffect for API calls?",
                system_prompt="You are a React expert. Provide clear, practical examples."
            )
            
            print("User: How do I use useEffect for API calls?")
            print(f"Assistant: {response.content}")
            print(f"Model: {response.model}")
            print(f"Usage: {response.usage}")
            
        except Exception as e:
            print(f"OpenAI integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY environment variable to test OpenAI integration")
    
    print()

def anthropic_integration_example():
    """Anthropic Claude integration example"""
    print("=== Anthropic Integration Example ===")
    
    # Initialize memory
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add some data science context
    memory.save("User asked about pandas DataFrame operations", "user")
    memory.save("pandas DataFrames are 2D labeled data structures", "assistant")
    memory.save("Use df.groupby() for grouping operations", "assistant")
    memory.save("df.merge() combines DataFrames like SQL joins", "assistant")
    
    # Create Anthropic integration
    api_key = os.getenv("ANTHROPIC_API_KEY", "your-api-key-here")
    
    if api_key != "your-api-key-here":
        try:
            from agentic_history.llm_integration import AnthropicInterface
            
            # Create LLM integration
            llm_interface = AnthropicInterface(api_key, model="claude-3-sonnet")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Chat with context
            response = llm_integration.chat(
                "How do I group by multiple columns in pandas?",
                system_prompt="You are a data science expert. Provide pandas code examples."
            )
            
            print("User: How do I group by multiple columns in pandas?")
            print(f"Claude: {response.content}")
            print(f"Model: {response.model}")
            
        except Exception as e:
            print(f"Anthropic integration failed: {e}")
    else:
        print("Set ANTHROPIC_API_KEY environment variable to test Anthropic integration")
    
    print()

def session_based_integration_example():
    """Session-based LLM integration example"""
    print("=== Session-Based Integration Example ===")
    
    # Initialize memory
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Create a session
    session = memory.create_session("Machine Learning Discussion")
    
    # Add conversation history
    session.add("user", "What's the difference between supervised and unsupervised learning?")
    session.add("assistant", "Supervised learning uses labeled data, unsupervised uses unlabeled data")
    session.add("user", "Give me examples of unsupervised learning algorithms")
    session.add("assistant", "Clustering algorithms like K-means, PCA for dimensionality reduction")
    session.add("user", "How do I evaluate clustering performance?")
    
    # Create LLM integration with session context
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Chat with session context
            response = llm_integration.chat(
                "What are some advanced clustering evaluation metrics?",
                session_id=session.session_id,
                system_prompt="You are a machine learning expert continuing our discussion."
            )
            
            print(f"Session: {session.title}")
            print(f"Previous messages: {len(session.get_messages())}")
            print("\nUser: What are some advanced clustering evaluation metrics?")
            print(f"Assistant: {response.content}")
            
            # The interaction is automatically saved to the session
            updated_session = memory.get_session(session.session_id)
            print(f"\nTotal messages after interaction: {len(updated_session.get_messages())}")
            
        except Exception as e:
            print(f"Session integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test session integration")
    
    print()

def streaming_integration_example():
    """Streaming LLM integration example"""
    print("=== Streaming Integration Example ===")
    
    # Initialize memory
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add some context about web development
    memory.save("User asked about REST API design", "user")
    memory.save("REST APIs use HTTP methods like GET, POST, PUT, DELETE", "assistant")
    memory.save("Use proper status codes: 200 for success, 404 for not found", "assistant")
    
    # Create streaming integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Stream response
            print("User: Design a REST API for a blog platform")
            print("Assistant (streaming): ", end="")
            
            full_response = ""
            for chunk in llm_integration.chat_stream(
                "Design a REST API for a blog platform",
                system_prompt="You are a backend API design expert."
            ):
                print(chunk, end="", flush=True)
                full_response += chunk
            
            print(f"\n\nFull response length: {len(full_response)} characters")
            
        except Exception as e:
            print(f"Streaming integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test streaming integration")
    
    print()

def decorator_pattern_example():
    """Decorator pattern for automatic context injection"""
    print("=== Decorator Pattern Example ===")
    
    # Initialize memory
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add some context about database design
    memory.save("User asked about database normalization", "user")
    memory.save("Normalization reduces data redundancy", "assistant")
    memory.save("First normal form eliminates repeating groups", "assistant")
    memory.save("Second normal form removes partial dependencies", "assistant")
    
    # Define a function with automatic context injection
    @with_context(memory, ContextFormat.MARKDOWN)
    def simple_llm_function(user_input: str, context: str = None, context_list: list = None, **kwargs):
        """Simple function that simulates an LLM response"""
        # In a real implementation, this would call an LLM
        print(f"Context provided: {len(context_list) if context_list else 0} items")
        print(f"Context preview: {context[:100] if context else 'None'}...")
        
        # Simulate LLM response based on context
        if "normalization" in user_input.lower():
            return "Database normalization is important for data integrity and reduces redundancy."
        else:
            return f"I understand you're asking about: {user_input}"
    
    # Test the decorated function
    response = simple_llm_function("Explain third normal form")
    print(f"LLM Response: {response}")
    
    print()

def secure_llm_integration_example():
    """Secure LLM integration with access control"""
    print("=== Secure LLM Integration Example ===")
    
    # Initialize secure memory
    secure_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Authenticate agents
    try:
        # Agent 1 (medical data)
        agent1 = secure_memory.authenticate("medical_agent", api_key="medical_key_123")
        agent1_session = secure_memory.create_session("Patient Consultation")
        agent1_session.add("doctor", "Patient reports chest pain and shortness of breath")
        agent1_session.add("doctor", "Blood pressure is 140/90, heart rate 95")
        
        # Agent 2 (legal data)
        agent2 = secure_memory.authenticate("legal_agent", api_key="legal_key_456")
        agent2_session = secure_memory.create_session("Contract Review")
        agent2_session.add("lawyer", "Client needs NDA review for partnership agreement")
        agent2_session.add("lawyer", "Agreement includes intellectual property clauses")
        
        # Test isolation - Agent 1 should only see medical data
        medical_context = secure_memory.get("patient", session_id=agent1_session.session_id)
        print(f"Medical agent context: {len(medical_context)} items")
        
        # Test LLM integration with security
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from agentic_history.llm_integration import OpenAIInterface
                
                llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
                llm_integration = LLMIntegration(secure_memory, llm_interface)
                
                # Authenticate again for LLM integration
                secure_memory.authenticate("medical_agent", api_key="medical_key_123")
                
                # Chat with secure context
                response = llm_integration.chat(
                    "What are the vital signs indicating potential cardiac issues?",
                    session_id=agent1_session.session_id,
                    system_prompt="You are a medical assistant. Provide professional medical advice."
                )
                
                print(f"Secure LLM Response: {response.content[:100]}...")
                
            except Exception as e:
                print(f"Secure LLM integration failed: {e}")
        else:
            print("Set OPENAI_API_KEY to test secure LLM integration")
        
    except Exception as e:
        print(f"Secure authentication failed: {e}")
    
    print()

def custom_formatting_example():
    """Custom context formatting for different LLMs"""
    print("=== Custom Formatting Example ===")
    
    # Initialize memory
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add some context
    memory.save("User asked about Docker containers", "user")
    memory.save("Docker containers package applications with dependencies", "assistant")
    memory.save("Dockerfiles define container build instructions", "assistant")
    
    # Test different formats
    query = "How do I optimize Docker image size?"
    context = memory.get(query)
    
    formats = [
        (ContextFormat.PLAIN, "Plain Text"),
        (ContextFormat.MARKDOWN, "Markdown"),
        (ContextFormat.JSON, "JSON"),
        (ContextFormat.XML, "XML"),
        (ContextFormat.CHATML, "ChatML")
    ]
    
    for format_type, format_name in formats:
        context_manager = ContextManager(memory, format_type)
        formatted = context_manager.format_context(context, query)
        
        print(f"\n{format_name} Format:")
        print(formatted[:150] + "..." if len(formatted) > 150 else formatted)
    
    print()

if __name__ == "__main__":
    print("Agentic AI Context History - LLM Integration Examples")
    print("=" * 60)
    
    # Run integration examples
    try:
        basic_context_injection_example()
        openai_integration_example()
        anthropic_integration_example()
        session_based_integration_example()
        streaming_integration_example()
        decorator_pattern_example()
        secure_llm_integration_example()
        custom_formatting_example()
        
        print("All LLM integration examples completed!")
        
    except Exception as e:
        print(f"Integration example failed: {e}")
        print("Make sure PostgreSQL is running and memory system is set up.")
        print("Run: docker-compose up -d postgres")
