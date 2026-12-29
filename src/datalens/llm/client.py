"""Call Gemini first, and Groq if Gemini fails."""
import os

import requests

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
TIMEOUT = 30


class LLMError(Exception):
    """No provider could answer."""


def _gemini(prompt: str, key: str) -> str:
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        headers={"x-goog-api-key": key},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    parts = response.json()["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


def _groq(prompt: str, key: str) -> str:
    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}]},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def generate(prompt: str, gemini_key: str | None, groq_key: str | None) -> tuple[str, str]:
    """Return (reply, provider name)."""
    errors = []
    for name, call, key in (("Gemini", _gemini, gemini_key), ("Groq", _groq, groq_key)):
        if not key:
            continue
        try:
            return call(prompt, key), name
        except requests.HTTPError as exc:
            errors.append(f"{name}: HTTP {exc.response.status_code}")
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            errors.append(f"{name}: {type(exc).__name__}")
    raise LLMError("; ".join(errors) or "No API key is configured.")
