"""
Agentic AI Context History
PostgreSQL-based memory system with semantic search and intelligent caching

Main imports:
- Memory: Main memory interface like Amazon AgentCore
- Session: Session/conversation management
- MemoryConfig: Configuration management
"""

# Core imports
from .memory import Memory, create_memory, connect_memory
from .session import Session
from .config import MemoryConfig, setup_logging, get_default_config
from .database import DatabaseManager, setup_database

# Exceptions
from .exceptions import (
    MemoryError,
    DatabaseConnectionError,
    DatabaseSetupError,
    EmbeddingError,
    SessionNotFoundError,
    MemoryNotFoundError,
    CacheError,
    SearchError,
    ValidationError,
    ConfigurationError,
    TokenLimitError,
    PermissionError,
    RateLimitError,
    ServiceUnavailableError,
    handle_database_error,
    handle_embedding_error,
    handle_search_error,
    get_recovery_suggestions,
    format_error_message
)

# Version
__version__ = "1.0.0"
__author__ = "Agentic AI Team"
__email__ = "team@agentic.ai"

# What gets imported with "from agentic_history import *"
__all__ = [
    # Core classes
    "Memory",
    "Session",
    "MemoryConfig",
    "DatabaseManager",
    
    # Factory functions
    "create_memory",
    "connect_memory",
    "setup_database",
    
    # Configuration
    "setup_logging",
    "get_default_config",
    
    # Exceptions
    "MemoryError",
    "DatabaseConnectionError",
    "DatabaseSetupError",
    "EmbeddingError",
    "SessionNotFoundError",
    "MemoryNotFoundError",
    "CacheError",
    "SearchError",
    "ValidationError",
    "ConfigurationError",
    "TokenLimitError",
    "PermissionError",
    "RateLimitError",
    "ServiceUnavailableError",
    
    # Error handling utilities
    "handle_database_error",
    "handle_embedding_error",
    "handle_search_error",
    "get_recovery_suggestions",
    "format_error_message"
]

# Package metadata
__title__ = "Agentic AI Context History"
__description__ = "PostgreSQL-based memory system for Agentic AI with semantic search"
__url__ = "https://github.com/agentic-ai/agentic-history"
__license__ = "MIT"

# Logging setup
import logging
logging.getLogger(__name__).addHandler(logging.NullHandler())
