#!/usr/bin/env python3
"""5-seed evaluation of the PLRE single-call harness with a local open-weight model.

This is the GPU-ready companion to ``run_plre_infer.py``: it runs the same
controlled conditions and writes the same prediction record schema, but calls a
local HuggingFace causal language model (default ``Qwen/Qwen2.5-7B-Instruct``;
``meta-llama/Llama-3.3-70B-Instruct`` also works on a 40 GB GPU with 4-bit
quantization) instead of a paid API.

Defaults: seeds 0,1,2,3,4 (five seeds) and the four core conditions
(vigil_full, gate_only, gate_only_matched, vigil_no_gate).  Outputs go to
``outputs/openweight/<model-slug>/preds_{system}_seed{seed}.jsonl`` so the
existing offline analysers read them unchanged, e.g.

  python scripts/multi_seed_summary.py \
      --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs/openweight/qwen2.5-7b-instruct \
      --seeds 0,1,2,3,4

Usage (GPU machine or Kaggle/Colab):
  pip install -r requirements-openweight.txt
  python scripts/run_openweight_eval.py \
      --input data/plre_test_100.confirmed.jsonl \
      --model Qwen/Qwen2.5-7B-Instruct --load-in-4bit --seeds 0,1,2,3,4

Local plumbing check (no GPU, no model download):
  python scripts/run_openweight_eval.py --mock --limit 5 --seeds 0,1,2,3,4 \
      --out-dir /tmp/openweight_mock

``--mock`` is a deterministic stub used only by the offline tests; its records
are marked ``"mock": true`` and must never be reported as results.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

from config import DATA_DIR, OUT_DIR
from run_crossmodel import extract_json
from run_plre_infer import SYSTEMS, run_one as _run_one

DEFAULT_MODEL = "Qwen/Qwen2.5-7B-Instruct"
DEFAULT_SEEDS = "0,1,2,3,4"
DEFAULT_SYSTEMS = "vigil_full,gate_only,gate_only_matched,vigil_no_gate"

Generator = Callable[..., dict[str, Any]]


def parse_seeds(value: str) -> list[int]:
    seeds = [int(s) for s in str(value).split(",") if s.strip() != ""]
    if not seeds:
        raise ValueError("at least one seed is required")
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"duplicate seeds in {value!r}")
    return seeds


def model_slug(model_id: str) -> str:
    return model_id.split("/")[-1].lower().replace("_", "-")


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class HFLocalClient:
    """Local HuggingFace chat model with a chat_json-compatible ``__call__``."""

    def __init__(
        self,
        model_id: str,
        load_in_4bit: bool = False,
        max_new_tokens: int = 256,
        top_p: float = 0.9,
    ) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.model_id = model_id
        self.max_new_tokens = max_new_tokens
        self.top_p = top_p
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

    def __call__(self, system: str, user: str, temperature: float = 0.2, seed: int | None = None) -> dict:
        torch = self.torch
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        prompt = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        if seed is not None:
            torch.manual_seed(int(seed))
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(int(seed))
        kwargs: dict[str, Any] = {
            "max_new_tokens": self.max_new_tokens,
            "pad_token_id": self.tokenizer.pad_token_id,
        }
        if temperature and temperature > 0:
            kwargs.update(do_sample=True, temperature=float(temperature), top_p=self.top_p)
        else:
            kwargs.update(do_sample=False)
        with torch.no_grad():
            out = self.model.generate(**inputs, **kwargs)
        gen_ids = out[0][inputs["input_ids"].shape[1]:]
        text = self.tokenizer.decode(gen_ids, skip_special_tokens=True)
        obj = extract_json(text)
        obj["_usage"] = {
            "tokens_in": int(inputs["input_ids"].shape[1]),
            "tokens_out": int(gen_ids.shape[0]),
        }
        return obj


def make_mock_client() -> Generator:
    """Deterministic stub for plumbing tests only (never a model result)."""

    def _mock(system: str, user: str, temperature: float = 0.2, seed: int | None = None) -> dict:
        ids = [
            line.split("doc_id=")[1].split()[0]
            for line in user.splitlines()
            if "doc_id=" in line
        ]
        digest = hashlib.md5(f"{seed}|{user}".encode("utf-8")).digest()[0]
        label = "YES" if (digest + len(ids)) % 2 == 0 else "NO"
        return {
            "label": label,
            "confidence": 0.5,
            "supporting_doc_ids": ids,
            "mock": True,
            "_usage": {"tokens_in": len(user) // 4, "tokens_out": 8},
        }

    return _mock


def run_openweight(
    rows: list[dict],
    systems: list[str],
    seeds: list[int],
    out_dir: Path,
    generator: Generator,
    model_name: str,
    mock: bool = False,
    verbose: bool = True,
) -> list[Path]:
    """Run every (system, seed) combination and write prediction JSONL files.

    The harness logic (which prompts are shown, how records are built) is the
    same ``run_plre_infer.run_one`` used for the GPT-4o controlled re-run; only
    the LLM call is replaced by ``generator``.
    """
    import run_plre_infer as infer

    for s in systems:
        if s not in SYSTEMS:
            raise ValueError(f"unknown system {s!r}; choose from {SYSTEMS}")
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    original = infer.chat_json

    def _chat_json(system_prompt: str, user_prompt: str, temperature: float, seed: int | None = None):
        return generator(system_prompt, user_prompt, temperature, seed)

    infer.chat_json = _chat_json
    try:
        for system in systems:
            for seed in seeds:
                out_path = out_dir / f"preds_{system}_seed{seed}.jsonl"
                done: set[str] = set()
                if out_path.exists():
                    done = {
                        json.loads(line)["pair_id"]
                        for line in out_path.open(encoding="utf-8")
                        if line.strip()
                    }
                with out_path.open("a" if done else "w", encoding="utf-8") as out:
                    for row in rows:
                        if row["pair_id"] in done:
                            continue
                        rec = infer.run_one(row, system, seed)
                        rec["experiment"] = "openweight_plre"
                        rec["provider"] = "mock" if mock else "hf-local"
                        rec["model"] = model_name
                        rec["temperature"] = 0.2
                        if mock:
                            rec["mock"] = True
                        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        out.flush()
                written.append(out_path)
                if verbose:
                    n = sum(1 for _ in out_path.open(encoding="utf-8"))
                    print(f"{out_path.name}: {n}/{len(rows)}", flush=True)
    finally:
        infer.chat_json = original
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, default=DATA_DIR / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--model", default=os.environ.get("PLRE_OPENWEIGHT_MODEL", DEFAULT_MODEL))
    ap.add_argument("--model-slug", default=None)
    ap.add_argument("--seeds", default=os.environ.get("PLRE_SEEDS", DEFAULT_SEEDS),
                    help=f"Comma list of seeds (default {DEFAULT_SEEDS})")
    ap.add_argument("--systems", default=DEFAULT_SYSTEMS, help=f"Comma list from {SYSTEMS}")
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--limit", type=int, default=0, help="If >0, only the first N pairs (smoke test)")
    ap.add_argument("--load-in-4bit", action="store_true", help="Load the model with bitsandbytes NF4")
    ap.add_argument("--max-new-tokens", type=int, default=256)
    ap.add_argument("--mock", action="store_true", help="Deterministic stub for plumbing tests (never for results)")
    args = ap.parse_args(argv)

    seeds = parse_seeds(args.seeds)
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    for s in systems:
        if s not in SYSTEMS:
            raise SystemExit(f"unknown system {s!r}; choose from {SYSTEMS}")
    rows = load_jsonl(args.input)
    if args.limit > 0:
        rows = rows[: args.limit]
    slug = args.model_slug or (("mock" if args.mock else model_slug(args.model)))
    out_dir = args.out_dir or (OUT_DIR / "openweight" / slug)
    generator: Generator = make_mock_client() if args.mock else HFLocalClient(
        args.model, load_in_4bit=args.load_in_4bit, max_new_tokens=args.max_new_tokens
    )
    written = run_openweight(
        rows, systems, seeds, out_dir, generator,
        model_name=("mock" if args.mock else args.model), mock=args.mock,
    )
    print(f"wrote {len(written)} files under {out_dir}")
    print(
        "next: python scripts/multi_seed_summary.py --data "
        f"{args.input} --preds-dir {out_dir} --seeds {','.join(map(str, seeds))}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
