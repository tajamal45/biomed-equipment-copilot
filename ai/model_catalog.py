"""List models available to the user's own API key (BYOK).

Uses the user's session key only to query the provider's model list.
The key is never stored, logged, or sent anywhere else.
"""
from __future__ import annotations
from ai.provider_interface import ProviderError, classify_error

# Models that cannot answer chat questions (audio, embeddings, safety classifiers…)
_SKIP = ("whisper", "tts", "embedding", "embed", "guard", "moderation",
         "image", "imagen", "veo", "aqa", "rerank")


def _usable(model_id: str) -> bool:
    m = model_id.lower()
    return not any(s in m for s in _SKIP)


def parse_groq_models(models) -> list[str]:
    ids = [getattr(m, "id", "") for m in models]
    return sorted({i for i in ids if i and _usable(i)})


def parse_gemini_models(models) -> list[str]:
    out = []
    for m in models:
        name = (getattr(m, "name", "") or "").removeprefix("models/")
        actions = getattr(m, "supported_actions", None) or \
            getattr(m, "supported_generation_methods", None) or []
        if name and _usable(name) and (not actions or "generateContent" in actions):
            out.append(name)
    return sorted(set(out))


def list_models(provider_name: str, api_key: str | None) -> list[str]:
    if not api_key:
        raise ProviderError(f"Paste your {provider_name} API key first, then load models.")
    try:
        if provider_name == "Gemini":
            from google import genai
            client = genai.Client(api_key=api_key)
            return parse_gemini_models(client.models.list())
        from groq import Groq
        client = Groq(api_key=api_key, timeout=30.0, max_retries=0)
        return parse_groq_models(client.models.list().data)
    except ImportError as e:
        raise ProviderError(f"{provider_name} SDK not installed.") from e
    except ProviderError:
        raise
    except Exception as e:
        raise classify_error(e, provider_name) from e
