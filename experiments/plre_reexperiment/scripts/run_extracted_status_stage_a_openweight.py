#!/usr/bin/env python3
"""Stage A (open-weight) — 1,170-pair treatment extraction with a local model.

Pre-registration: experiments/plre_reexperiment/extracted_status_protocol_openweight.md
The prompt is the FROZEN classifier prompt of the initial protocol (SYSTEM_PROMPT + build_user_prompt) from
extract_authority_edges.py, shown only the four non-oracle fields (case_name, court,
decision_date, holding).  This script only swaps the model transport from the paid
OpenRouter API (GPT-4o) to a free local open-weight model on the Kaggle T4 x2 GPU
(default Qwen/Qwen2.5-7B-Instruct, NF4 4-bit, greedy decoding, temperature 0, seed 0).

Record schema matches the initial-protocol Stage A records, with provider = "hf-local-4bit",
cost_usd = 0.0, raw_output saved for audit, and model_commit (HF revision hash).

Usage (Kaggle notebook, from experiments/plre_reexperiment/):
  python scripts/run_extracted_status_stage_a_openweight.py \
      --model Qwen/Qwen2.5-7B-Instruct --load-in-4bit --max-new-tokens 192 \
      --out outputs/extracted_status/edge_extractions.jsonl
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from extract_authority_edges import (
    DATA_DIR,
    SYSTEM_PROMPT,
    build_pairs,
    build_user_prompt,
    load_authorities,
    normalize_response,
    pair_key,
    prompt_sha256,
)

HERE = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_OUT = HERE / "outputs" / "extracted_status" / "edge_extractions.jsonl"


def parse_json_object(text: str) -> dict | None:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[A-Za-z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        return obj if isinstance(obj, dict) else None
    except Exception:  # noqa: BLE001
        pass
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    obj = json.loads(text[start:i + 1])
                    return obj if isinstance(obj, dict) else None
                except Exception:  # noqa: BLE001
                    return None
    return None


class LocalCausalLM:
    def __init__(self, model_id: str, load_in_4bit: bool = True, max_new_tokens: int = 192):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.model_id = model_id
        self.max_new_tokens = int(max_new_tokens)
        self.four_bit = bool(load_in_4bit)
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
        if load_in_4bit:
            from transformers import BitsAndBytesConfig

            quant = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_use_double_quant=True,
            )
            self.model = AutoModelForCausalLM.from_pretrained(
                model_id, quantization_config=quant, device_map="auto"
            )
        else:
            dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
            self.model = AutoModelForCausalLM.from_pretrained(
                model_id, torch_dtype=dtype, device_map="auto"
            )
        self.model.eval()
        self.model_commit = None
        for obj in (getattr(self.model, "config", None), getattr(self.tokenizer, "init_kwargs", None)):
            if obj is None:
                continue
            commit = getattr(obj, "_commit_hash", None)
            if commit is None and isinstance(obj, dict):
                commit = obj.get("_commit_hash")
            if commit:
                self.model_commit = commit
                break

    def generate(self, system: str, user: str, seed: int = 0) -> tuple[str, int, int]:
        torch = self.torch
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        torch.manual_seed(int(seed))
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(int(seed))
        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
                pad_token_id=self.tokenizer.pad_token_id,
            )
        gen_ids = out[0][inputs["input_ids"].shape[1]:]
        text = self.tokenizer.decode(gen_ids, skip_special_tokens=True)
        return text, int(inputs["input_ids"].shape[1]), int(gen_ids.shape[0])


def extract_one(client: LocalCausalLM, u: dict, v: dict, seed: int = 0) -> dict:
    user = build_user_prompt(u, v)
    text, tokens_in, tokens_out = client.generate(SYSTEM_PROMPT, user, seed=seed)
    obj = parse_json_object(text)
    if obj is None:
        norm = {"relation": "none", "action_date": None, "quote": "", "parse_ok": False}
    else:
        norm = normalize_response(obj)
    return {
        "u": u["doc_id"],
        "v": v["doc_id"],
        "relation": norm["relation"],
        "action_date": norm["action_date"],
        "quote": norm["quote"],
        "parse_ok": bool(norm["parse_ok"]),
        "attempts": 1,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": 0.0,
        "provider": "hf-local-4bit" if getattr(client, "four_bit", True) else "hf-local",
        "model": client.model_id,
        "temperature": 0.0,
        "seed": seed,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "raw_output": (text or "")[:1000],
    }


def gpu_info() -> dict:
    try:
        import torch
        if torch.cuda.is_available():
            return {
                "cuda": True,
                "device_count": torch.cuda.device_count(),
                "device_names": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())],
                "torch": torch.__version__,
            }
        return {"cuda": False, "torch": torch.__version__}
    except Exception as exc:  # noqa: BLE001
        return {"cuda": False, "error": str(exc)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--load-in-4bit", action="store_true")
    ap.add_argument("--max-new-tokens", type=int, default=192)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="Smoke test: only the first N pairs")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    authorities = load_authorities(DATA_DIR / "authorities_2020_2025.csv")
    pairs = build_pairs(authorities)
    assert len(pairs) == 1170
    if args.limit > 0:
        pairs = pairs[: args.limit]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done: dict[str, dict] = {}
    if args.out.exists():
        for line in args.out.open(encoding="utf-8"):
            if line.strip():
                rec = json.loads(line)
                done[pair_key(rec["u"], rec["v"])] = rec
    pending = [(u, v) for u, v in pairs if pair_key(u["doc_id"], v["doc_id"]) not in done]

    started = time.time()
    client = LocalCausalLM(args.model, load_in_4bit=args.load_in_4bit, max_new_tokens=args.max_new_tokens)
    load_seconds = time.time() - started
    if not pending:
        print(f"all {len(pairs)} pairs already present in {args.out}")
    with args.out.open("a" if done else "w", encoding="utf-8") as out:
        for idx, (u, v) in enumerate(pending, 1):
            rec = extract_one(client, u, v, seed=args.seed)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            if idx % 25 == 0 or idx == len(pending):
                elapsed = time.time() - started
                print(f"[{idx}/{len(pending)}] elapsed {elapsed:.1f}s "
                      f"({elapsed / idx:.2f}s/call) parse_ok={rec['parse_ok']} "
                      f"rel={rec['relation']}", flush=True)

    all_done = [json.loads(line) for line in args.out.open(encoding="utf-8") if line.strip()]
    parse_failed = sum(1 for r in all_done if not r.get("parse_ok", True))
    elapsed = time.time() - started
    try:
        import transformers
        transformers_version = transformers.__version__
    except Exception:  # noqa: BLE001
        transformers_version = None
    meta = {
        "stage": "stage_a_edge_extraction",
        "protocol": "experiments/plre_reexperiment/extracted_status_protocol_openweight.md",
        "provider": "kaggle-free-gpu-hf-local",
        "model_requested": args.model,
        "model_commit": getattr(client, "model_commit", None),
        "load_in_4bit": bool(args.load_in_4bit),
        "max_new_tokens": args.max_new_tokens,
        "temperature": 0.0,
        "seed": args.seed,
        "n_candidate_pairs": len(pairs),
        "n_completed": len(all_done),
        "n_parse_failed": parse_failed,
        "tokens_in": sum(int(r.get("tokens_in") or 0) for r in all_done),
        "tokens_out": sum(int(r.get("tokens_out") or 0) for r in all_done),
        "cost_usd": 0.0,
        "elapsed_seconds_total": round(elapsed, 1),
        "model_load_seconds": round(load_seconds, 1),
        "gpu": gpu_info(),
        "transformers_version": transformers_version,
        "prompt_sha256": prompt_sha256(),
        "authorities_sha256": hashlib.sha256((DATA_DIR / "authorities_2020_2025.csv").read_bytes()).hexdigest(),
        "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    (args.out.parent / "edge_extraction_run_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out.parent / "edge_extraction_prompt.txt").write_text(
        SYSTEM_PROMPT + "\n\n--- USER TEMPLATE ---\n\n" + build_user_prompt(
            {"case_name": "<case_name>", "court": "<court>", "decision_date": "YYYY-MM-DD", "holding": "<holding>"},
            {"case_name": "<case_name>", "court": "<court>", "decision_date": "YYYY-MM-DD", "holding": "<holding>"},
        ) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({k: meta[k] for k in ("n_completed", "n_parse_failed", "tokens_in", "tokens_out",
                                             "cost_usd", "elapsed_seconds_total", "model_commit")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
