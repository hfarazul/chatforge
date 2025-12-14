"""OpenAI LLM Provider - Chat Completions API"""

import os
from typing import Any, AsyncIterator, Dict, List

from openai import AsyncOpenAI

from .base import BaseLLM


class OpenAILLM(BaseLLM):
    """OpenAI chat completions provider"""

    def __init__(
        self,
        model: str = "gpt-4",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        api_key: str | None = None,
        **kwargs: Any
    ):
        super().__init__(model, temperature, max_tokens, **kwargs)

        # Use provided API key or fall back to environment variable
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not provided. Set OPENAI_API_KEY environment variable.")

        self.client = AsyncOpenAI(api_key=self.api_key)

    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> str:
        """
        Send conversation history and get a response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional OpenAI-specific parameters

        Returns:
            The assistant's response as a string
        """
        self._validate_messages(messages)

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
        )

        return response.choices[0].message.content or ""

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> AsyncIterator[str]:
        """
        Stream response token by token.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional OpenAI-specific parameters

        Yields:
            Response tokens as they're generated
        """
        self._validate_messages(messages)

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=kwargs.get("temperature", self.temperature),
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            stream=True,
            **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
