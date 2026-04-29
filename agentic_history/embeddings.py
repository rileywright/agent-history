"""
Embedding service for Agentic AI Context History
Handles vector generation and management with pgvector
"""

import hashlib
import logging
import time
from typing import Optional, List, Dict, Any
import numpy as np

from .config import MemoryConfig
from .exceptions import EmbeddingError, ServiceUnavailableError
from .database import DatabaseConnection

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Embedding generation and management service
    
    Supports multiple embedding providers and includes
    caching for frequently used content
    """
    
    def __init__(self, config: MemoryConfig):
        """
        Initialize embedding service
        
        Args:
            config: Memory configuration
        """
        self.config = config
        self.db_manager = None  # Will be set by Memory class
        
        # Initialize embedding provider
        self.provider = self._init_provider()
        
        logger.info(f"Initialized embedding service with provider: {type(self.provider).__name__}")
    
    def set_database_manager(self, db_manager):
        """Set database manager (called by Memory class)"""
        self.db_manager = db_manager
    
    def generate_embedding(self, content: str) -> List[float]:
        """
        Generate embedding for content
        
        Args:
            content: Text content to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not content or not content.strip():
            raise EmbeddingError("Content cannot be empty", content=content)
        
        # Check cache first
        content_hash = hashlib.md5(content.encode()).hexdigest()
        cached_embedding = self._get_cached_embedding(content_hash)
        
        if cached_embedding is not None:
            logger.debug(f"Cache hit for embedding: {content[:50]}...")
            return cached_embedding
        
        # Generate new embedding
        try:
            start_time = time.time()
            embedding = self.provider.generate_embedding(content)
            generation_time = time.time() - start_time
            
            # Validate embedding
            if len(embedding) != self.config.embedding_dimension:
                raise EmbeddingError(
                    f"Embedding dimension mismatch: expected {self.config.embedding_dimension}, got {len(embedding)}",
                    model_name=self.config.embedding_model
                )
            
            # Cache embedding
            self._cache_embedding(content_hash, embedding, content)
            
            logger.debug(f"Generated embedding in {generation_time:.3f}s")
            return embedding
            
        except Exception as e:
            if isinstance(e, EmbeddingError):
                raise
            else:
                raise EmbeddingError(
                    f"Failed to generate embedding: {e}",
                    model_name=self.config.embedding_model,
                    content=content[:100] + "..." if len(content) > 100 else content,
                    original_error=e
                )
    
    def generate_batch_embeddings(self, contents: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple contents
        
        Args:
            contents: List of text contents to embed
            
        Returns:
            List of embedding vectors
        """
        if not contents:
            return []
        
        # Check cache for all contents
        embeddings = []
        uncached_contents = []
        uncached_indices = []
        
        for i, content in enumerate(contents):
            content_hash = hashlib.md5(content.encode()).hexdigest()
            cached_embedding = self._get_cached_embedding(content_hash)
            
            if cached_embedding is not None:
                embeddings.append(cached_embedding)
            else:
                embeddings.append(None)  # Placeholder
                uncached_contents.append(content)
                uncached_indices.append(i)
        
        # Generate embeddings for uncached content
        if uncached_contents:
            try:
                batch_embeddings = self.provider.generate_batch_embeddings(uncached_contents)
                
                # Update placeholders and cache results
                for i, (content, embedding) in enumerate(zip(uncached_contents, batch_embeddings)):
                    original_index = uncached_indices[i]
                    embeddings[original_index] = embedding
                    
                    # Cache embedding
                    content_hash = hashlib.md5(content.encode()).hexdigest()
                    self._cache_embedding(content_hash, embedding, content)
                
                logger.info(f"Generated {len(batch_embeddings)} batch embeddings")
                
            except Exception as e:
                raise EmbeddingError(
                    f"Failed to generate batch embeddings: {e}",
                    model_name=self.config.embedding_model,
                    original_error=e
                )
        
        return embeddings
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score between 0 and 1
        """
        try:
            # Convert to numpy arrays
            vec1 = np.array(embedding1, dtype=np.float32)
            vec2 = np.array(embedding2, dtype=np.float32)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            raise EmbeddingError(f"Failed to calculate similarity: {e}", original_error=e)
    
    def get_embedding_stats(self) -> Dict[str, Any]:
        """
        Get embedding service statistics
        
        Returns:
            Dictionary with embedding statistics
        """
        stats = {
            'provider': type(self.provider).__name__,
            'model': self.config.embedding_model,
            'dimension': self.config.embedding_dimension
        }
        
        if self.db_manager:
            try:
                with DatabaseConnection(self.db_manager) as conn:
                    with conn.cursor() as cursor:
                        # Cache statistics
                        cursor.execute("SELECT COUNT(*) FROM embedding_cache")
                        stats['cache_size'] = cursor.fetchone()[0]
                        
                        cursor.execute("SELECT COALESCE(SUM(usage_count), 0) FROM embedding_cache")
                        stats['total_usage'] = cursor.fetchone()[0]
                        
                        # Embedding statistics
                        cursor.execute("SELECT COUNT(*) FROM embeddings")
                        stats['total_embeddings'] = cursor.fetchone()[0]
                        
            except Exception as e:
                logger.error(f"Failed to get embedding stats: {e}")
        
        return stats
    
    # Private methods
    
    def _init_provider(self):
        """Initialize embedding provider based on configuration"""
        model_name = self.config.embedding_model.lower()
        
        if 'openai' in model_name or 'ada' in model_name:
            return OpenAIEmbeddingProvider(self.config)
        elif 'sentence' in model_name or 'transformer' in model_name:
            return SentenceTransformerProvider(self.config)
        elif 'dummy' in model_name:
            return DummyEmbeddingProvider(self.config)
        else:
            # Default to OpenAI
            return OpenAIEmbeddingProvider(self.config)
    
    def _get_cached_embedding(self, content_hash: str) -> Optional[List[float]]:
        """Get cached embedding by content hash"""
        if not self.db_manager or not self.config.cache_enabled:
            return None
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT embedding FROM embedding_cache 
                        WHERE content_hash = %s
                    """, (content_hash,))
                    
                    result = cursor.fetchone()
                    if result:
                        # Update usage count
                        cursor.execute("""
                            UPDATE embedding_cache 
                            SET usage_count = usage_count + 1, last_used = NOW()
                            WHERE content_hash = %s
                        """, (content_hash,))
                        conn.commit()
                        
                        # Convert from PostgreSQL vector to list
                        embedding = result[0]
                        if hasattr(embedding, '__iter__'):
                            return list(embedding)
                        else:
                            # Handle different pgvector client formats
                            return [float(x) for x in str(embedding).strip('[]').split(',')]
                    
                    return None
                    
        except Exception as e:
            logger.warning(f"Failed to get cached embedding: {e}")
            return None
    
    def _cache_embedding(self, content_hash: str, embedding: List[float], content: str):
        """Cache embedding for future use"""
        if not self.db_manager or not self.config.cache_enabled:
            return
        
        try:
            with DatabaseConnection(self.db_manager) as conn:
                with conn.cursor() as cursor:
                    # Insert or update cache
                    vector_str = f"[{','.join(map(str, embedding))}]"
                    cursor.execute("""
                        INSERT INTO embedding_cache 
                        (content_hash, embedding, model_name, token_count, usage_count, last_accessed)
                        VALUES (%s, %s::vector, %s, %s, 1, NOW())
                        ON CONFLICT (content_hash) 
                        DO UPDATE SET 
                            usage_count = embedding_cache.usage_count + 1,
                            last_accessed = NOW()
                    """, (content_hash, vector_str, self.config.embedding_model, len(content) // 4))
                    
                    conn.commit()
                    logger.debug(f"Cached embedding for content hash: {content_hash[:16]}...")
                    
        except Exception as e:
            logger.warning(f"Failed to cache embedding: {e}")


# Embedding Provider Classes

class EmbeddingProvider:
    """Base class for embedding providers"""
    
    def __init__(self, config: MemoryConfig):
        self.config = config
    
    def generate_embedding(self, content: str) -> List[float]:
        """Generate embedding for single content"""
        raise NotImplementedError
    
    def generate_batch_embeddings(self, contents: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple contents"""
        # Default implementation - generate one by one
        return [self.generate_embedding(content) for content in contents]


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI embedding provider"""
    
    def __init__(self, config: MemoryConfig):
        super().__init__(config)
        
        try:
            import openai
            self.client = openai.OpenAI(api_key=config.embedding_api_key)
        except ImportError:
            raise EmbeddingError("OpenAI package not installed. Install with: pip install openai")
        except Exception as e:
            raise EmbeddingError(f"Failed to initialize OpenAI client: {e}", original_error=e)
    
    def generate_embedding(self, content: str) -> List[float]:
        """Generate embedding using OpenAI API"""
        try:
            response = self.client.embeddings.create(
                model=self.config.embedding_model,
                input=content
            )
            
            embedding = response.data[0].embedding
            return embedding
            
        except Exception as e:
            if "rate" in str(e).lower():
                raise ServiceUnavailableError(f"OpenAI rate limit exceeded: {e}", service="openai")
            elif "key" in str(e).lower():
                raise EmbeddingError(f"OpenAI API key error: {e}", original_error=e)
            else:
                raise EmbeddingError(f"OpenAI API error: {e}", original_error=e)
    
    def generate_batch_embeddings(self, contents: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenAI batch API"""
        try:
            response = self.client.embeddings.create(
                model=self.config.embedding_model,
                input=contents
            )
            
            embeddings = [data.embedding for data in response.data]
            return embeddings
            
        except Exception as e:
            # Fall back to individual generation if batch fails
            logger.warning(f"Batch embedding failed, falling back to individual generation: {e}")
            return super().generate_batch_embeddings(contents)


class SentenceTransformerProvider(EmbeddingProvider):
    """Sentence Transformers embedding provider (local)"""
    
    def __init__(self, config: MemoryConfig):
        super().__init__(config)
        
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(config.embedding_model)
        except ImportError:
            raise EmbeddingError("sentence-transformers package not installed. Install with: pip install sentence-transformers")
        except Exception as e:
            raise EmbeddingError(f"Failed to load sentence transformer model: {e}", original_error=e)
    
    def generate_embedding(self, content: str) -> List[float]:
        """Generate embedding using sentence transformers"""
        try:
            embedding = self.model.encode(content, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            raise EmbeddingError(f"Sentence transformer error: {e}", original_error=e)
    
    def generate_batch_embeddings(self, contents: List[str]) -> List[List[float]]:
        """Generate embeddings using sentence transformers batch processing"""
        try:
            embeddings = self.model.encode(contents, convert_to_numpy=True)
            return embeddings.tolist()
        except Exception as e:
            raise EmbeddingError(f"Sentence transformer batch error: {e}", original_error=e)


class DummyEmbeddingProvider(EmbeddingProvider):
    """Dummy embedding provider for testing"""
    
    def __init__(self, config: MemoryConfig):
        super().__init__(config)
        np.random.seed(42)  # For reproducible results
    
    def generate_embedding(self, content: str) -> List[float]:
        """Generate dummy embedding based on content hash"""
        # Generate deterministic but pseudo-random embedding based on content
        content_hash = hashlib.md5(content.encode()).hexdigest()
        seed = int(content_hash[:8], 16)  # Use first 8 chars as seed
        
        rng = np.random.RandomState(seed)
        embedding = rng.random(self.config.embedding_dimension)
        
        # Normalize to unit vector
        embedding = embedding / np.linalg.norm(embedding)
        
        return embedding.tolist()
    
    def generate_batch_embeddings(self, contents: List[str]) -> List[List[float]]:
        """Generate dummy embeddings for multiple contents"""
        return [self.generate_embedding(content) for content in contents]
