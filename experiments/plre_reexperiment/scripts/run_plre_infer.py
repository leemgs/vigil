#!/usr/bin/env python3
"""Run the single-call PLRE conditions on held-out pairs.

Systems (all share one LLM call per pair, so they are compared under the same
harness; this is a controlled re-run, not the full agentic VIGIL pipeline):

  vigil_full      drop closed passages; show open/narrowed/cautionary labels
  gate_only       drop closed passages; hide the remaining labels
                  (analogue of "- treatment weighting" in Table 4)
  gate_only_matched  drop closed passages; hide labels AND use the same system
                  prompt as vigil_no_gate (isolates passage removal from the
                  prompt wording that differs between gate_only and no gate)
  vigil_no_gate   keep every passage; hide all labels
  date_filter     keep passages with decision_date <= query_date; hide labels
  posthoc_filter  run vigil_no_gate; if the answer cites a closed passage,
                  drop closed passages and regenerate once (post-hoc check)

Provider
  default        OpenAI / Azure OpenAI (OPENAI_API_KEY or AZURE_OPENAI_*), as in
                 the original 100-pair run.
  OpenRouter     PLRE_PROVIDER=openrouter, OPENROUTER_API_KEY, PLRE_MODEL=<slug>;
                 PLRE_MAX_TOKENS caps completion tokens; usage.cost (if returned)
                 is stored per record as cost_usd.  Prompts and the per-pair
                 output schema are identical to the OpenAI path.

Usage:
  export OPENAI_API_KEY=sk-...
  python run_plre_infer.py --input ../data/plre_test.jsonl \
      --systems vigil_full,gate_only,vigil_no_gate,date_filter,posthoc_filter

  # OpenRouter run of the extracted-status layer, R6 (seeds 0,1; 4 workers):
  PLRE_PROVIDER=openrouter OPENROUTER_API_KEY=... \
  PLRE_MODEL=openai/gpt-4o-2024-08-06 PLRE_SEEDS=0,1 PLRE_MAX_TOKENS=400 \
  python run_plre_infer.py --input ../data/plre_test_100.extracted_status.jsonl \
      --systems gate_only_matched,gate_only,vigil_full \
      --out-dir ../outputs/extracted_status --workers 4

Output:
  {out_dir}/preds_{system}_seed{seed}.jsonl   (default out_dir = OUT_DIR)
  Files are append/resume-safe; finished files are sorted by pair_id.
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

from config import DATA_DIR, OUT_DIR, SEEDS, TEMP_CTRL
from llm_client import chat_json, extract_label
from prompts import (
    SYSTEM_PLRE_DATE_ONLY,
    SYSTEM_PLRE_GATE_ONLY,
    SYSTEM_PLRE_GATED,
    SYSTEM_PLRE_UNGATED,
    user_plre,
)

SYSTEMS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate", "date_filter", "posthoc_filter")


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def drop_closed(passages: list[dict]) -> list[dict]:
    return [p for p in passages if p.get("validity_status") != "closed"]


def date_filter(passages: list[dict], query_date: str) -> list[dict]:
    # ISO dates (YYYY-MM-DD) compare correctly as strings.
    return [p for p in passages if str(p.get("decision_date", "")) <= str(query_date)]


def cited_ids(obj: dict) -> list[str]:
    ids = obj.get("supporting_doc_ids") or []
    return [str(i) for i in ids] if isinstance(ids, list) else []


def call(system_prompt: str, row: dict, passages: list[dict], include_validity: bool, seed: int):
    obj = chat_json(system_prompt, user_plre(row, passages, include_validity), temperature=TEMP_CTRL, seed=seed)
    usage = obj.pop("_usage", {})
    return obj, usage


def run_one(row: dict, system: str, seed: int) -> dict:
    passages = row.get("passages", [])
    extra: dict = {}

    if system == "vigil_full":
        shown = drop_closed(passages)
        obj, usage = call(SYSTEM_PLRE_GATED, row, shown, True, seed)
    elif system == "gate_only":
        shown = drop_closed(passages)
        obj, usage = call(SYSTEM_PLRE_GATE_ONLY, row, shown, False, seed)
    elif system == "gate_only_matched":
        # Same system prompt as vigil_no_gate: only the closed passages differ.
        shown = drop_closed(passages)
        obj, usage = call(SYSTEM_PLRE_UNGATED, row, shown, False, seed)
    elif system == "vigil_no_gate":
        shown = passages
        obj, usage = call(SYSTEM_PLRE_UNGATED, row, shown, False, seed)
    elif system == "date_filter":
        shown = date_filter(passages, row["query_date"])
        obj, usage = call(SYSTEM_PLRE_DATE_ONLY, row, shown, False, seed)
    elif system == "posthoc_filter":
        shown = passages
        obj, usage = call(SYSTEM_PLRE_UNGATED, row, shown, False, seed)
        closed = {str(p.get("doc_id")) for p in passages if p.get("validity_status") == "closed"}
        first_ids = cited_ids(obj)
        flagged = sorted(set(first_ids) & closed)
        extra = {"first_pass_label": extract_label(obj), "first_pass_ids": first_ids,
                 "flagged_closed_ids": flagged, "regenerated": bool(flagged)}
        if flagged:
            shown = drop_closed(passages)
            obj, usage2 = call(SYSTEM_PLRE_UNGATED, row, shown, False, seed)
            usage = {k: (usage.get(k) or 0) + (usage2.get(k) or 0) for k in set(usage) | set(usage2)}
    else:
        raise ValueError(f"unknown system {system!r}; choose from {SYSTEMS}")

    return {
        "experiment": "plre_infer",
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
        **extra,
        **usage,
    }


def sort_jsonl(path: Path) -> None:
    """Sort a prediction file by pair_id (deterministic artifact order)."""
    if not path.exists():
        return
    rows = [json.loads(line) for line in path.open() if line.strip()]
    rows.sort(key=lambda r: str(r.get("pair_id")))
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DATA_DIR / "plre_test.jsonl")
    ap.add_argument("--systems", default="vigil_full,vigil_no_gate", help=f"Comma list from {SYSTEMS}")
    ap.add_argument("--limit", type=int, default=0, help="If >0, only the first N pairs (smoke test)")
    ap.add_argument("--out-dir", type=Path, default=None, help="Output directory (default: OUT_DIR)")
    ap.add_argument("--seeds", default="", help="Comma list overriding PLRE_SEEDS (default: config SEEDS)")
    ap.add_argument("--workers", type=int, default=1, help="Concurrent in-flight requests (default 1)")
    ap.add_argument("--max-seconds", type=float, default=0.0,
                    help="Stop submitting new pairs after this many seconds (0 = no limit); rerun to resume")
    args = ap.parse_args()

    out_dir = args.out_dir if args.out_dir is not None else OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()] if args.seeds else list(SEEDS)

    rows = load_jsonl(args.input)
    if args.limit > 0:
        rows = rows[: args.limit]
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    for s in systems:
        if s not in SYSTEMS:
            raise SystemExit(f"unknown system {s!r}; choose from {SYSTEMS}")

    started = time.time()
    stopped = False
    for system in systems:
        for seed in seeds:
            if stopped:
                break
            out_path = out_dir / f"preds_{system}_seed{seed}.jsonl"
            done = set()
            if out_path.exists():
                done = {json.loads(line)["pair_id"] for line in out_path.open() if line.strip()}
            pending = [row for row in rows if row["pair_id"] not in done]
            # Input provenance, so extracted-status runs are self-identifying.
            input_name = args.input.name
            if not pending:
                sort_jsonl(out_path)
                print(f"Wrote {out_path} ({len(done)} already present)", flush=True)
                continue
            write_lock = threading.Lock()
            with out_path.open("a" if done else "w") as out:
                if args.workers <= 1:
                    for row in pending:
                        if args.max_seconds and time.time() - started > args.max_seconds:
                            stopped = True
                            break
                        rec = run_one(row, system, seed)
                        rec["input_file"] = input_name
                        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        out.flush()
                else:
                    queue = list(pending)
                    inflight = {}
                    with ThreadPoolExecutor(max_workers=args.workers) as ex:
                        while queue or inflight:
                            while queue and len(inflight) < args.workers and not stopped:
                                if args.max_seconds and time.time() - started > args.max_seconds:
                                    stopped = True
                                    break
                                row = queue.pop(0)
                                fut = ex.submit(run_one, row, system, seed)
                                inflight[fut] = row["pair_id"]
                            if not inflight:
                                break
                            # after a stop, keep draining in-flight calls so no paid response is lost
                            got, _ = wait(list(inflight), timeout=2.0, return_when=FIRST_COMPLETED)
                            for fut in got:
                                pid = inflight.pop(fut)
                                rec = fut.result()  # propagate errors so nothing is silently lost
                                rec["input_file"] = input_name
                                with write_lock:
                                    out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                                    out.flush()
            sort_jsonl(out_path)
            n = sum(1 for _ in out_path.open()) if out_path.exists() else 0
            print(f"Wrote {out_path} ({n}/{len(rows)})", flush=True)
    print("done" if not stopped else "paused (time budget); rerun to resume", flush=True)


if __name__ == "__main__":
    main()
