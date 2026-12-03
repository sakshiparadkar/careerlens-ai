"""One small LLM wrapper. Groq and Gemini both expose OpenAI-compatible endpoints,
so a single client works for either. Keys come from environment variables (.env) or
Streamlit secrets - never from the code."""
from __future__ import annotations

import json
import os
import re
import time
from typing import Type, TypeVar

from pydantic import BaseModel

from .errors import CareerLensError

T = TypeVar("T", bound=BaseModel)

PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "GEMINI_API_KEY",
        "gemini-2.0-flash",
    ),
}


def _setting(name: str, default: str | None = None) -> str | None:
    """Environment variable first (.env), then Streamlit secrets (for deployment)."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        return st.secrets.get(name, default)
    except Exception:
        return default


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()
    provider = (_setting("LLM_PROVIDER", "groq") or "groq").lower()
    if provider not in PROVIDERS:
        raise CareerLensError(f"Unknown LLM_PROVIDER '{provider}'. Use 'groq' or 'gemini'.")
    base_url, key_name, default_model = PROVIDERS[provider]
    key = _setting(key_name)
    if not key:
        raise CareerLensError(
            f"Missing {key_name}. Add it to your .env file (locally) or Streamlit secrets (deployed)."
        )
    model = _setting("LLM_MODEL", default_model) or default_model
    return OpenAI(base_url=base_url, api_key=key), model


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    return json.loads(text)


def _friendly(err: Exception) -> CareerLensError:
    name = type(err).__name__
    if name == "NotFoundError":
        return CareerLensError("The AI model name was not found. Set LLM_MODEL in .env to a model your provider offers.")
    if name == "AuthenticationError":
        return CareerLensError("The API key was rejected. Check the key in your .env file.")
    if name == "RateLimitError":
        return CareerLensError("The AI provider's rate limit was hit. Wait a minute and try again.")
    if name in ("APIConnectionError", "APITimeoutError"):
        return CareerLensError("Could not reach the AI provider. Check your internet connection and try again.")
    return CareerLensError(f"The AI provider returned an error ({name}). Please try again.")


def complete(system: str, user: str, temperature: float = 0.1) -> str:
    client, model = _client()
    retryable = ("RateLimitError", "APIConnectionError", "APITimeoutError", "InternalServerError")
    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
            return resp.choices[0].message.content or ""
        except Exception as err:
            if type(err).__name__ in retryable and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise _friendly(err) from None
    raise CareerLensError("The AI provider did not respond.")


def complete_structured(system: str, user: str, schema: Type[T], retries: int = 2) -> T:
    """Ask for JSON, validate with Pydantic, retry on bad output."""
    instruction = (
        system
        + "\nReturn ONLY valid JSON matching this schema, no extra text:\n"
        + json.dumps(schema.model_json_schema())
    )
    last_err: Exception | None = None
    for _ in range(retries + 1):
        raw = complete(instruction, user)
        try:
            return schema.model_validate(_extract_json(raw))
        except Exception as err:  # bad JSON or schema mismatch -> retry
            last_err = err
    raise CareerLensError(f"The AI returned an unreadable answer ({type(last_err).__name__}). Please try again.")
