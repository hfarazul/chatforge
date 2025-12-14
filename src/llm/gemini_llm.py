"""Google Gemini LLM Provider - Chat API"""

import os
from typing import Any, AsyncIterator, Dict, List

import google.generativeai as genai

from .base import BaseLLM


class GeminiLLM(BaseLLM):
    """Google Gemini chat provider"""

    def __init__(
        self,
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2048,
        api_key: str | None = None,
        **kwargs: Any
    ):
        super().__init__(model, temperature, max_tokens, **kwargs)

        # Use provided API key or fall back to environment variable
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("Google API key not provided. Set GOOGLE_API_KEY environment variable.")

        # Configure the Gemini API
        genai.configure(api_key=self.api_key)

        # Create generation config
        self.generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

    def _convert_messages(self, messages: List[Dict[str, str]]) -> tuple[str, List[Dict[str, str]]]:
        """
        Convert standard messages format to Gemini format.

        Gemini uses 'user' and 'model' roles (not 'assistant').
        System messages are prepended to the first user message.

        Returns:
            Tuple of (system_prompt, gemini_history)
        """
        system_prompt = ""
        gemini_history = []

        for msg in messages:
            if msg["role"] == "system":
                system_prompt = msg["content"]
            elif msg["role"] == "user":
                gemini_history.append({
                    "role": "user",
                    "parts": [msg["content"]]
                })
            elif msg["role"] == "assistant":
                gemini_history.append({
                    "role": "model",  # Gemini uses 'model' instead of 'assistant'
                    "parts": [msg["content"]]
                })

        return system_prompt, gemini_history

    async def chat(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> str:
        """
        Send conversation history and get a response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional Gemini-specific parameters

        Returns:
            The assistant's response as a string
        """
        self._validate_messages(messages)

        system_prompt, gemini_history = self._convert_messages(messages)

        # Create model with system instruction
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config=self.generation_config,
            system_instruction=system_prompt if system_prompt else None
        )

        # Start chat with history (excluding the last user message)
        # The last message will be sent via send_message
        chat_history = gemini_history[:-1] if len(gemini_history) > 1 else []
        last_message = gemini_history[-1]["parts"][0] if gemini_history else ""

        chat = model.start_chat(history=chat_history)

        # Send the last user message and get response
        response = await chat.send_message_async(last_message)

        return response.text

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs: Any
    ) -> AsyncIterator[str]:
        """
        Stream response token by token.

        Args:
            messages: List of message dicts with 'role' and 'content' keys
            **kwargs: Additional Gemini-specific parameters

        Yields:
            Response tokens as they're generated
        """
        self._validate_messages(messages)

        system_prompt, gemini_history = self._convert_messages(messages)

        # Create model with system instruction
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config=self.generation_config,
            system_instruction=system_prompt if system_prompt else None
        )

        # Start chat with history (excluding the last user message)
        chat_history = gemini_history[:-1] if len(gemini_history) > 1 else []
        last_message = gemini_history[-1]["parts"][0] if gemini_history else ""

        chat = model.start_chat(history=chat_history)

        # Stream the response
        response = await chat.send_message_async(last_message, stream=True)

        async for chunk in response:
            if chunk.text:
                yield chunk.text
