import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from groq import Groq

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

_last_usage: dict[str, Any] | None = None


class LLMError(Exception):
    """Raised when a model reply cannot be generated."""


def is_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def generate(
    messages: list[dict[str, str]],
    *,
    max_completion_tokens: int = 800,
    response_format: dict[str, str] | None = None,
) -> str:
    """Generate a text reply using the configured Groq model."""
    global _last_usage
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise LLMError("GROQ_API_KEY is not configured. Add it to the project .env file.")

    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
    try:
        client = Groq(api_key=api_key, timeout=30.0)
        options: dict[str, Any] = {}
        if response_format is not None:
            options["response_format"] = response_format
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            reasoning_effort="low",
            include_reasoning=False,
            max_completion_tokens=max_completion_tokens,
            **options,
        )
        reply = response.choices[0].message.content
        if not reply or not reply.strip():
            raise LLMError("Groq returned an empty reply.")
        _last_usage = response.usage.model_dump() if response.usage else None
        return reply.strip()
    except LLMError:
        raise
    except Exception as exc:
        error_message = str(exc)
        if api_key:
            error_message = error_message.replace(api_key, "[REDACTED]")
        raise LLMError(f"Groq request failed: {error_message}") from None
