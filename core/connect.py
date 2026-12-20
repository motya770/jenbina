import os
import math
from typing import Literal, Mapping
from langchain_openai import ChatOpenAI



LLMProvider = Literal["openai", "openai-advanced"]

# The two models she thinks with. OpenAI retires model names (gpt-5-nano now
# answers 404), so both can be set without a code change.
DEFAULT_FAST_MODEL = "gpt-5.4-nano"
DEFAULT_ADVANCED_MODEL = "gpt-5.2"


def model_for(provider: str, env: Mapping[str, str] = os.environ) -> str:
    """The model name for ``provider``: ``JENBINA_FAST_MODEL`` for "openai",
    ``JENBINA_ADVANCED_MODEL`` for "openai-advanced", else the defaults."""
    if provider == "openai":
        return (env.get("JENBINA_FAST_MODEL") or "").strip() or DEFAULT_FAST_MODEL
    if provider == "openai-advanced":
        return (env.get("JENBINA_ADVANCED_MODEL") or "").strip() or DEFAULT_ADVANCED_MODEL
    raise ValueError(f"Unknown provider: {provider}")


def timeout_from_env(env: Mapping[str, str] = os.environ) -> float:
    """Use a finite positive timeout, falling back to sixty seconds."""
    try:
        timeout = float(env.get("JENBINA_LLM_TIMEOUT_SECONDS", "60.0"))
    except (TypeError, ValueError):
        return 60.0
    return timeout if math.isfinite(timeout) and timeout > 0 else 60.0


LLM_TIMEOUT_SECONDS: float = timeout_from_env()

def get_llm(provider: LLMProvider = "openai", temperature: float = 1, max_tokens: int = None):
    """
    Get LLM instance based on provider preference.

    Args:
        provider: Which LLM service to use
            - "openai": the fast model (default; ``JENBINA_FAST_MODEL``)
            - "openai-advanced": the advanced model (``JENBINA_ADVANCED_MODEL``)
        temperature: Creativity level (0 = deterministic, 1 = creative)
        max_tokens: Optional cap on response length

    Returns:
        LLM instance ready to use
    """

    if provider == "openai":
        # Default: Cost-effective and reliable
        kwargs = dict(
            model=model_for(provider),
            temperature=temperature,
            api_key=os.getenv('OPENAI_API_KEY'),
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=1,
        )
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        return ChatOpenAI(**kwargs)

    elif provider == "openai-advanced":
        # For complex reasoning and meta-cognition
        kwargs = dict(
            model=model_for(provider),
            temperature=temperature,
            api_key=os.getenv('OPENAI_API_KEY'),
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=1,
        )
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        return ChatOpenAI(**kwargs)

    else:
        raise ValueError(f"Unknown provider: {provider}")


def get_json_llm(provider: LLMProvider = "openai", temperature: float = 1):
    """
    Get LLM configured for reliable JSON output.

    Args:
        provider: Which LLM service to use
        temperature: Creativity level (0 = deterministic)

    Returns:
        LLM instance configured for JSON mode
    """

    if provider == "openai" or provider == "openai-advanced":
        model = model_for(provider)
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            model_kwargs={"response_format": {"type": "json_object"}},
            api_key=os.getenv('OPENAI_API_KEY'),
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=1,
        )

    else:
        raise ValueError(f"Unknown provider: {provider}")


# Recommended configurations for different use cases
RECOMMENDED_CONFIGS = {
    "development": "openai",           # Fast iteration, good quality
    "production": "openai",            # Cost-effective for production
    "meta_cognition": "openai-advanced",  # Best reasoning for complex tasks
}

def get_recommended_llm(use_case: str = "development", temperature: float = 0):
    """
    Get LLM with recommended configuration for specific use case.

    Args:
        use_case: One of "development", "production", "meta_cognition"
        temperature: Creativity level

    Returns:
        LLM instance configured for the use case
    """
    provider = RECOMMENDED_CONFIGS.get(use_case, "openai")
    return get_llm(provider=provider, temperature=temperature)
