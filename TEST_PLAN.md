# Agentic AI Context History - Test Plan

## Overview

This test plan provides step-by-step instructions to validate the complete functionality of the Agentic AI Context History system, from setup to advanced features.

## Phase 1: Setup Process Testing

### Prerequisites Checklist

Before starting, ensure you have:
- [ ] Python 3.9+ installed (3.13 recommended)
- [ ] Docker and Docker Compose installed
- [ ] Git installed
- [ ] PostgreSQL client tools (psql) installed
- [ ] At least 4GB RAM available
- [ ] 2GB+ free disk space

### Test 1.1: Environment Setup

**Objective**: Verify the development environment is properly configured

**Steps**:
1. Clone the repository:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">git clone https://github.com/agentic-ai/agentic-history.git
   cd agentic-history</pre>
   </div>

2. Check Python version:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">python --version
   # Should be 3.9 or higher (3.13 recommended)</pre>
   </div>

3. Verify Docker installation:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">docker --version
   docker-compose --version</pre>
   </div>

4. Check available disk space:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">df -h
   # Ensure at least 2GB free space</pre>
   </div>

**Expected Results**:
- All commands execute without errors
- Python version is 3.9+ (3.13 recommended for best performance)
- Docker is running and accessible
- Sufficient disk space available

### Test 1.2: Database Setup

**Objective**: Verify PostgreSQL with pgvector starts correctly

**Steps**:
1. Start PostgreSQL container:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">docker-compose up -d postgres</pre>
   </div>

2. Wait for database to be ready (30 seconds):
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">sleep 30</pre>
   </div>

3. Check container status:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">docker-compose ps postgres
   # Should show "Up" status</pre>
   </div>

4. Test database connection:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">docker-compose exec postgres psql -U postgres -d ai_memory -c "SELECT version();"</pre>
   </div>

5. Verify pgvector extension:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">docker-compose exec postgres psql -U postgres -d ai_memory -c "SELECT * FROM pg_extension WHERE extname = 'vector';"</pre>
   </div>

**Expected Results**:
- PostgreSQL container starts successfully
- Database connection works
- pgvector extension is installed

### Test 1.3: Python Package Installation

**Objective**: Verify the package installs correctly with all dependencies

**Steps**:
1. Create virtual environment:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate</pre>
   </div>

2. Install the package:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">pip install -e .</pre>
   </div>

3. Verify installation:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">python -c "import agentic_history; print('Package imported successfully')"</pre>
   </div>

4. Check optional dependencies:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">pip install agentic-history[openai,anthropic,local-embeddings]</pre>
   </div>

5. Test all imports:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
   <pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">python -c "
   from agentic_history import Memory, SecureMemory
   from agentic_history.llm_integration import LLMIntegration
   from agentic_history.security import SecurityManager
   print('All imports successful')
   "</pre>
   </div>

**Expected Results**:
- Package installs without errors
- All core modules import successfully
- Optional dependencies install correctly

### Test 1.4: Database Schema Migration

**Objective**: Verify database schema is created correctly

**Steps**:
1. Run initial schema migration:
   ```bash
   docker-compose exec postgres psql -U postgres -d ai_memory -f migrations/001_initial_schema.sql
   ```

2. Run security schema migration:
   ```bash
   docker-compose exec postgres psql -U postgres -d ai_memory -f migrations/002_security_schema.sql
   ```

3. Verify tables exist:
   ```bash
   docker-compose exec postgres psql -U postgres -d ai_memory -c "\dt"
   ```

4. Check specific tables:
   ```bash
   docker-compose exec postgres psql -U postgres -d ai_memory -c "\d sessions"
   docker-compose exec postgres psql -U postgres -d ai_memory -c "\d memories"
   docker-compose exec postgres psql -U postgres -d ai_memory -c "\d embeddings"
   docker-compose exec postgres psql -U postgres -d ai_memory -c "\d agents"
   ```

5. Verify schema version:
   ```bash
   docker-compose exec postgres psql -U postgres -d ai_memory -c "SELECT * FROM schema_version ORDER BY version DESC;"
   ```

**Expected Results**:
- All migrations execute without errors
- All required tables are created
- Schema version table shows version 2

### Test 1.5: Basic Configuration

**Objective**: Verify configuration system works

**Steps**:
1. Test environment variables:
   ```bash
   export AI_MEMORY_DB_URL="postgresql://postgres:postgres@localhost:5432/ai_memory"
   export AI_MEMORY_CONTEXT_WINDOW="2000"
   export AI_MEMORY_SIMILARITY_THRESHOLD="0.8"
   ```

2. Test configuration loading:
   ```bash
   python -c "
   from agentic_history import Memory
   memory = Memory()
   print(f'Context window: {memory.config.context_window}')
   print(f'Similarity threshold: {memory.config.similarity_threshold}')
   "
   ```

3. Test configuration validation:
   ```bash
   python -c "
   from agentic_history import Memory
   try:
       memory = Memory(similarity_threshold=1.5)  # Invalid value
       print('ERROR: Should have failed validation')
   except ValueError as e:
       print(f'Validation working: {e}')
   "
   ```

**Expected Results**:
- Environment variables are loaded correctly
- Configuration validation works
- Invalid values are rejected

## Phase 2: Basic Functionality Testing

### Test 2.1: Memory Operations

**Objective**: Verify basic memory save and retrieve operations

**Steps**:
1. Create test script `test_basic_memory.py`:
   <div style="background-color: #2d2d2d; padding: 15px; border-radius: 5px; margin: 10px 0;">
<pre style="color: #f8f8f2; background: none; margin: 0; padding: 0; font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace; font-size: 14px; line-height: 1.4;">   from agentic_history import Memory
   
   # Initialize memory
   memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   
   # Test save operations
   memory_id1 = memory.save("User asked about Python errors", "user")
   memory_id2 = memory.save("Python has try-except blocks for error handling", "assistant")
   memory_id3 = memory.save("Use specific exception types like ValueError", "assistant")
   
   print(f"Saved memories: {memory_id1}, {memory_id2}, {memory_id3}")
   
   # Test retrieve operations
   context = memory.get("Python errors", limit=5)
   print(f"Retrieved {len(context)} memories:")
   for i, mem in enumerate(context, 1):
       print(f"{i}. {mem}")
   
   # Test session creation
   session = memory.create_session("Python Programming")
   session.add("user", "How do I handle file operations?")
   session.add("assistant", "Use try-except with file operations")
   
   session_context = session.get_context("file")
   print(f"Session context: {session_context}")
   
   print("Basic memory test completed successfully!")
   ```

2. Run the test:
   ```bash
   python test_basic_memory.py
   ```

**Expected Results**:
- Memory IDs are returned successfully
- Context retrieval returns relevant memories
- Session operations work correctly
- No errors occur

### Test 2.2: Search Functionality

**Objective**: Verify search capabilities work correctly

**Steps**:
1. Create test script `test_search.py`:
   ``   from agentic_history import Memory
   
   memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   
   # Add test data
   memory.save("React hooks allow state in functional components", "assistant")
   memory.save("useState is for managing component state", "assistant")
   memory.save("useEffect handles side effects", "assistant")
   memory.save("Python decorators modify function behavior", "assistant")
   memory.save("Flask is a Python web framework", "assistant")
   
   # Test semantic search
   results = memory.search("React hooks")
   print(f"React search results: {len(results)}")
   for result in results:
       print(f"- {result['content'][:50]}... (similarity: {result.get('similarity_score', 'N/A')})")
   
   # Test keyword search
   results = memory.search("Python", search_type="keyword")
   print(f"\nPython keyword search: {len(results)}")
   for result in results:
       print(f"- {result['content'][:50]}... (score: {result.get('keyword_score', 'N/A')})")
   
   print("Search test completed successfully!")
   ```

2. Run the test:
   ```bash
   python test_search.py
   ```

**Expected Results**:
- Semantic search returns relevant React results
- Keyword search returns relevant Python results
- Search scores are calculated correctly

### Test 2.3: Security Features

**Objective**: Verify agent authentication and access control

**Steps**:
1. Create test script `test_security.py`:
   ``   from agentic_history import SecureMemory, Permission
   
   # Test agent authentication
   secure_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   agent1 = secure_memory.authenticate("test_agent_1", api_key="test_key_123")
   agent2 = secure_memory.authenticate("test_agent_2", api_key="test_key_456")
   
   print(f"Authenticated agents: {agent1.agent_id}, {agent2.agent_id}")
   
   # Test data isolation
   memory_id1 = secure_memory.save("Agent 1 private data", "user")
   memory_id2 = secure_memory.save("Agent 2 private data", "user")
   
   # Test permission management
   secure_memory.grant_permission("test_agent_2", Permission.READ)
   
   # Test access control
   try:
       context = secure_memory.get("private data")
       print(f"Retrieved {len(context)} memories")
   except Exception as e:
       print(f"Access control working: {e}")
   
   print("Security test completed successfully!")
   ```

2. Run the test:
   ```bash
   python test_security.py
   ```

**Expected Results**:
- Agents authenticate successfully
- Data isolation works between agents
- Permission system functions correctly

## Phase 3: LLM Integration Testing

### Test 3.1: LLM Integration Setup

**Objective**: Verify LLM integration works with different providers

**Steps**:
1. Set up API keys (use test keys or skip if not available):
   ```bash
   export OPENAI_API_KEY="your-test-key"
   export ANTHROPIC_API_KEY="your-test-key"
   ```

2. Create test script `test_llm_integration.py`:
   ``   from agentic_history import Memory
   from agentic_history.llm_integration import LLMIntegration, OpenAIInterface
   
   # Add context
   memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   memory.save("User asked about React hooks", "user")
   memory.save("React hooks allow state management in functional components", "assistant")
   memory.save("useState is the most commonly used hook", "assistant")
   
   # Test LLM integration (mock if no API key)
   try:
       llm_interface = OpenAIInterface("test-key", "gpt-3.5-turbo")
       llm_integration = LLMIntegration(memory, llm_interface)
       
       # This would normally call the API, but we'll test the structure
       print("LLM integration setup successful")
       
   except Exception as e:
       print(f"LLM integration test (expected without valid API key): {e}")
   
   print("LLM integration test completed!")
   ```

3. Run the test:
   ```bash
   python test_llm_integration.py
   ```

**Expected Results**:
- LLM integration structure works correctly
- Context is properly formatted for LLM consumption
- Error handling works without valid API keys

## Phase 4: Performance Testing

### Test 4.1: Performance Benchmarks

**Objective**: Verify system performance under load

**Steps**:
1. Create performance test script `test_performance.py`:
   ``   import time
   from agentic_history import Memory
   
   memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   
   # Test bulk insert performance
   start_time = time.time()
   for i in range(100):
       memory.save(f"Test message {i}", "user")
   insert_time = time.time() - start_time
   
   print(f"Inserted 100 memories in {insert_time:.2f} seconds")
   
   # Test search performance
   start_time = time.time()
   for i in range(10):
       context = memory.get(f"Test message {i}")
   search_time = time.time() - start_time
   
   print(f"Performed 10 searches in {search_time:.2f} seconds")
   
   # Test caching performance
   start_time = time.time()
   for i in range(10):
       context = memory.get("Test message 1")  # Same query, should use cache
   cache_time = time.time() - start_time
   
   print(f"Performed 10 cached searches in {cache_time:.2f} seconds")
   
   print("Performance test completed!")
   ```

2. Run the test:
   ```bash
   python test_performance.py
   ```

**Expected Results**:
- Bulk inserts complete in reasonable time (< 10 seconds for 100 items)
- Search queries complete quickly (< 1 second per query)
- Cached searches are significantly faster than first search

## Phase 5: Integration Testing

### Test 5.1: End-to-End Workflow

**Objective**: Verify complete workflow from setup to LLM integration

**Steps**:
1. Create comprehensive test script `test_e2e.py`:
   ``   from agentic_history import Memory, SecureMemory, Permission
   from agentic_history.llm_integration import LLMIntegration
   
   # 1. Setup memory system
   memory = Memory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   
   # 2. Add realistic conversation data
   session = memory.create_session("Customer Support - Technical Issue")
   session.add("customer", "My application is crashing when I try to save data")
   session.add("support", "I understand you're experiencing crashes during data saving")
   session.add("customer", "Yes, specifically when saving large files")
   session.add("support", "That sounds like a memory issue. Let me check your system specs")
   
   # 3. Test context retrieval
   context = memory.get("crashing", session_id=session.session_id)
   print(f"Retrieved {len(context)} context items")
   
   # 4. Test security setup
   secure_memory = SecureMemory(database_url="postgresql://postgres:postgres@localhost:5432/ai_memory")
   agent = secure_memory.authenticate("support_agent", api_key="support_key_123")
   
   # 5. Test LLM integration structure
   try:
       from agentic_history.llm_integration import OpenAIInterface
       llm_interface = OpenAIInterface("test-key", "gpt-3.5-turbo")
       llm_integration = LLMIntegration(secure_memory, llm_interface)
       print("LLM integration ready")
   except Exception as e:
       print(f"LLM integration structure verified: {e}")
   
   # 6. Test statistics
   stats = memory.get_stats()
   print(f"System stats: {stats}")
   
   print("End-to-end test completed successfully!")
   ```

2. Run the test:
   ```bash
   python test_e2e.py
   ```

**Expected Results**:
- Complete workflow executes without errors
- All components work together correctly
- System statistics are accurate

## Phase 6: Cleanup and Validation

### Test 6.1: System Cleanup

**Objective**: Verify cleanup processes work correctly

**Steps**:
1. Test database cleanup:
   ```bash
   # Test cache cleanup
   python -c "
   from agentic_history import Memory
   memory = Memory(database_url='postgresql://postgres:postgres@localhost:5432/ai_memory')
   cleaned = memory.cleanup()
   print(f'Cleaned {cleaned} cache entries')
   "
   ```

2. Test container cleanup:
   ```bash
   docker-compose down
   docker system prune -f
   ```

3. Verify cleanup:
   ```bash
   docker-compose ps
   # Should show no running containers
   ```

**Expected Results**:
- Cache cleanup works correctly
- Containers stop and remove cleanly
- System is left in clean state

## Test Results Tracking

### Test Results Template
</pre>
</div>
Test Phase: [Phase Name]
Test Case: [Test Number].[Test Name]
Status: [PASS/FAIL/SKIP]
Execution Time: [X seconds]
Notes: [Any observations or issues]</pre>
</div>

### Acceptance Criteria

The system is considered ready when:
- [ ] All Phase 1 tests pass (Setup)
- [ ] All Phase 2 tests pass (Basic Functionality)
- [ ] All Phase 3 tests pass (LLM Integration)
- [ ] Phase 4 performance meets requirements
- [ ] All Phase 5 tests pass (Integration)
- [ ] Phase 6 cleanup works correctly

## Troubleshooting Guide

### Common Issues

1. **PostgreSQL Connection Failed**
   - Check if Docker is running
   - Verify port 5432 is available
   - Check database name and credentials

2. **pgvector Extension Not Found**
   - Ensure PostgreSQL version is 14+
   - Verify pgvector image is used
   - Check extension installation

3. **Import Errors**
   - Verify virtual environment is activated
   - Check package installation
   - Verify Python version compatibility

4. **Permission Denied Errors**
   - Check Docker permissions
   - Verify database user permissions
   - Check file system permissions

### Getting Help

If tests fail:
1. Check the troubleshooting guide above
2. Review error messages carefully
3. Check logs: `docker-compose logs postgres`
4. Verify all prerequisites are met
5. Create an issue with detailed error information

---

**Next Steps**: After completing Phase 1 (Setup Testing), proceed to Phase 2 (Basic Functionality Testing) to validate core features work correctly.
