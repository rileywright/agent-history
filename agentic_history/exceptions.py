"""
Custom exceptions for Agentic AI Context History
Provides specific error types for better error handling
"""


class MemoryError(Exception):
    """Base exception for all memory-related errors"""
    def __init__(self, message: str, error_code: str = None, details: dict = None, original_error: Exception = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}
        self.original_error = original_error
    
    def __str__(self):
        if self.error_code:
            return f"[{self.error_code}] {super().__str__()}"
        return super().__str__()


class DatabaseConnectionError(MemoryError):
    """Raised when database connection fails"""
    def __init__(self, message: str, database_url: str = None, original_error: Exception = None):
        super().__init__(message, "DB_CONNECTION_ERROR")
        self.database_url = database_url
        self.original_error = original_error


class DatabaseSetupError(MemoryError):
    """Raised when database setup/migration fails"""
    def __init__(self, message: str, migration_version: int = None, original_error: Exception = None):
        super().__init__(message, "DB_SETUP_ERROR")
        self.migration_version = migration_version
        self.original_error = original_error


class EmbeddingError(MemoryError):
    """Raised when embedding generation or processing fails"""
    def __init__(self, message: str, model_name: str = None, content: str = None, original_error: Exception = None):
        super().__init__(message, "EMBEDDING_ERROR")
        self.model_name = model_name
        self.content = content
        self.original_error = original_error


class SessionNotFoundError(MemoryError):
    """Raised when a session/conversation is not found"""
    def __init__(self, session_id: str):
        super().__init__(f"Session not found: {session_id}", "SESSION_NOT_FOUND")
        self.session_id = session_id


class MemoryNotFoundError(MemoryError):
    """Raised when a specific memory is not found"""
    def __init__(self, memory_id: str):
        super().__init__(f"Memory not found: {memory_id}", "MEMORY_NOT_FOUND")
        self.memory_id = memory_id


class CacheError(MemoryError):
    """Raised when cache operations fail"""
    def __init__(self, message: str, cache_type: str = None, cache_key: str = None):
        super().__init__(message, "CACHE_ERROR")
        self.cache_type = cache_type
        self.cache_key = cache_key


class SearchError(MemoryError):
    """Raised when search operations fail"""
    def __init__(self, message: str, query: str = None, search_type: str = None, original_error: Exception = None):
        super().__init__(message, "SEARCH_ERROR", original_error=original_error)
        self.query = query
        self.search_type = search_type


class ValidationError(MemoryError):
    """Raised when input validation fails"""
    def __init__(self, message: str, field: str = None, value: str = None):
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field
        self.value = value


class ConfigurationError(MemoryError):
    """Raised when configuration is invalid"""
    def __init__(self, message: str, config_key: str = None):
        super().__init__(message, "CONFIG_ERROR")
        self.config_key = config_key


class TokenLimitError(MemoryError):
    """Raised when context exceeds token limits"""
    def __init__(self, message: str, token_count: int = None, limit: int = None):
        super().__init__(message, "TOKEN_LIMIT_ERROR")
        self.token_count = token_count
        self.limit = limit


class PermissionError(MemoryError):
    """Raised when operation is not permitted"""
    def __init__(self, message: str, operation: str = None, resource: str = None, original_error: Exception = None):
        super().__init__(message, "PERMISSION_ERROR", original_error=original_error)
        self.operation = operation
        self.resource = resource


class AuthenticationError(MemoryError):
    """Raised when agent authentication fails"""
    def __init__(self, message: str, agent_id: str = None, auth_method: str = None):
        super().__init__(message, "AUTHENTICATION_ERROR")
        self.agent_id = agent_id
        self.auth_method = auth_method


class RateLimitError(MemoryError):
    """Raised when rate limits are exceeded"""
    def __init__(self, message: str, limit_type: str = None, retry_after: int = None):
        super().__init__(message, "RATE_LIMIT_ERROR")
        self.limit_type = limit_type
        self.retry_after = retry_after


class ServiceUnavailableError(MemoryError):
    """Raised when external services are unavailable"""
    def __init__(self, message: str, service: str = None):
        super().__init__(message, "SERVICE_UNAVAILABLE")
        self.service = service


# Error handling utilities
def handle_database_error(func):
    """Decorator to handle database errors gracefully"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Convert common database errors to our custom exceptions
            error_msg = str(e).lower()
            
            if 'connection' in error_msg or 'timeout' in error_msg:
                raise DatabaseConnectionError(
                    f"Database connection error: {e}",
                    original_error=e
                )
            elif 'permission' in error_msg or 'access denied' in error_msg:
                raise PermissionError(
                    f"Database permission error: {e}",
                    operation="database_access"
                )
            elif 'syntax' in error_msg or 'invalid' in error_msg:
                raise DatabaseSetupError(
                    f"Database setup error: {e}",
                    original_error=e
                )
            else:
                raise MemoryError(
                    f"Database error: {e}",
                    "DATABASE_ERROR",
                    {"original_error": str(e)}
                )
    return wrapper


def handle_embedding_error(func):
    """Decorator to handle embedding errors gracefully"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            error_msg = str(e).lower()
            
            if 'api' in error_msg or 'key' in error_msg:
                raise EmbeddingError(
                    f"Embedding API error: {e}",
                    original_error=e
                )
            elif 'timeout' in error_msg:
                raise ServiceUnavailableError(
                    f"Embedding service timeout: {e}",
                    service="embedding_api"
                )
            else:
                raise EmbeddingError(
                    f"Embedding processing error: {e}",
                    original_error=e
                )
    return wrapper


def handle_search_error(func):
    """Decorator to handle search errors gracefully"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            raise SearchError(
                f"Search operation failed: {e}",
                original_error=e
            )
    return wrapper


# Error recovery suggestions
ERROR_RECOVERY_SUGGESTIONS = {
    DatabaseConnectionError: [
        "Check if PostgreSQL server is running",
        "Verify database connection string",
        "Check network connectivity",
        "Ensure database exists"
    ],
    DatabaseSetupError: [
        "Check PostgreSQL user permissions",
        "Verify pgvector extension is available",
        "Check disk space",
        "Review migration files"
    ],
    EmbeddingError: [
        "Check embedding API key",
        "Verify internet connection",
        "Check embedding model availability",
        "Review API rate limits"
    ],
    SessionNotFoundError: [
        "Verify session ID is correct",
        "Check if session was deleted",
        "Create new session if needed"
    ],
    CacheError: [
        "Check database connection",
        "Verify cache table exists",
        "Clear cache manually"
    ],
    SearchError: [
        "Check query format",
        "Verify search parameters",
        "Check database indexes"
    ],
    ValidationError: [
        "Review input format",
        "Check required fields",
        "Verify data types"
    ],
    ConfigurationError: [
        "Review configuration file",
        "Check environment variables",
        "Verify configuration format"
    ]
}


def get_recovery_suggestions(error: Exception) -> list:
    """Get recovery suggestions for an error"""
    error_type = type(error)
    return ERROR_RECOVERY_SUGGESTIONS.get(error_type, ["Contact support", "Check logs for details"])


def format_error_message(error: Exception) -> str:
    """Format error message with recovery suggestions"""
    message = str(error)
    
    # Add recovery suggestions if available
    suggestions = get_recovery_suggestions(error)
    if suggestions:
        message += "\n\nSuggested fixes:\n" + "\n".join(f"- {s}" for s in suggestions)
    
    return message
