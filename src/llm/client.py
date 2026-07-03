"""Future LLM client placeholder.

The LLM layer is disabled by default. When implemented, it may summarize or
explain model output, but it must not change prediction probabilities.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LLMClientConfig:
    enabled: bool = False
    provider: str = "none"
    model_name: str = "none"
    api_key_env_var: str = "FOOTBALL_LLM_API_KEY"
    fallback_mode: str = "rule_based"


def get_llm_client(config: LLMClientConfig | None = None) -> None:
    """Return no client until a real provider is configured and tested."""
    return None


def explain_with_llm_or_fallback(prompt: str, config: LLMClientConfig | None = None) -> dict[str, object]:
    """Return a rule-based fallback explanation without calling an LLM."""
    active_config = config or LLMClientConfig()
    return {
        "used_llm": False,
        "fallback_mode": active_config.fallback_mode,
        "explanation": "LLM is disabled; using rule-based explanation only.",
        "missing_data_warning": "LLM explanations require an enabled provider and environment-based API key.",
    }
