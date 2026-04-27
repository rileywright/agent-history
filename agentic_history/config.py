"""
Configuration management for Agentic AI Context History
Handles environment variables, defaults, and settings validation
"""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class MemoryConfig:
    """Configuration for the Memory system"""
    
    # Database Configuration
    database_url: str = field(default_factory=lambda: os.getenv('AI_MEMORY_DB_URL', 'postgresql://localhost/ai_memory'))
    
    # Context Management
    context_window: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_CONTEXT_WINDOW', '4000')))
    similarity_threshold: float = field(default_factory=lambda: float(os.getenv('AI_MEMORY_SIMILARITY_THRESHOLD', '0.7')))
    max_memories_per_query: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_MAX_MEMORIES_PER_QUERY', '10')))
    
    # Embedding Settings
    embedding_model: str = field(default_factory=lambda: os.getenv('AI_MEMORY_EMBEDDING_MODEL', 'text-embedding-ada-002'))
    embedding_dimension: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_EMBEDDING_DIMENSION', '1536')))
    embedding_api_key: Optional[str] = field(default_factory=lambda: os.getenv('AI_MEMORY_EMBEDDING_API_KEY'))
    
    # Performance Settings
    cache_enabled: bool = field(default_factory=lambda: os.getenv('AI_MEMORY_CACHE_ENABLED', 'true').lower() == 'true')
    connection_pool_size: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_POOL_SIZE', '10')))
    
    # Cache TTL Settings (in seconds)
    context_cache_ttl: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_CONTEXT_CACHE_TTL', '3600')))  # 1 hour
    similarity_cache_ttl: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_SIMILARITY_CACHE_TTL', '1800')))  # 30 minutes
    embedding_cache_ttl: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_EMBEDDING_CACHE_TTL', '2592000')))  # 30 days
    
    # Cleanup Settings
    auto_cleanup: bool = field(default_factory=lambda: os.getenv('AI_MEMORY_AUTO_CLEANUP', 'true').lower() == 'true')
    retention_days: int = field(default_factory=lambda: int(os.getenv('AI_MEMORY_RETENTION_DAYS', '30')))
    
    # Search Settings
    default_search_type: str = field(default_factory=lambda: os.getenv('AI_MEMORY_DEFAULT_SEARCH_TYPE', 'semantic'))
    enable_keyword_search: bool = field(default_factory=lambda: os.getenv('AI_MEMORY_ENABLE_KEYWORD_SEARCH', 'true').lower() == 'true')
    
    # Logging
    log_level: str = field(default_factory=lambda: os.getenv('AI_MEMORY_LOG_LEVEL', 'INFO'))
    enable_query_logging: bool = field(default_factory=lambda: os.getenv('AI_MEMORY_ENABLE_QUERY_LOGGING', 'false').lower() == 'true')
    
    def __post_init__(self):
        """Validate configuration after initialization"""
        self._validate()
    
    def _validate(self):
        """Validate configuration values"""
        # Validate database URL
        if not self.database_url:
            raise ValueError("database_url is required")
        
        if not self.database_url.startswith('postgresql://'):
            raise ValueError("Only PostgreSQL databases are supported")
        
        # Validate numeric values
        if self.context_window <= 0:
            raise ValueError("context_window must be positive")
        
        if not 0 <= self.similarity_threshold <= 1:
            raise ValueError("similarity_threshold must be between 0 and 1")
        
        if self.max_memories_per_query <= 0:
            raise ValueError("max_memories_per_query must be positive")
        
        if self.embedding_dimension <= 0:
            raise ValueError("embedding_dimension must be positive")
        
        if self.connection_pool_size <= 0:
            raise ValueError("connection_pool_size must be positive")
        
        # Validate search type
        valid_search_types = ['semantic', 'keyword', 'hybrid']
        if self.default_search_type not in valid_search_types:
            raise ValueError(f"default_search_type must be one of {valid_search_types}")
        
        # Validate log level
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.log_level.upper() not in valid_log_levels:
            raise ValueError(f"log_level must be one of {valid_log_levels}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'database_url': self.database_url,
            'context_window': self.context_window,
            'similarity_threshold': self.similarity_threshold,
            'max_memories_per_query': self.max_memories_per_query,
            'embedding_model': self.embedding_model,
            'embedding_dimension': self.embedding_dimension,
            'cache_enabled': self.cache_enabled,
            'connection_pool_size': self.connection_pool_size,
            'context_cache_ttl': self.context_cache_ttl,
            'similarity_cache_ttl': self.similarity_cache_ttl,
            'embedding_cache_ttl': self.embedding_cache_ttl,
            'auto_cleanup': self.auto_cleanup,
            'retention_days': self.retention_days,
            'default_search_type': self.default_search_type,
            'enable_keyword_search': self.enable_keyword_search,
            'log_level': self.log_level,
            'enable_query_logging': self.enable_query_logging
        }
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'MemoryConfig':
        """Create configuration from dictionary"""
        return cls(**config_dict)
    
    @classmethod
    def from_file(cls, config_file: str) -> 'MemoryConfig':
        """Load configuration from JSON file"""
        import json
        with open(config_file, 'r') as f:
            config_dict = json.load(f)
        return cls.from_dict(config_dict)
    
    def save_to_file(self, config_file: str):
        """Save configuration to JSON file"""
        import json
        with open(config_file, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    def get_cache_ttl(self, cache_type: str) -> int:
        """Get TTL for specific cache type"""
        ttl_map = {
            'context': self.context_cache_ttl,
            'similarity': self.similarity_cache_ttl,
            'embedding': self.embedding_cache_ttl
        }
        return ttl_map.get(cache_type, self.context_cache_ttl)
    
    def is_cache_enabled(self, cache_type: str = None) -> bool:
        """Check if caching is enabled for specific type or globally"""
        if not self.cache_enabled:
            return False
        
        # Currently all cache types follow the global setting
        # Can be extended for per-type configuration
        return True


def setup_logging(config: MemoryConfig):
    """Setup logging based on configuration"""
    log_level = getattr(logging, config.log_level.upper())
    
    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Set specific logger level for this package
    package_logger = logging.getLogger('agentic_history')
    package_logger.setLevel(log_level)
    
    # Disable verbose logging from dependencies
    if log_level > logging.DEBUG:
        logging.getLogger('psycopg2').setLevel(logging.WARNING)
        logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    logger.info(f"Logging configured at level: {config.log_level}")


def get_default_config() -> MemoryConfig:
    """Get default configuration"""
    return MemoryConfig()


def load_config_from_env() -> MemoryConfig:
    """Load configuration from environment variables"""
    return MemoryConfig()


def validate_database_connection(database_url: str) -> bool:
    """Validate that we can connect to the database"""
    try:
        import psycopg2
        conn = psycopg2.connect(database_url)
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Database connection validation failed: {e}")
        return False


def print_config_summary(config: MemoryConfig):
    """Print a summary of the current configuration"""
    print("=== Agentic AI Context History Configuration ===")
    print(f"Database URL: {config.database_url}")
    print(f"Context Window: {config.context_window} tokens")
    print(f"Similarity Threshold: {config.similarity_threshold}")
    print(f"Max Memories per Query: {config.max_memories_per_query}")
    print(f"Embedding Model: {config.embedding_model}")
    print(f"Embedding Dimension: {config.embedding_dimension}")
    print(f"Cache Enabled: {config.cache_enabled}")
    print(f"Connection Pool Size: {config.connection_pool_size}")
    print(f"Auto Cleanup: {config.auto_cleanup}")
    print(f"Retention Days: {config.retention_days}")
    print(f"Default Search Type: {config.default_search_type}")
    print(f"Log Level: {config.log_level}")
    print("===============================================")
