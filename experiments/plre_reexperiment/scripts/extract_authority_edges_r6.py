#!/usr/bin/env python3
"""Stage A of the R6 extracted-status test: per-pair treatment-edge extraction.

Pre-registration: experiments/plre_reexperiment/extracted_status_r6_protocol.md
Frozen prompt: SYSTEM_PROMPT + build_user_prompt() below (do not edit after the
protocol lock; any change requires a _v2 protocol file and a DEVIATIONS entry).

What it does
  * Builds the deterministic candidate set of all ordered pairs (u, v) of the
    49 authorities in data/authorities_2020_2025.csv with
    decision_date(u) > decision_date(v): 1,170 pairs (same-date pairs excluded).
  * Shows the model ONLY the four non-oracle fields case_name, court,
    decision_date, holding for u and v.  validity_status, treatment_note,
    verification, docket, graph edges, intervals and passage labels are masked.
  * Calls the fixed JSON classifier (one call per pair, gpt-4o-2024-08-06,
    temperature 0, seed 0) through the OpenRouter transport of llm_client.
  * Appends each response to outputs/extracted_status/edge_extractions.jsonl
    with relation, action_date, quote, tokens, cost, provider, model, timestamp.
  * Resume-safe and time-sliceable (--max-seconds); stops cleanly before the
    hard $5.00 budget cap would be exceeded.

Usage (from experiments/plre_reexperiment/):
  PLRE_PROVIDER=openrouter OPENROUTER_API_KEY=... \
  PLRE_MODEL=openai/gpt-4o-2024-08-06 PLRE_MAX_TOKENS=300 \
  python scripts/extract_authority_edges_r6.py --workers 6 --max-seconds 240
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import os
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

from llm_client import chat_json

HERE = Path(__file__).resolve().parents[1]
DATA_DIR = HERE / "data"
DEFAULT_OUT = HERE / "outputs" / "extracted_status" / "edge_extractions.jsonl"

RELATIONS = ("reverses", "vacates", "supersedes", "not_followed", "narrows", "distinguishes", "none")
CLOSING_RELATIONS = ("reverses", "vacates", "supersedes", "not_followed")
NARROWING_RELATIONS = ("narrows",)
CAUTIONARY_RELATIONS = ("distinguishes",)
NEGATIVE_RELATIONS = CLOSING_RELATIONS + NARROWING_RELATIONS + CAUTIONARY_RELATIONS

MODEL_DEFAULT = "openai/gpt-4o-2024-08-06"
# Prices verified on the OpenRouter /models endpoint on 2026-12-25 (USD per token),
# used only as a fallback when the response does not carry usage.cost.
PRICES_PER_TOKEN = {
    "openai/gpt-4o-2024-08-06": (2.5e-6, 10.0e-6),
    "google/gemini-3.5-flash-lite": (0.30e-6, 2.50e-6),
}

# ---------------------------------------------------------------------------
# Frozen prompt (mirrored verbatim in extracted_status_r6_protocol.md)
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a legal citation-graph classifier. Given two judicial authorities, u and v, where u was decided after v, decide whether u negatively treats v and, if so, which treatment relation holds.

Choose exactly one relation:
- reverses: u reverses v (or a judgment of v) on appeal or review.
- vacates: u vacates v (or a judgment of v).
- supersedes: u supersedes v.
- not_followed: u declines to follow v (e.g., another court refuses to follow it).
- narrows: u narrows, limits, or materially restricts a rule or holding of v.
- distinguishes: u distinguishes v without narrowing it.
- none: there is no such negative treatment relation between u and v.

Rules:
- Judge the relation from the authorities' names, courts, decision dates, and holdings, together with your legal knowledge about these authorities and how later courts have treated them.
- Return relation "none" unless a negative treatment relation is supported.
- action_date: the date (YYYY-MM-DD) on which the treatment takes effect. Use u's decision_date if no other date is given; null if relation is "none".
- quote: a verbatim excerpt copied from u's holding that supports the relation; if nothing in u's holding supports it, return "".
- Respond with a single JSON object only:
  {"relation": "reverses"|"vacates"|"supersedes"|"not_followed"|"narrows"|"distinguishes"|"none", "action_date": "YYYY-MM-DD"|null, "quote": "..."}"""


def build_user_prompt(u: dict, v: dict) -> str:
    """Only the four pre-registered non-oracle fields are ever shown."""
    return (
        "u (later authority):\n"
        f"case_name: {u['case_name']}\n"
        f"court: {u['court']}\n"
        f"decision_date: {u['decision_date']}\n"
        f"holding: {u['holding']}\n"
        "\n"
        "v (earlier authority):\n"
        f"case_name: {v['case_name']}\n"
        f"court: {v['court']}\n"
        f"decision_date: {v['decision_date']}\n"
        f"holding: {v['holding']}\n"
        "\n"
        "Classify how u treats v. Respond with the JSON object only."
    )


def prompt_sha256() -> str:
    h = hashlib.sha256()
    h.update(SYSTEM_PROMPT.encode("utf-8"))
    h.update(b"\n---\n")
    sample = {
        "case_name": "<case_name>", "court": "<court>",
        "decision_date": "YYYY-MM-DD", "holding": "<holding>",
    }
    h.update(build_user_prompt(sample, sample).encode("utf-8"))
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Candidate pairs
# ---------------------------------------------------------------------------
def load_authorities(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_pairs(authorities: list[dict]) -> list[tuple[dict, dict]]:
    pairs = []
    for u in authorities:
        for v in authorities:
            if u["doc_id"] != v["doc_id"] and u["decision_date"] > v["decision_date"]:
                pairs.append((u, v))
    pairs.sort(key=lambda uv: (uv[0]["decision_date"], uv[0]["case_name"], uv[0]["doc_id"],
                               uv[1]["decision_date"], uv[1]["case_name"], uv[1]["doc_id"]))
    return pairs


def pair_key(u_id: str, v_id: str) -> str:
    return f"{u_id}->{v_id}"


def _valid_iso_date(value) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.date.fromisoformat(value.strip()).isoformat()
    except Exception:  # noqa: BLE001
        return None


def normalize_response(data: dict) -> dict:
    rel = str(data.get("relation", "")).strip().lower()
    parse_ok = rel in RELATIONS
    if not parse_ok:
        rel = "none"
    quote = data.get("quote")
    quote = quote if isinstance(quote, str) else ""
    return {
        "relation": rel,
        "action_date": _valid_iso_date(data.get("action_date")),
        "quote": quote,
        "parse_ok": parse_ok,
    }


def estimate_cost(tokens_in: int, tokens_out: int, model: str) -> float:
    pin, pout = PRICES_PER_TOKEN.get(model, (2.5e-6, 10.0e-6))
    return tokens_in * pin + tokens_out * pout


def extract_one(u: dict, v: dict, model: str, temperature: float, seed: int) -> dict:
    """One pair, up to 5 attempts while the JSON does not validate (same prompt)."""
    user = build_user_prompt(u, v)
    tot_in = 0
    tot_out = 0
    cost = 0.0
    provider = None
    resp_model = model
    last = None
    attempts = 0
    for attempt in range(1, 6):
        attempts = attempt
        obj = chat_json(SYSTEM_PROMPT, user, temperature=temperature, seed=seed)
        usage = obj.pop("_usage", {}) or {}
        ti = int(usage.get("tokens_in") or 0)
        to = int(usage.get("tokens_out") or 0)
        tot_in += ti
        tot_out += to
        if usage.get("cost_usd") is not None:
            cost += float(usage["cost_usd"])
        else:
            cost += estimate_cost(ti, to, model)
        provider = usage.get("provider") or provider
        resp_model = usage.get("model") or resp_model
        last = normalize_response(obj)
        if last["parse_ok"]:
            break
        time.sleep(1.0)
    return {
        "u": u["doc_id"],
        "v": v["doc_id"],
        "relation": last["relation"],
        "action_date": last["action_date"],
        "quote": last["quote"],
        "parse_ok": bool(last["parse_ok"]),
        "attempts": attempts,
        "tokens_in": tot_in,
        "tokens_out": tot_out,
        "cost_usd": round(cost, 8),
        "provider": provider,
        "model": resp_model,
        "temperature": temperature,
        "seed": seed,
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--max-seconds", type=float, default=0.0)
    ap.add_argument("--budget-cap", type=float, default=5.0,
                    help="Hard cumulative USD cap (default 5.00)")
    ap.add_argument("--reserve-stage-b", type=float, default=0.80,
                    help="USD reserved for Stage B when projecting the Stage A total")
    ap.add_argument("--prior-call-cost", type=float, default=0.0030,
                    help="Conservative prior USD/call before 20 calls are observed")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    authorities = load_authorities(DATA_DIR / "authorities_2020_2025.csv")
    pairs = build_pairs(authorities)
    assert len(pairs) == 1170, f"expected 1,170 ordered pairs, got {len(pairs)}"
    if os.environ.get("PLRE_MODEL") and os.environ["PLRE_MODEL"] != args.model:
        raise SystemExit(f"PLRE_MODEL={os.environ['PLRE_MODEL']} differs from --model {args.model}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    done: dict[str, dict] = {}
    if args.out.exists():
        for line in args.out.open():
            if line.strip():
                rec = json.loads(line)
                done[pair_key(rec["u"], rec["v"])] = rec
    pending = [(u, v) for u, v in pairs if pair_key(u["doc_id"], v["doc_id"]) not in done]

    spent = sum(float(r.get("cost_usd") or 0.0) for r in done.values())
    n_done = len(done)
    lock = threading.Lock()
    started = time.time()
    stopped_reason = None

    def projected_ok(n_remaining: int) -> bool:
        mean = (spent / n_done) if n_done >= 20 else args.prior_call_cost
        mean = max(mean, args.prior_call_cost) if n_done < 20 else mean
        return spent + n_remaining * mean + args.reserve_stage_b <= args.budget_cap

    file_mode = "a" if done else "w"
    if pending and not projected_ok(len(pending)):
        stopped_reason = "budget"
        pending = []
    with args.out.open(file_mode) as out:
        if args.workers <= 1:
            for u, v in pending:
                if args.max_seconds and time.time() - started > args.max_seconds:
                    stopped_reason = "time"
                    break
                if not projected_ok(len(pending) - 0):
                    stopped_reason = "budget"
                    break
                rec = extract_one(u, v, args.model, args.temperature, args.seed)
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out.flush()
                done[pair_key(rec["u"], rec["v"])] = rec
                spent += float(rec.get("cost_usd") or 0.0)
                n_done += 1
        else:
            queue = list(pending)
            inflight: dict = {}
            with ThreadPoolExecutor(max_workers=args.workers) as ex:
                while queue or inflight:
                    while queue and len(inflight) < args.workers and not stopped_reason:
                        if args.max_seconds and time.time() - started > args.max_seconds:
                            stopped_reason = "time"
                            break
                        remaining_all = len(queue) + len(inflight)
                        if not projected_ok(remaining_all):
                            stopped_reason = "budget"
                            break
                        u, v = queue.pop(0)
                        fut = ex.submit(extract_one, u, v, args.model, args.temperature, args.seed)
                        inflight[fut] = (u["doc_id"], v["doc_id"])
                    if not inflight:
                        break
                    got, _ = wait(list(inflight), timeout=2.0, return_when=FIRST_COMPLETED)
                    for fut in got:
                        inflight.pop(fut)
                        rec = fut.result()  # propagate errors so nothing is silently lost
                        with lock:
                            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                            out.flush()
                            done[pair_key(rec["u"], rec["v"])] = rec
                            spent += float(rec.get("cost_usd") or 0.0)
                            n_done += 1

    all_done = [json.loads(line) for line in args.out.open() if line.strip()] if args.out.exists() else []
    parse_failed = sum(1 for r in all_done if not r.get("parse_ok", True))
    meta = {
        "stage": "stage_a_edge_extraction",
        "protocol": "experiments/plre_reexperiment/extracted_status_r6_protocol.md",
        "model_requested": args.model,
        "temperature": args.temperature,
        "seed": args.seed,
        "n_candidate_pairs": len(pairs),
        "n_completed": len(all_done),
        "n_remaining": len(pairs) - len(all_done),
        "n_parse_failed": parse_failed,
        "tokens_in": sum(int(r.get("tokens_in") or 0) for r in all_done),
        "tokens_out": sum(int(r.get("tokens_out") or 0) for r in all_done),
        "cost_usd": round(sum(float(r.get("cost_usd") or 0.0) for r in all_done), 6),
        "budget_cap_usd": args.budget_cap,
        "stopped_reason": stopped_reason,
        "prompt_sha256": prompt_sha256(),
        "authorities_sha256": hashlib.sha256((DATA_DIR / "authorities_2020_2025.csv").read_bytes()).hexdigest(),
        "out_file": str(args.out.relative_to(HERE)) if str(args.out).startswith(str(HERE)) else str(args.out),
        "updated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    meta_path = args.out.parent / "edge_extraction_run_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.out.parent / "edge_extraction_prompt.txt").write_text(
        SYSTEM_PROMPT + "\n\n--- USER TEMPLATE ---\n\n" + build_user_prompt(
            {"case_name": "<case_name>", "court": "<court>", "decision_date": "YYYY-MM-DD", "holding": "<holding>"},
            {"case_name": "<case_name>", "court": "<court>", "decision_date": "YYYY-MM-DD", "holding": "<holding>"},
        ) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({k: meta[k] for k in ("n_completed", "n_remaining", "n_parse_failed",
                                             "tokens_in", "tokens_out", "cost_usd", "stopped_reason")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
