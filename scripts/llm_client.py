import os
import json
import urllib.request
from typing import Optional


def _post_json(url: str, headers: dict, payload: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_openai(prompt: str, model: Optional[str] = None) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    url = "https://api.openai.com/v1/responses"

    payload = {
        "model": model,
        "input": prompt,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    data = _post_json(url, headers, payload)

    # best-effort parse
    if "output_text" in data:
        return data["output_text"]

    try:
        parts = []
        for item in data.get("output", []):
            for content in item.get("content", []):
                if content.get("type") in ("output_text", "text"):
                    parts.append(content.get("text", ""))
        text = "\n".join([p for p in parts if p]).strip()
        if text:
            return text
    except Exception:
        pass

    raise RuntimeError(f"Could not parse OpenAI response: {data}")


def call_anthropic(prompt: str, model: Optional[str] = None) -> str:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")

    model = model or os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    url = "https://api.anthropic.com/v1/messages"

    payload = {
        "model": model,
        "max_tokens": 700,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }

    data = _post_json(url, headers, payload)

    try:
        parts = []
        for item in data.get("content", []):
            if item.get("type") == "text":
                parts.append(item.get("text", ""))
        text = "\n".join([p for p in parts if p]).strip()
        if text:
            return text
    except Exception:
        pass

    raise RuntimeError(f"Could not parse Anthropic response: {data}")


def call_stub(prompt: str) -> str:
    return (
        "I don't have enough evidence to answer this safely.\n\n"
        "Citations:\n"
    )


def call_llm(prompt: str) -> str:
    provider = os.getenv("LLM_PROVIDER", "stub").lower()

    if provider == "openai":
        return call_openai(prompt)
    if provider == "anthropic":
        return call_anthropic(prompt)
    return call_stub(prompt)