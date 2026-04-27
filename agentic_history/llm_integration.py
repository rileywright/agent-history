"""
LLM Integration Patterns for Agentic AI Context History
Provides LLM-agnostic interfaces and common integration patterns
"""

import logging
from typing import List, Dict, Any, Optional, Callable, Union
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from .memory import Memory, Session
from .secure_memory import SecureMemory
from .exceptions import MemoryError

logger = logging.getLogger(__name__)


class ContextFormat(Enum):
    """Context formatting styles for different LLMs"""
    PLAIN = "plain"
    MARKDOWN = "markdown"
    JSON = "json"
    XML = "xml"
    CHATML = "chatml"


@dataclass
class ContextMessage:
    """Structured context message for LLM consumption"""
    role: str  # 'user', 'assistant', 'system', 'context'
    content: str
    metadata: Dict[str, Any] = None


@dataclass
class LLMRequest:
    """Standardized LLM request structure"""
    prompt: str
    messages: List[ContextMessage]
    context: List[str]
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    metadata: Dict[str, Any] = None


@dataclass
class LLMResponse:
    """Standardized LLM response structure"""
    content: str
    model: str
    usage: Dict[str, Any] = None
    metadata: Dict[str, Any] = None


class LLMInterface(ABC):
    """Abstract base class for LLM integrations"""
    
    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate response from LLM"""
        pass
    
    @abstractmethod
    def generate_stream(self, request: LLMRequest):
        """Generate streaming response from LLM"""
        pass


class ContextManager:
    """
    Context manager for LLM integration
    
    Handles context retrieval, formatting, and injection
    for seamless LLM integration
    """
    
    def __init__(self, memory: Union[Memory, SecureMemory], 
                 context_format: ContextFormat = ContextFormat.PLAIN,
                 max_context_tokens: int = 4000):
        """
        Initialize context manager
        
        Args:
            memory: Memory instance (secure or regular)
            context_format: Formatting style for context
            max_context_tokens: Maximum tokens in context
        """
        self.memory = memory
        self.context_format = context_format
        self.max_context_tokens = max_context_tokens
        
        logger.info(f"Context manager initialized with {context_format.value} format")
    
    def get_context_for_query(self, query: str, session_id: str = None, 
                            limit: int = 10) -> List[str]:
        """
        Get relevant context for a query
        
        Args:
            query: Search query
            session_id: Optional session ID
            limit: Maximum context items
            
        Returns:
            List of context strings
        """
        return self.memory.get(query, limit, session_id)
    
    def format_context(self, context: List[str], query: str = None) -> str:
        """
        Format context for LLM consumption
        
        Args:
            context: List of context strings
            query: Optional original query
            
        Returns:
            Formatted context string
        """
        if not context:
            return ""
        
        if self.context_format == ContextFormat.PLAIN:
            return "\n".join(f"- {item}" for item in context)
        
        elif self.context_format == ContextFormat.MARKDOWN:
            if query:
                formatted = f"## Relevant Context for: {query}\n\n"
            else:
                formatted = "## Relevant Context\n\n"
            
            for i, item in enumerate(context, 1):
                formatted += f"{i}. {item}\n"
            
            return formatted
        
        elif self.context_format == ContextFormat.JSON:
            import json
            return json.dumps({
                "query": query,
                "context": context,
                "count": len(context)
            }, indent=2)
        
        elif self.context_format == ContextFormat.XML:
            if query:
                xml = f'<context query="{query}">\n'
            else:
                xml = "<context>\n"
            
            for item in context:
                xml += f"  <item>{item}</item>\n"
            
            xml += "</context>"
            return xml
        
        elif self.context_format == ContextFormat.CHATML:
            # ChatML format (used by some models)
            formatted = ""
            for item in context:
                formatted += f"<|context|>\n{item}\n<|endcontext|>\n"
            return formatted
        
        else:
            return "\n".join(context)
    
    def build_prompt(self, user_input: str, context: List[str] = None, 
                    system_prompt: str = None, session_id: str = None) -> str:
        """
        Build complete prompt with context
        
        Args:
            user_input: Current user input
            context: Optional context list
            system_prompt: Optional system prompt
            session_id: Optional session ID
            
        Returns:
            Complete prompt string
        """
        # Get context if not provided
        if context is None and session_id:
            context = self.get_context_for_query(user_input, session_id)
        elif context is None:
            context = []
        
        # Format context
        formatted_context = self.format_context(context, user_input)
        
        # Build prompt
        prompt_parts = []
        
        if system_prompt:
            prompt_parts.append(system_prompt)
        
        if formatted_context:
            prompt_parts.append(formatted_context)
        
        prompt_parts.append(f"Current question: {user_input}")
        
        return "\n\n".join(prompt_parts)
    
    def build_messages(self, user_input: str, context: List[str] = None,
                      system_prompt: str = None, session_id: str = None) -> List[ContextMessage]:
        """
        Build message list for chat-based LLMs
        
        Args:
            user_input: Current user input
            context: Optional context list
            system_prompt: Optional system prompt
            session_id: Optional session ID
            
        Returns:
            List of context messages
        """
        messages = []
        
        # System message
        if system_prompt:
            messages.append(ContextMessage("system", system_prompt))
        
        # Context messages
        if context is None and session_id:
            context = self.get_context_for_query(user_input, session_id)
        
        if context:
            for context_item in context:
                messages.append(ContextMessage("context", context_item))
        
        # User message
        messages.append(ContextMessage("user", user_input))
        
        return messages


class LLMIntegration:
    """
    High-level LLM integration with automatic context management
    
    Provides simple interface for integrating with any LLM
    while handling all context operations automatically
    """
    
    def __init__(self, 
                 memory: Union[Memory, SecureMemory],
                 llm_interface: LLMInterface,
                 context_manager: ContextManager = None,
                 auto_save: bool = True):
        """
        Initialize LLM integration
        
        Args:
            memory: Memory instance
            llm_interface: LLM interface implementation
            context_manager: Optional context manager
            auto_save: Whether to automatically save interactions
        """
        self.memory = memory
        self.llm_interface = llm_interface
        self.auto_save = auto_save
        
        if context_manager is None:
            self.context_manager = ContextManager(memory)
        else:
            self.context_manager = context_manager
        
        logger.info("LLM integration initialized")
    
    def chat(self, user_input: str, session_id: str = None, 
             system_prompt: str = None, **llm_kwargs) -> LLMResponse:
        """
        Chat with LLM with automatic context management
        
        Args:
            user_input: User input
            session_id: Optional session ID
            system_prompt: Optional system prompt
            **llm_kwargs: Additional LLM parameters
            
        Returns:
            LLM response
        """
        try:
            # Get context
            context = self.context_manager.get_context_for_query(user_input, session_id)
            
            # Build messages
            messages = self.context_manager.build_messages(
                user_input, context, system_prompt, session_id
            )
            
            # Create request
            request = LLMRequest(
                prompt=self.context_manager.build_prompt(user_input, context, system_prompt, session_id),
                messages=messages,
                context=context,
                metadata={"session_id": session_id} if session_id else {}
            )
            
            # Add LLM parameters
            if llm_kwargs:
                for key, value in llm_kwargs.items():
                    if hasattr(request, key):
                        setattr(request, key, value)
                    else:
                        request.metadata[key] = value
            
            # Generate response
            response = self.llm_interface.generate(request)
            
            # Auto-save if enabled
            if self.auto_save:
                self._save_interaction(user_input, response.content, session_id)
            
            return response
            
        except Exception as e:
            raise MemoryError(f"LLM chat failed: {e}", "LLM_CHAT_ERROR", original_error=e)
    
    def chat_stream(self, user_input: str, session_id: str = None,
                   system_prompt: str = None, **llm_kwargs):
        """
        Chat with streaming LLM response
        
        Args:
            user_input: User input
            session_id: Optional session ID
            system_prompt: Optional system prompt
            **llm_kwargs: Additional LLM parameters
            
        Yields:
            Response chunks
        """
        try:
            # Get context
            context = self.context_manager.get_context_for_query(user_input, session_id)
            
            # Build messages
            messages = self.context_manager.build_messages(
                user_input, context, system_prompt, session_id
            )
            
            # Create request
            request = LLMRequest(
                prompt=self.context_manager.build_prompt(user_input, context, system_prompt, session_id),
                messages=messages,
                context=context,
                metadata={"session_id": session_id} if session_id else {}
            )
            
            # Add LLM parameters
            if llm_kwargs:
                for key, value in llm_kwargs.items():
                    if hasattr(request, key):
                        setattr(request, key, value)
                    else:
                        request.metadata[key] = value
            
            # Generate streaming response
            full_response = ""
            for chunk in self.llm_interface.generate_stream(request):
                full_response += chunk
                yield chunk
            
            # Auto-save if enabled
            if self.auto_save:
                self._save_interaction(user_input, full_response, session_id)
            
        except Exception as e:
            raise MemoryError(f"LLM streaming chat failed: {e}", "LLM_STREAM_ERROR", original_error=e)
    
    def _save_interaction(self, user_input: str, ai_response: str, session_id: str = None):
        """Save interaction to memory"""
        try:
            if session_id:
                # Add to existing session
                session = self.memory.get_session(session_id)
                session.add("user", user_input)
                session.add("assistant", ai_response)
            else:
                # Create new session
                session = self.memory.create_session()
                session.add("user", user_input)
                session.add("assistant", ai_response)
        except Exception as e:
            logger.warning(f"Failed to save interaction: {e}")


# Decorator for automatic context injection

def with_context(memory: Union[Memory, SecureMemory], 
                context_format: ContextFormat = ContextFormat.PLAIN,
                auto_save: bool = True):
    """
    Decorator for automatic context injection
    
    Args:
        memory: Memory instance
        context_format: Context formatting style
        auto_save: Whether to auto-save interactions
    """
    def decorator(func: Callable):
        def wrapper(user_input: str, session_id: str = None, **kwargs):
            context_manager = ContextManager(memory, context_format)
            
            # Get context
            context = context_manager.get_context_for_query(user_input, session_id)
            
            # Format context
            formatted_context = context_manager.format_context(context, user_input)
            
            # Add context to kwargs
            kwargs['context'] = formatted_context
            kwargs['context_list'] = context
            
            # Call original function
            response = func(user_input, session_id=session_id, **kwargs)
            
            # Auto-save if enabled
            if auto_save:
                try:
                    if session_id:
                        session = memory.get_session(session_id)
                        session.add("user", user_input)
                        session.add("assistant", response)
                    else:
                        session = memory.create_session()
                        session.add("user", user_input)
                        session.add("assistant", response)
                except Exception as e:
                    logger.warning(f"Failed to save interaction: {e}")
            
            return response
        
        return wrapper
    return decorator


# Utility functions

def create_openai_integration(memory: Union[Memory, SecureMemory], 
                            api_key: str, model: str = "gpt-4") -> LLMIntegration:
    """Create OpenAI integration"""
    return LLMIntegration(memory, OpenAIInterface(api_key, model))


def create_anthropic_integration(memory: Union[Memory, SecureMemory], 
                               api_key: str, model: str = "claude-3-sonnet") -> LLMIntegration:
    """Create Anthropic integration"""
    return LLMIntegration(memory, AnthropicInterface(api_key, model))


def create_huggingface_integration(memory: Union[Memory, SecureMemory], 
                                 model_name: str, token: str = None) -> LLMIntegration:
    """Create HuggingFace integration"""
    return LLMIntegration(memory, HuggingFaceInterface(model_name, token))


# Example LLM Interfaces

class OpenAIInterface(LLMInterface):
    """OpenAI API interface"""
    
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        
        try:
            import openai
            self.client = openai.OpenAI(api_key=api_key)
        except ImportError:
            raise ImportError("OpenAI package not installed")
    
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate response using OpenAI API"""
        try:
            # Convert messages to OpenAI format
            openai_messages = []
            for msg in request.messages:
                openai_messages.append({
                    "role": msg.role if msg.role != "context" else "system",
                    "content": msg.content
                })
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                model=response.model,
                usage=response.usage.dict() if response.usage else {}
            )
            
        except Exception as e:
            raise MemoryError(f"OpenAI API error: {e}", "OPENAI_ERROR", original_error=e)
    
    def generate_stream(self, request: LLMRequest):
        """Generate streaming response using OpenAI API"""
        try:
            # Convert messages to OpenAI format
            openai_messages = []
            for msg in request.messages:
                openai_messages.append({
                    "role": msg.role if msg.role != "context" else "system",
                    "content": msg.content
                })
            
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                stream=True
            )
            
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            raise MemoryError(f"OpenAI streaming error: {e}", "OPENAI_STREAM_ERROR", original_error=e)


class AnthropicInterface(LLMInterface):
    """Anthropic Claude API interface"""
    
    def __init__(self, api_key: str, model: str = "claude-3-sonnet"):
        self.api_key = api_key
        self.model = model
        
        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError("Anthropic package not installed")
    
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate response using Anthropic API"""
        try:
            # Build prompt for Claude
            prompt = ""
            for msg in request.messages:
                if msg.role == "user":
                    prompt += f"\n\nHuman: {msg.content}"
                elif msg.role == "assistant":
                    prompt += f"\n\nAssistant: {msg.content}"
                elif msg.role == "system":
                    prompt += f"\n\nSystem: {msg.content}"
                elif msg.role == "context":
                    prompt += f"\n\nContext: {msg.content}"
            
            response = self.client.messages.create(
                model=self.model,
                max_tokens=request.max_tokens or 1000,
                temperature=request.temperature or 0.7,
                messages=[{"role": "user", "content": prompt}]
            )
            
            return LLMResponse(
                content=response.content[0].text,
                model=self.model,
                usage={"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
            )
            
        except Exception as e:
            raise MemoryError(f"Anthropic API error: {e}", "ANTHROPIC_ERROR", original_error=e)
    
    def generate_stream(self, request: LLMRequest):
        """Generate streaming response using Anthropic API"""
        try:
            # Build prompt for Claude
            prompt = ""
            for msg in request.messages:
                if msg.role == "user":
                    prompt += f"\n\nHuman: {msg.content}"
                elif msg.role == "assistant":
                    prompt += f"\n\nAssistant: {msg.content}"
                elif msg.role == "system":
                    prompt += f"\n\nSystem: {msg.content}"
                elif msg.role == "context":
                    prompt += f"\n\nContext: {msg.content}"
            
            with self.client.messages.stream(
                model=self.model,
                max_tokens=request.max_tokens or 1000,
                temperature=request.temperature or 0.7,
                messages=[{"role": "user", "content": prompt}]
            ) as stream:
                for text in stream.text_stream:
                    yield text
                    
        except Exception as e:
            raise MemoryError(f"Anthropic streaming error: {e}", "ANTHROPIC_STREAM_ERROR", original_error=e)


class HuggingFaceInterface(LLMInterface):
    """HuggingFace Transformers interface"""
    
    def __init__(self, model_name: str, token: str = None):
        self.model_name = model_name
        self.token = token
        
        try:
            from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
            self.tokenizer = AutoTokenizer.from_pretrained(model_name, token=token)
            self.model = AutoModelForCausalLM.from_pretrained(model_name, token=token)
            self.pipeline = pipeline("text-generation", model=self.model, tokenizer=self.tokenizer)
        except ImportError:
            raise ImportError("Transformers package not installed")
    
    def generate(self, request: LLMRequest) -> LLMResponse:
        """Generate response using HuggingFace model"""
        try:
            # Build prompt
            prompt = request.prompt
            
            # Generate response
            response = self.pipeline(
                prompt,
                max_new_tokens=request.max_tokens or 200,
                temperature=request.temperature or 0.7,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            generated_text = response[0]['generated_text']
            # Remove the original prompt from the response
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):].strip()
            
            return LLMResponse(
                content=generated_text,
                model=self.model_name,
                usage={"prompt_tokens": len(self.tokenizer.encode(prompt))}
            )
            
        except Exception as e:
            raise MemoryError(f"HuggingFace generation error: {e}", "HF_ERROR", original_error=e)
    
    def generate_stream(self, request: LLMRequest):
        """Generate streaming response using HuggingFace model"""
        # Note: Basic streaming implementation
        # In production, you'd want to use a more sophisticated streaming approach
        response = self.generate(request)
        yield response.content
