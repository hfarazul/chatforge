"""Anthropic LLM Provider - Messages API"""

import os
from typing import Any, AsyncIterator, Dict, List

import anthropic

from .base import BaseLLM


class AnthropicLLM(BaseLLM):
    """Anthropic Claude chat provider"""

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        api_key: str | None = None,
        **kwargs: Any
    ):
        super().__init__(model, temperature, max_tokens, **kwargs)

        # Use provided API key or fall back to environment variable
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("Anthropic API key not provided. Set ANTHROPIC_API_KEY environment variable.")

        self.client = anthropic.AsyncAnthropic(api_key=self.api_key)

    def _convert_messages(self, messages: List[Dict[str, str]]) -> tuple[str, List[Dict[str, str]]]:
        """
        Convert standard messages format to Anthropic format.

        Anthropic requires system message to be passed separately,
        and messages list should only contain user/assistant messages.

        Returns:
            Tuple of (system_prompt, messages_list)
        """
        system_prompt = ""
        converted_messages = []

        for msg in messages:
            if msg["role"] == "system":
                # Anthropic takes system as a separate parameter
                system_prompt = msg["content"]
            else:
                converted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        return system_prompt, converted_messages

    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> str:
        """
        Send conversation history and get a response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional Anthropic-specific parameters

        Returns:
            The assistant's response as a string
        """
        self._validate_messages(messages)

        system_prompt, anthropic_messages = self._convert_messages(messages)

        response = await self.client.messages.create(
            model=self.model,
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            system=system_prompt if system_prompt else anthropic.NOT_GIVEN,
            messages=anthropic_messages,
            temperature=kwargs.get("temperature", self.temperature),
            **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
        )

        # Extract text from response content blocks
        return response.content[0].text if response.content else ""

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> AsyncIterator[str]:
        """
        Stream response token by token.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional Anthropic-specific parameters

        Yields:
            Response tokens as they're generated
        """
        self._validate_messages(messages)

        system_prompt, anthropic_messages = self._convert_messages(messages)

        async with self.client.messages.stream(
            model=self.model,
            max_tokens=kwargs.get("max_tokens", self.max_tokens),
            system=system_prompt if system_prompt else anthropic.NOT_GIVEN,
            messages=anthropic_messages,
            temperature=kwargs.get("temperature", self.temperature),
            **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
        ) as stream:
            async for text in stream.text_stream:
                yield text
