"""Builds the OpenAI SDK clients (chat + embeddings) from config, and turns SDK errors into
readable messages. base_url is optional: empty means api.openai.com."""
from __future__ import annotations

import openai
from openai import OpenAI

import config


class ConfigError(RuntimeError):
    pass


_cache: dict[tuple, OpenAI] = {}


def _make_client(base_url: str, api_key: str, label: str) -> OpenAI:
    if not api_key:
        if not base_url or "api.openai.com" in base_url:
            raise ConfigError(f"{label}_API_KEY is not set. Add it to your .env file and restart the app.")
        api_key = "not-needed"  # local servers such as Ollama ignore the key
    key = (base_url, api_key)
    if key not in _cache:
        _cache[key] = OpenAI(api_key=api_key, base_url=base_url or None, max_retries=3, timeout=60)
    return _cache[key]


def llm_client() -> OpenAI:
    return _make_client(config.LLM_BASE_URL, config.LLM_API_KEY, "LLM")


def embedding_client() -> OpenAI:
    return _make_client(config.EMBEDDING_BASE_URL, config.EMBEDDING_API_KEY, "EMBEDDING")


def describe_error(e: Exception) -> str:
    """Readable one-liner for any openai SDK error."""
    text = str(e)
    if isinstance(e, openai.APIStatusError):
        msg = f"({e.status_code}) {getattr(e, 'message', text)}"
        if getattr(e, "code", None) in ("insufficient_quota", "credit_balance_exhausted") or "insufficient_quota" in text:
            msg += " -> Your OpenAI account has no available credit. Add credits at platform.openai.com."
        elif e.status_code == 429:
            msg += " -> Rate limited. Wait a moment and try again."
        elif e.status_code in (401, 403):
            msg += " -> Check your API key."
        return msg
    if isinstance(e, openai.APIConnectionError):
        return f"Could not reach the API: {text}"
    return text
