"""LLM Providers Package

Supports multiple LLM providers with a unified chat interface:
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude)
- Google Gemini

Switch providers by changing `llm.provider` in config.yaml
"""

from typing import Dict, Any

from .base import BaseLLM
from .openai_llm import OpenAILLM

# Lazy imports for optional providers (avoids import errors if not installed)
__all__ = [
    "BaseLLM",
    "OpenAILLM",
    "AnthropicLLM",
    "GeminiLLM",
    "get_llm_provider",
]


def get_llm_provider(config: Dict[str, Any]) -> BaseLLM:
    """
    Factory function to get LLM provider based on config.

    Args:
        config: Full configuration dict (reads llm.provider and llm.<provider> settings)

    Returns:
        Configured LLM provider instance

    Example config.yaml:
        llm:
          provider: "anthropic"  # Switch provider here
          openai:
            model: "gpt-4"
          anthropic:
            model: "claude-sonnet-4-20250514"
          gemini:
            model: "gemini-pro"
    """
    provider = config.get("llm", {}).get("provider", "openai")
    provider_config = config.get("llm", {}).get(provider, {})

    if provider == "openai":
        return OpenAILLM(**provider_config)

    elif provider == "anthropic":
        from .anthropic_llm import AnthropicLLM
        return AnthropicLLM(**provider_config)

    elif provider == "gemini":
        from .gemini_llm import GeminiLLM
        return GeminiLLM(**provider_config)

    else:
        raise ValueError(
            f"Unknown LLM provider: '{provider}'. "
            f"Supported providers: openai, anthropic, gemini"
        )


# Allow direct imports of provider classes (lazy)
def __getattr__(name: str):
    """Lazy import for optional provider classes"""
    if name == "AnthropicLLM":
        from .anthropic_llm import AnthropicLLM
        return AnthropicLLM
    elif name == "GeminiLLM":
        from .gemini_llm import GeminiLLM
        return GeminiLLM
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
