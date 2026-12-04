"""Provider-agnostic LLM adapter supporting Gemini, OpenAI, and Groq JSON output."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app import config


@dataclass
class LLMCallResult:
    data: dict[str, Any] | None
    model: str
    latency_s: float
    tokens_in: int = 0
    tokens_out: int = 0
    error: str | None = None


def generate_structured_json(
    system_prompt: str,
    user_prompt: str,
    timeout_s: float | None = None,
) -> LLMCallResult:
    provider = config.LLM_PROVIDER
    api_key = config.LLM_API_KEY
    model = config.LLM_MODEL
    timeout = timeout_s or config.LLM_TIMEOUT_S

    if not api_key or provider in ("", "none"):
        return LLMCallResult(data=None, model="none", latency_s=0.0, error="No LLM_API_KEY configured")

    t0 = time.perf_counter()
    try:
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            body = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": 0.0,
                    "responseMimeType": "application/json",
                },
            }
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, json=body)
                resp.raise_for_status()
                payload = resp.json()
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            usage = payload.get("usageMetadata", {})
            return LLMCallResult(
                data=json.loads(text),
                model=model,
                latency_s=round(time.perf_counter() - t0, 3),
                tokens_in=int(usage.get("promptTokenCount", 0)),
                tokens_out=int(usage.get("candidatesTokenCount", 0)),
            )

        if provider in ("openai", "groq"):
            base_url = (
                "https://api.groq.com/openai/v1/chat/completions"
                if provider == "groq"
                else "https://api.openai.com/v1/chat/completions"
            )
            body = {
                "model": model,
                "temperature": 0.0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(base_url, headers=headers, json=body)
                resp.raise_for_status()
                payload = resp.json()
            text = payload["choices"][0]["message"]["content"]
            usage = payload.get("usage", {})
            return LLMCallResult(
                data=json.loads(text),
                model=model,
                latency_s=round(time.perf_counter() - t0, 3),
                tokens_in=int(usage.get("prompt_tokens", 0)),
                tokens_out=int(usage.get("completion_tokens", 0)),
            )

        return LLMCallResult(
            data=None,
            model=model,
            latency_s=round(time.perf_counter() - t0, 3),
            error=f"Unsupported LLM_PROVIDER: {provider}",
        )
    except Exception as exc:
        return LLMCallResult(
            data=None,
            model=model,
            latency_s=round(time.perf_counter() - t0, 3),
            error=str(exc),
        )
