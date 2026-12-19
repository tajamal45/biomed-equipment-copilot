"""Provider abstraction. No silent switching: failures surface to the user."""
from __future__ import annotations
from abc import ABC, abstractmethod


class ProviderError(Exception):
    """User-safe provider failure (missing key, rate limit, timeout, SDK missing)."""


class AIProvider(ABC):
    name: str = "base"
    def __init__(self, api_key: str | None, model: str):
        self.api_key = api_key
        self.model = model

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        ...


def classify_error(exc: Exception, provider: str) -> ProviderError:
    msg = str(exc).lower()
    if "429" in msg or "rate" in msg or "quota" in msg or "resource_exhausted" in msg:
        return ProviderError(f"{provider} rate limit / free-tier quota reached. "
                             "Wait and retry, or explicitly select the other provider in Settings.")
    if "timeout" in msg or "timed out" in msg:
        return ProviderError(f"{provider} request timed out. Please retry.")
    if "401" in msg or "403" in msg or "api key" in msg or "unauthorized" in msg:
        return ProviderError(f"{provider} rejected the API key. Check it in Streamlit secrets / environment.")
    return ProviderError(f"{provider} request failed: {type(exc).__name__}. Please retry.")
