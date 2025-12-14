"""Base LLM interface for chat-based completions"""

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List, Optional


class BaseLLM(ABC):
    """
    Abstract base class for LLM providers.

    All providers use chat completions API with conversation history,
    not single-turn completions.
    """

    def __init__(
        self,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
        **kwargs: Any
    ):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.extra_params = kwargs

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> str:
        """
        Send conversation history and get a response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
                      Roles: 'system', 'user', 'assistant'
            **kwargs: Additional provider-specific parameters

        Returns:
            The assistant's response as a string

        Example:
            messages = [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hello!"},
                {"role": "assistant", "content": "Hi there!"},
                {"role": "user", "content": "How are you?"}
            ]
            response = await llm.chat(messages)
        """
        pass

    @abstractmethod
    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> AsyncIterator[str]:
        """
        Stream response token by token.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional provider-specific parameters

        Yields:
            Response tokens as they're generated
        """
        pass

    def _validate_messages(self, messages: List[Dict[str, str]]) -> None:
        """Validate message format"""
        valid_roles = {"system", "user", "assistant"}

        for msg in messages:
            if not isinstance(msg, dict):
                raise ValueError(f"Message must be a dict, got {type(msg)}")
            if "role" not in msg:
                raise ValueError("Message must have 'role' key")
            if "content" not in msg:
                raise ValueError("Message must have 'content' key")
            if msg["role"] not in valid_roles:
                raise ValueError(f"Invalid role: {msg['role']}. Must be one of {valid_roles}")

    def format_system_message(self, content: str) -> Dict[str, str]:
        """Helper to create a system message"""
        return {"role": "system", "content": content}

    def format_user_message(self, content: str) -> Dict[str, str]:
        """Helper to create a user message"""
        return {"role": "user", "content": content}

    def format_assistant_message(self, content: str) -> Dict[str, str]:
        """Helper to create an assistant message"""
        return {"role": "assistant", "content": content}

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(model={self.model})"
