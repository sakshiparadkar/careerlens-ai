"""One small LLM wrapper. Groq and Gemini both expose OpenAI-compatible endpoints,
so a single client works for either. Keys come from environment variables (.env)."""
from __future__ import annotations

import json
import os
import re
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

PROVIDERS = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "llama-3.3-70b-versatile"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "GEMINI_API_KEY",
        "gemini-2.0-flash",
    ),
}


def _client():
    from dotenv import load_dotenv
    from openai import OpenAI

    load_dotenv()
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    base_url, key_name, default_model = PROVIDERS[provider]
    key = os.getenv(key_name)
    if not key:
        raise RuntimeError(f"Missing {key_name}. Copy .env.example to .env and add your key.")
    model = os.getenv("LLM_MODEL", default_model)
    return OpenAI(base_url=base_url, api_key=key), model


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    return json.loads(text)


def complete(system: str, user: str, temperature: float = 0.1) -> str:
    client, model = _client()
    resp = client.chat.completions.create(
        model=model,
        temperature=temperature,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return resp.choices[0].message.content or ""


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
    raise ValueError(f"LLM returned invalid JSON after {retries + 1} tries: {last_err}")
