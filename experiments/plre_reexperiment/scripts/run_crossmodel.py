#!/usr/bin/env python3
"""Cross-model validation of the 100-pair controlled re-run.

Runs the same four conditions of the single-call harness on 100-pair set with
other model families (Groq open-weights models and Google Gemini), so that the
direction of the gate and label effects can be checked without relying on one
model family (or on the author labels alone):

  vigil_full         drop closed passages; show open/narrowed/cautionary labels
  gate_only          drop closed passages; hide labels (gate-only prompt)
  gate_only_matched  drop closed passages; hide labels AND use the exact system
                     prompt of vigil_no_gate (isolates passage removal)
  vigil_no_gate      keep every passage; hide labels

Predictions are written under outputs/crossmodel/ so the single-model analysis
scripts (which glob outputs/preds_*.jsonl) never mix them with GPT-4o runs.

Providers
  groq    OPENAI-compatible endpoint, key in GROQ_API_KEY
  gemini  Generative Language API, keys in GEMINI_API_KEYS (comma separated) or
          GEMINI_API_KEY_1 / GEMINI_API_KEY_2 / GEMINI_API_KEY_3

Usage
  python scripts/run_crossmodel.py --provider groq --model openai/gpt-oss-120b \
      --model-slug gpt-oss-120b --systems vigil_full,gate_only,gate_only_matched,vigil_no_gate
  python scripts/run_crossmodel.py --provider gemini --model gemini-3.5-flash-lite \
      --model-slug gemini-3.5-flash-lite --systems vigil_full,gate_only
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from config import DATA_DIR, OUT_DIR
from prompts import (
    SYSTEM_PLRE_GATE_ONLY,
    SYSTEM_PLRE_GATED,
    SYSTEM_PLRE_UNGATED,
    user_plre,
)

SYSTEMS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
DEFAULT_GEMINI_KEYS = (
    "GEMINI_API_KEY_1",
    "GEMINI_API_KEY_2",
    "GEMINI_API_KEY_3",
)


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def drop_closed(passages: list[dict]) -> list[dict]:
    return [p for p in passages if p.get("validity_status") != "closed"]


def cited_ids(obj: dict) -> list[str]:
    ids = obj.get("supporting_doc_ids") or []
    return [str(i) for i in ids] if isinstance(ids, list) else []


def extract_label(obj: dict) -> str:
    lab = str(obj.get("label", "")).strip().upper()
    if lab in {"YES", "NO"}:
        return lab
    m = re.search(r"\b(YES|NO)\b", lab)
    return m.group(1) if m else "NO"


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"\{.*\}", text, flags=re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    return {"label": extract_label({"label": text})}


def _seconds(value: str | None, default: float = 5.0) -> float:
    if not value:
        return default
    m = re.match(r"^\s*([0-9.]+)\s*(ms|s)?", value)
    if not m:
        return default
    v = float(m.group(1))
    return v / 1000.0 if m.group(2) == "ms" else v


class GroqClient:
    def __init__(self, model: str, max_tokens: int = 1000):
        self.model = model
        self.max_tokens = max_tokens
        self.key = os.environ.get("GROQ_API_KEY")
        if not self.key:
            raise SystemExit("GROQ_API_KEY is not set")
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    def chat(self, system: str, user: str, seed: int) -> tuple[dict, dict, float]:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "seed": seed,
            "response_format": {"type": "json_object"},
            "max_tokens": self.max_tokens,
        }
        # Reasoning open-weights models spend completion tokens on reasoning;
        # the low setting keeps the call inside the JSON-object format.
        if "gpt-oss" in self.model:
            body["reasoning_effort"] = "low"
        data = json.dumps(body).encode()
        req = urllib.request.Request(
            self.url, data=data,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"},
        )
        last_err: Exception | None = None
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    payload = json.loads(resp.read().decode())
                    headers = {k.lower(): v for k, v in resp.headers.items()}
                text = payload["choices"][0]["message"].get("content") or "{}"
                raw_usage = payload.get("usage") or {}
                usage = {
                    "tokens_in": raw_usage.get("prompt_tokens"),
                    "tokens_out": raw_usage.get("completion_tokens"),
                }
                obj = extract_json(text)
                obj["_usage"] = usage
                # Pace against the token-per-minute window reported by the API.
                remaining = int(headers.get("x-ratelimit-remaining-tokens", "8000"))
                reset = _seconds(headers.get("x-ratelimit-reset-tokens"), 0.0)
                wait = 0.0
                if remaining < 600:
                    wait = min(reset + 0.4, 20.0)
                return obj, usage, wait
            except urllib.error.HTTPError as e:
                last_err = e
                body_text = e.read().decode(errors="ignore")[:400]
                if e.code in (429, 500, 502, 503, 504):
                    retry_after = _seconds(e.headers.get("retry-after"), 0.0)
                    time.sleep(max(retry_after, 1.5 * (attempt + 1)))
                    continue
                raise RuntimeError(f"Groq HTTP {e.code}: {body_text}")
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Groq call failed: {last_err}")


class OpenRouterClient:
    """OpenAI-compatible OpenRouter endpoint (key in OPENROUTER_API_KEY)."""

    def __init__(self, model: str, max_tokens: int = 400):
        self.model = model
        self.max_tokens = max_tokens
        self.key = (os.environ.get("OPENROUTER_API_KEY")
                    or os.environ.get("OPENROUTER_ALT_KEY")
                    or os.environ.get("OPENAI_API_KEY"))
        if not self.key:
            raise SystemExit("OPENROUTER_API_KEY is not set")
        self.url = "https://openrouter.ai/api/v1/chat/completions"

    def chat(self, system: str, user: str, seed: int) -> tuple[dict, dict, float]:
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
            "seed": seed,
            "response_format": {"type": "json_object"},
            "max_tokens": self.max_tokens,
            "usage": {"include": True},
        }
        if "gpt-oss" in self.model:
            body["reasoning"] = {"effort": "low"}
        req = urllib.request.Request(
            self.url, data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                     "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"},
        )
        last_err: Exception | None = None
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    payload = json.loads(resp.read().decode())
                if "error" in payload and "choices" not in payload:
                    raise RuntimeError(str(payload["error"])[:300])
                text = payload["choices"][0]["message"].get("content") or "{}"
                raw_usage = payload.get("usage") or {}
                usage = {
                    "tokens_in": raw_usage.get("prompt_tokens"),
                    "tokens_out": raw_usage.get("completion_tokens"),
                    "cost_usd": raw_usage.get("cost"),
                    "provider": payload.get("provider"),
                    "model": payload.get("model") or self.model,
                }
                obj = extract_json(text)
                obj["_usage"] = usage
                return obj, usage, 0.0
            except urllib.error.HTTPError as e:
                last_err = e
                body_text = e.read().decode(errors="ignore")[:300]
                if e.code in (429, 500, 502, 503, 504):
                    retry_after = _seconds(e.headers.get("retry-after"), 0.0)
                    time.sleep(max(retry_after, 1.5 * (attempt + 1)))
                    continue
                raise RuntimeError(f"OpenRouter HTTP {e.code}: {body_text}")
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"OpenRouter call failed: {last_err}")


class GeminiClient:
    def __init__(self, model: str, max_tokens: int = 400):
        self.model = model
        self.max_tokens = max_tokens
        keys = os.environ.get("GEMINI_API_KEYS", "").strip()
        if keys:
            self.keys = [k.strip() for k in keys.split(",") if k.strip()]
        else:
            self.keys = [os.environ[k] for k in DEFAULT_GEMINI_KEYS if os.environ.get(k)]
        if not self.keys:
            raise SystemExit("No Gemini API key in the environment")
        self.key_idx = 0

    def _one(self, key: str, system: str, user: str, seed: int) -> dict:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={key}"
        )
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
                "seed": seed,
                "maxOutputTokens": self.max_tokens,
            },
        }
        req = urllib.request.Request(
            url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode())

    def chat(self, system: str, user: str, seed: int) -> tuple[dict, dict, float]:
        last_err: Exception | None = None
        for attempt in range(9):
            key = self.keys[self.key_idx % len(self.keys)]
            try:
                payload = self._one(key, system, user, seed)
                cand = payload["candidates"][0]
                parts = cand.get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                usage_meta = payload.get("usageMetadata") or {}
                usage = {
                    "tokens_in": usage_meta.get("promptTokenCount"),
                    "tokens_out": usage_meta.get("candidatesTokenCount"),
                }
                obj = extract_json(text)
                obj["_usage"] = usage
                return obj, usage, 0.0
            except urllib.error.HTTPError as e:
                last_err = e
                body_text = e.read().decode(errors="ignore")[:400]
                if e.code == 429:
                    # rotate to the next key; after a full cycle, wait longer
                    self.key_idx += 1
                    if self.key_idx % len(self.keys) == 0:
                        time.sleep(min(10.0 * (attempt + 1), 45.0))
                    continue
                if e.code in (500, 502, 503, 504):
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise RuntimeError(f"Gemini HTTP {e.code}: {body_text}")
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Gemini call failed: {last_err}")


def build_call(system: str, row: dict) -> tuple[str, str, list[dict]]:
    passages = row.get("passages", [])
    if system == "vigil_full":
        shown = drop_closed(passages)
        return SYSTEM_PLRE_GATED, user_plre(row, shown, True), shown
    if system == "gate_only":
        shown = drop_closed(passages)
        return SYSTEM_PLRE_GATE_ONLY, user_plre(row, shown, False), shown
    if system == "gate_only_matched":
        shown = drop_closed(passages)
        return SYSTEM_PLRE_UNGATED, user_plre(row, shown, False), shown
    if system == "vigil_no_gate":
        return SYSTEM_PLRE_UNGATED, user_plre(row, passages, False), passages
    raise ValueError(f"unknown system {system!r}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DATA_DIR / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--provider", choices=("groq", "gemini", "openrouter"), required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--model-slug", default="")
    ap.add_argument("--systems", default=",".join(SYSTEMS))
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR / "crossmodel")
    ap.add_argument("--max-seconds", type=float, default=0.0,
                    help="Stop gracefully after this many seconds (0 = no limit)")
    args = ap.parse_args()

    slug = args.model_slug or re.sub(r"[^A-Za-z0-9._-]+", "_", args.model)
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    for s in systems:
        if s not in SYSTEMS:
            raise SystemExit(f"unknown system {s!r}; choose from {SYSTEMS}")
    rows = load_jsonl(args.input)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.provider == "groq":
        client = GroqClient(args.model)
    elif args.provider == "openrouter":
        client = OpenRouterClient(args.model, max_tokens=400)
    else:
        client = GeminiClient(args.model)
    started = time.time()
    stop = False
    for system in systems:
        for seed in seeds:
            if stop:
                break
            out_path = args.out_dir / f"preds_{slug}_{system}_seed{seed}.jsonl"
            done: set[str] = set()
            if out_path.exists():
                done = {json.loads(line)["pair_id"] for line in out_path.open() if line.strip()}
            with out_path.open("a" if done else "w") as out:
                for row in rows:
                    if row["pair_id"] in done:
                        continue
                    if args.max_seconds and time.time() - started > args.max_seconds:
                        stop = True
                        break
                    prompt_sys, prompt_user, shown = build_call(system, row)
                    obj, usage, wait = client.chat(prompt_sys, prompt_user, seed)
                    obj.pop("_usage", None)
                    rec = {
                        "experiment": "plre_infer_crossmodel",
                        "provider": args.provider,
                        "model": args.model,
                        "system": system,
                        "pair_id": row["pair_id"],
                        "dispute_id": row.get("dispute_id"),
                        "seed": seed,
                        "gold": str(row["gold"]).upper(),
                        "pred": extract_label(obj),
                        "confidence": obj.get("confidence"),
                        "supporting_doc_ids": cited_ids(obj),
                        "shown_doc_ids": [str(p.get("doc_id")) for p in shown],
                        "is_stale_distractor": bool(row.get("is_stale_distractor", False)),
                        **usage,
                    }
                    out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    out.flush()
                    if wait > 0:
                        time.sleep(wait)
            n = sum(1 for _ in out_path.open()) if out_path.exists() else 0
            print(f"{out_path.name}: {n}/{len(rows)}", flush=True)
    print("done" if not stop else "paused (time budget); rerun to resume")


if __name__ == "__main__":
    main()
