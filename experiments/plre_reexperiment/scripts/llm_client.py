"""Thin OpenAI / Azure OpenAI / OpenRouter client.

Provider selection
  * default: OpenAI (or Azure OpenAI when AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT
    are set), as in the original 100-pair run.
  * PLRE_PROVIDER=openrouter: OpenAI-compatible OpenRouter endpoint
    (https://openrouter.ai/api/v1/chat/completions); the key is read from the
    OPENROUTER_API_KEY environment variable and never written anywhere by this
    module.  The model is PLRE_MODEL (an OpenRouter model slug such as
    ``openai/gpt-4o-2024-08-06``).  The response ``usage`` block is requested
    with ``usage: {include: true}`` so that per-call ``cost`` (USD) is recorded
    alongside the token counts (used by the R6 extracted-status run to track
    cumulative spend against its hard budget cap).
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Any

from config import MAX_RETRIES, MODEL, SLEEP_ON_ERROR


def use_openrouter() -> bool:
    """True when the OpenRouter transport is selected (PLRE_PROVIDER=openrouter)."""
    return os.environ.get("PLRE_PROVIDER", "").strip().lower() == "openrouter"


def _client():
    from openai import OpenAI, AzureOpenAI

    if os.environ.get("AZURE_OPENAI_API_KEY") and os.environ.get("AZURE_OPENAI_ENDPOINT"):
        return AzureOpenAI(
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-08-01-preview"),
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        )
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError(
            "Set OPENAI_API_KEY or AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT"
        )
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"])


def _model_name() -> str:
    if os.environ.get("AZURE_OPENAI_API_KEY"):
        return os.environ.get("AZURE_OPENAI_DEPLOYMENT", MODEL)
    return MODEL


def _openrouter_chat_json(
    system: str,
    user: str,
    temperature: float,
    seed: int | None = None,
) -> dict[str, Any]:
    """One chat-completion call through OpenRouter; returns parsed JSON + _usage.

    Retries up to MAX_RETRIES on HTTP 429/5xx, network errors, and JSON parse
    failures.  A provider error mentioning ``seed`` is retried without the seed
    field (the OpenAI API itself ignores unsupported seeds the same way).
    """
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("Set OPENROUTER_API_KEY when PLRE_PROVIDER=openrouter")
    base = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
    url = base + "/chat/completions"
    model = os.environ.get("PLRE_MODEL", MODEL)
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "response_format": {"type": "json_object"},
        "max_tokens": int(os.environ.get("PLRE_MAX_TOKENS", "400")),
        "usage": {"include": True},
    }
    if seed is not None:
        kwargs["seed"] = seed

    last_err: Exception | None = None
    for attempt in range(MAX_RETRIES):
        req = urllib.request.Request(
            url,
            data=json.dumps(dict(kwargs)).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if not isinstance(payload, dict) or "choices" not in payload:
                err = payload.get("error") if isinstance(payload, dict) else payload
                raise RuntimeError(f"OpenRouter response error: {str(err)[:300]}")
            text = payload["choices"][0]["message"].get("content") or "{}"
            raw_usage = payload.get("usage") or {}
            usage = {
                "tokens_in": raw_usage.get("prompt_tokens"),
                "tokens_out": raw_usage.get("completion_tokens"),
                "cost_usd": raw_usage.get("cost"),
                "provider": payload.get("provider"),
                "model": payload.get("model") or model,
            }
            data = json.loads(text)
            if not isinstance(data, dict):
                raise ValueError("response is not a JSON object")
            data["_usage"] = usage
            return data
        except urllib.error.HTTPError as e:  # noqa: PERF203
            last_err = e
            body_text = e.read().decode("utf-8", errors="ignore")[:400]
            if "seed" in kwargs and "seed" in body_text.lower() and e.code == 400:
                kwargs.pop("seed", None)
                continue
            if e.code in (429, 500, 502, 503, 504):
                try:
                    retry_after = float(e.headers.get("retry-after") or 0.0)
                except Exception:  # noqa: BLE001
                    retry_after = 0.0
                time.sleep(min(30.0, max(retry_after, SLEEP_ON_ERROR * (attempt + 1))))
                continue
            raise RuntimeError(f"OpenRouter HTTP {e.code}: {body_text}")
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(SLEEP_ON_ERROR * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {MAX_RETRIES} retries: {last_err}")


def chat_json(
    system: str,
    user: str,
    temperature: float,
    seed: int | None = None,
) -> dict[str, Any]:
    """Call chat completion and parse a JSON object from the response."""
    if use_openrouter():
        return _openrouter_chat_json(system, user, temperature, seed)
    client = _client()
    kwargs: dict[str, Any] = {
        "model": _model_name(),
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
    }
    # seed is supported on OpenAI API for many models; ignore if rejected
    if seed is not None:
        kwargs["seed"] = seed
    # Optional completion cap (also bounds provider credit holds on OpenRouter)
    if os.environ.get("PLRE_MAX_TOKENS"):
        kwargs["max_tokens"] = int(os.environ["PLRE_MAX_TOKENS"])

    last_err: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = client.chat.completions.create(**kwargs)
            text = resp.choices[0].message.content or "{}"
            usage = {
                "tokens_in": getattr(resp.usage, "prompt_tokens", None),
                "tokens_out": getattr(resp.usage, "completion_tokens", None),
            }
            data = json.loads(text)
            data["_usage"] = usage
            return data
        except Exception as e:  # noqa: BLE001
            last_err = e
            # retry without seed if unsupported
            if "seed" in kwargs and "seed" in str(e).lower():
                kwargs.pop("seed", None)
            time.sleep(SLEEP_ON_ERROR * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {MAX_RETRIES} retries: {last_err}")


def extract_label(obj: dict[str, Any]) -> str:
    lab = str(obj.get("label", "")).strip().upper()
    if lab in {"YES", "NO"}:
        return lab
    # fallback
    m = re.search(r"\b(YES|NO)\b", lab)
    return m.group(1) if m else "NO"
