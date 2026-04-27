"""
Real-world LLM integration examples
Shows practical patterns for common use cases
"""

import os
from agentic_history import Memory, SecureMemory, Permission
from agentic_history.llm_integration import (
    LLMIntegration, ContextManager, ContextFormat, with_context
)

def customer_support_chatbot():
    """Customer support chatbot with conversation history"""
    print("=== Customer Support Chatbot Example ===")
    
    # Initialize memory for customer support
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Create customer session
    session = memory.create_session("Customer Support - John Doe")
    
    # Simulate conversation history
    session.add("customer", "Hi, I'm having trouble with my internet connection")
    session.add("support", "I understand your frustration. Let me help you troubleshoot.")
    session.add("customer", "My Wi-Fi keeps disconnecting every few minutes")
    session.add("support", "Have you tried restarting your router?")
    session.add("customer", "Yes, I've restarted it multiple times")
    session.add("support", "Let me check if there are any outages in your area")
    
    # Create LLM integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # New customer query with full context
            response = llm_integration.chat(
                "The internet is still not working. Can you send a technician?",
                session_id=session.session_id,
                system_prompt="""You are a helpful customer support agent. 
                Be empathetic, reference previous conversation details, 
                and provide specific solutions."""
            )
            
            print("Customer: The internet is still not working. Can you send a technician?")
            print(f"Support Agent: {response.content}")
            
            # Interaction is automatically saved
            updated_session = memory.get_session(session.session_id)
            print(f"\nConversation now has {len(updated_session.get_messages())} messages")
            
        except Exception as e:
            print(f"Customer support integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test customer support example")
    
    print()

def code_assistant():
    """Programming assistant with code context"""
    print("=== Code Assistant Example ===")
    
    # Initialize memory for code assistance
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add programming context
    memory.save("User is working on a Flask web application", "user")
    memory.save("Application needs user authentication system", "user")
    memory.save("Using SQLAlchemy for database operations", "user")
    memory.save("JWT tokens for session management", "assistant")
    memory.save("Flask-Login for user session handling", "assistant")
    memory.save("bcrypt for password hashing", "assistant")
    
    # Create LLM integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-4")
            llm_integration = LLMIntegration(
                memory, llm_interface, 
                context_manager=ContextManager(memory, ContextFormat.MARKDOWN)
            )
            
            # Code-related query
            response = llm_integration.chat(
                "How do I implement password reset functionality in Flask?",
                system_prompt="""You are a Python/Flask expert. 
                Provide complete code examples with explanations.
                Reference the existing tech stack mentioned in context."""
            )
            
            print("Developer: How do I implement password reset functionality in Flask?")
            print(f"Code Assistant: {response.content}")
            
        except Exception as e:
            print(f"Code assistant integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test code assistant example")
    
    print()

def research_assistant():
    """Research assistant with document context"""
    print("=== Research Assistant Example ===")
    
    # Initialize memory for research
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add research context
    memory.save("Research topic: Climate change impacts on agriculture", "user")
    memory.save("Focus on crop yield changes in temperate regions", "user")
    memory.save("Study period: 2010-2020", "user")
    memory.save("Key finding: 15% reduction in wheat yields", "assistant")
    memory.save("Temperature increase of 1.5°C observed", "assistant")
    memory.save("Precipitation patterns shifted by 20%", "assistant")
    memory.save("Adaptation strategies: Crop rotation and drought-resistant varieties", "assistant")
    
    # Create LLM integration
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import AnthropicInterface
            
            llm_interface = AnthropicInterface(api_key, model="claude-3-sonnet")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Research query
            response = llm_integration.chat(
                "What are the economic implications of these agricultural changes?",
                system_prompt="""You are a research analyst specializing in climate economics. 
                Provide data-driven insights and cite relevant studies."""
            )
            
            print("Researcher: What are the economic implications of these agricultural changes?")
            print(f"Analyst: {response.content}")
            
        except Exception as e:
            print(f"Research assistant integration failed: {e}")
    else:
        print("Set ANTHROPIC_API_KEY to test research assistant example")
    
    print()

def multi_agent_collaboration():
    """Multi-agent collaboration with shared context"""
    print("=== Multi-Agent Collaboration Example ===")
    
    # Initialize secure memory
    secure_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    try:
        # Authenticate different agents
        data_scientist = secure_memory.authenticate("data_scientist", api_key="ds_key_123")
        domain_expert = secure_memory.authenticate("domain_expert", api_key="de_key_456")
        
        # Data scientist adds technical context
        ds_session = secure_memory.create_session("ML Model Development")
        ds_session.add("data_scientist", "Building a classification model for customer churn")
        ds_session.add("data_scientist", "Using random forest with 100 estimators")
        ds_session.add("data_scientist", "Accuracy: 85%, Precision: 82%, Recall: 78%")

        # Domain expert adds business context
        domain_expert_session = secure_memory.create_session("Business Requirements")
        domain_expert_session.add("domain_expert", "Customer churn costs company $500K per month")
        domain_expert_session.add("domain_expert", "Retention campaigns have 15% success rate")
        domain_expert_session.add("domain_expert", "High-value customers defined as >$10K annual revenue")
        
        # Grant cross-access for collaboration
        secure_memory.grant_permission("domain_expert", Permission.READ, ds_session.session_id)
        secure_memory.grant_permission("data_scientist", Permission.READ, domain_expert_session.session_id)
        
        # Create LLM integration for data scientist
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from agentic_history.llm_integration import OpenAIInterface
                
                llm_interface = OpenAIInterface(api_key, model="gpt-4")
                llm_integration = LLMIntegration(secure_memory, llm_interface)
                
                # Data scientist gets insights from domain expert
                secure_memory.authenticate("data_scientist", api_key="ds_key_123")
                
                response = llm_integration.chat(
                    "How can I improve the model to focus on high-value customers?",
                    session_id=ds_session.session_id,
                    system_prompt="""You are a senior data scientist. 
                    Consider both technical feasibility and business impact."""
                )
                
                print("Data Scientist: How can I improve the model to focus on high-value customers?")
                print(f"AI Assistant: {response.content[:200]}...")
                
            except Exception as e:
                print(f"Multi-agent collaboration failed: {e}")
        else:
            print("Set OPENAI_API_KEY to test multi-agent example")
            
    except Exception as e:
        print(f"Multi-agent setup failed: {e}")
    
    print()

def educational_tutor():
    """Educational tutor with progressive learning context"""
    print("=== Educational Tutor Example ===")
    
    # Initialize memory for education
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Create student session
    session = memory.create_session("Math Tutoring - Sarah")
    
    # Progressive learning context
    session.add("student", "I'm struggling with algebra equations")
    session.add("tutor", "Let's start with basic linear equations: ax + b = c")
    session.add("student", "I understand 2x + 3 = 7, so x = 2")
    session.add("tutor", "Great! Now try 3x - 5 = 10")
    session.add("student", "3x = 15, so x = 5")
    session.add("tutor", "Perfect! You're ready for quadratic equations")
    session.add("student", "What's the quadratic formula again?")
    session.add("tutor", "x = [-b ± sqrt(b²-4ac)] / 2a")
    
    # Create LLM integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Adaptive tutoring based on progress
            response = llm_integration.chat(
                "Can you give me a practice problem that's not too hard?",
                session_id=session.session_id,
                system_prompt="""You are a patient math tutor. 
                Adapt difficulty based on student's progress.
                Provide step-by-step guidance and encouragement."""
            )
            
            print("Student: Can you give me a practice problem that's not too hard?")
            print(f"Tutor: {response.content}")
            
        except Exception as e:
            print(f"Educational tutor integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test educational tutor example")
    
    print()

def content_recommendation_system():
    """Content recommendation with user preference context"""
    print("=== Content Recommendation Example ===")
    
    # Initialize memory for recommendations
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add user preference context
    memory.save("User enjoys science fiction novels", "user")
    memory.save("Preferred authors: Isaac Asimov, Arthur C. Clarke", "user")
    memory.save("Likes hard sci-fi with realistic physics", "user")
    memory.save("Recently read: 'The Martian' by Andy Weir", "user")
    memory.save("Disliked:过于fantastical elements", "user")
    memory.save("Recommended: 'Project Hail Mary' - similar to The Martian", "assistant")
    memory.save("Recommended: 'The Three-Body Problem' - hard sci-fi", "assistant")
    
    # Create LLM integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-3.5-turbo")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Get personalized recommendation
            response = llm_integration.chat(
                "Can you recommend something new to read?",
                system_prompt="""You are a knowledgeable book recommender. 
                Consider user's preferences and reading history.
                Explain why each recommendation matches their taste."""
            )
            
            print("User: Can you recommend something new to read?")
            print(f"Recommender: {response.content}")
            
        except Exception as e:
            print(f"Content recommendation failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test content recommendation example")
    
    print()

def personal_assistant():
    """Personal assistant with comprehensive life context"""
    print("=== Personal Assistant Example ===")
    
    # Initialize memory for personal assistant
    memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
    
    # Add comprehensive personal context
    memory.save("User works as software engineer at TechCorp", "user")
    memory.save("Daily routine: Gym at 6AM, work 9AM-5PM, dinner 7PM", "user")
    memory.save("Allergic to peanuts and shellfish", "user")
    memory.save("Prefers vegetarian meals on weekdays", "user")
    memory.save("Hobbies: hiking, photography, learning Spanish", "user")
    memory.save("Current project: Learning React for frontend development", "user")
    memory.save("Upcoming vacation to Spain in 2 weeks", "user")
    
    # Create LLM integration
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from agentic_history.llm_integration import OpenAIInterface
            
            llm_interface = OpenAIInterface(api_key, model="gpt-4")
            llm_integration = LLMIntegration(memory, llm_interface)
            
            # Context-aware assistance
            response = llm_integration.chat(
                "What should I pack for my Spain trip?",
                system_prompt="""You are a helpful personal assistant. 
                Consider all known preferences and constraints.
                Provide practical, personalized advice."""
            )
            
            print("User: What should I pack for my Spain trip?")
            print(f"Assistant: {response.content}")
            
        except Exception as e:
            print(f"Personal assistant integration failed: {e}")
    else:
        print("Set OPENAI_API_KEY to test personal assistant example")
    
    print()

if __name__ == "__main__":
    print("Real-World LLM Integration Examples")
    print("=" * 50)
    
    # Run real-world examples
    try:
        customer_support_chatbot()
        code_assistant()
        research_assistant()
        multi_agent_collaboration()
        educational_tutor()
        content_recommendation_system()
        personal_assistant()
        
        print("All real-world examples completed!")
        
    except Exception as e:
        print(f"Real-world example failed: {e}")
        print("Make sure PostgreSQL is running and memory system is set up.")
        print("Run: docker-compose up -d postgres")
