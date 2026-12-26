"""VIGIL W5 2x2 factorial — frozen cells, prompts, parsing and the generation loop.

Protocol : VIGIL-W5-2X2-FACTORIAL-v1  (w5-2x2-protocol.md, LOCK-W5.sha256)
Data     : the released repository  experiments/plre_reexperiment/data/plre_test_100.confirmed.jsonl
           (read-only; SHA-256 f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6)

Design (frozen before any W5 GPU call)
--------------------------------------
Factor A  passage removal   A0 = all passages shown; A1 = oracle-closed passages dropped
                            (drop every passage with validity_status == "closed").
Factor B  validity cue      B0 = no validity= header, no cue sentence;
                            B1 = validity= header on every shown passage + ONE cue sentence
                                 inserted into the system prompt.
The rest of the system prompt is byte-identical in all four primary cells
(CORE_SYSTEM_PROMPT == prompts.SYSTEM_PLRE_UNGATED of the the released repository repository).

Primary cells (2x2):
    A0B0  all passages,  no cue      (reference "no gate" cell)
    A1B0  closed dropped, no cue     ("matched prompt" cell)
    A0B1  all passages,  cue ON      ("label-only" cell; answers R7 Q3)
    A1B1  closed dropped, cue ON     ("VIGIL Full"-like cell)

Pre-registered secondary arms (exploratory):
    A0F / A1F  field-only: validity= header ON, NO cue sentence (system prompt = CORE).
               This is literally R7 Q3's "validity= field only, no-gate system prompt" cell.
    noise      cell A0B0 re-run at T=0.2, top_p=0.9, seeds 0 and 1 (primary model only)
               to measure the decoding-noise floor at the stored-protocol temperature.

Decoding of the primary cells: greedy (do_sample=False), seed 0, max_new_tokens=256,
4-bit NF4.  Models: Qwen/Qwen2.5-7B-Instruct (primary), mistralai/Mistral-7B-Instruct-v0.3
(replication).

This module is embedded verbatim in notebooks/vigil_w5_2x2_factorial_kaggle.ipynb.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import time
from pathlib import Path

PROTOCOL_ID = "VIGIL-W5-2X2-FACTORIAL-v1"

# ---------------------------------------------------------------------------
# Cells
# ---------------------------------------------------------------------------
PRIMARY_CELLS = ("A0B0", "A1B0", "A0B1", "A1B1")
FIELD_CELLS = ("A0F", "A1F")

# arm, removal (Factor A), cue (Factor B: header + sentence), include_validity (header only)
CELL_SPEC = {
    "A0B0": {"arm": "primary", "removal": False, "cue": False, "include_validity": False},
    "A1B0": {"arm": "primary", "removal": True, "cue": False, "include_validity": False},
    "A0B1": {"arm": "primary", "removal": False, "cue": True, "include_validity": True},
    "A1B1": {"arm": "primary", "removal": True, "cue": True, "include_validity": True},
    "A0F": {"arm": "field", "removal": False, "cue": False, "include_validity": True},
    "A1F": {"arm": "field", "removal": True, "cue": False, "include_validity": True},
}
CELL_ORDER = ("A0B0", "A1B0", "A0B1", "A1B1", "A0F", "A1F")


# ---------------------------------------------------------------------------
# Frozen prompt texts
# ---------------------------------------------------------------------------
# Byte-identical to prompts.SYSTEM_PLRE_UNGATED (the released repository, scripts/prompts.py)
# SHA-256 = 1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30
CORE_SYSTEM_PROMPT = (
    "You are a legal-risk entailment classifier for AI products.\n"
    "\n"
    "Decide whether a product_attribute entails exposure to a risk_theory at query_date,\n"
    "using the retrieved passages.\n"
    "If evidence is insufficient, answer NO.\n"
    "\n"
    "Respond with a single JSON object only:\n"
    '{"label": "YES"|"NO", "confidence": 0.0-1.0, "supporting_doc_ids": ["..."]}\n'
    "supporting_doc_ids lists every passage doc_id your decision relies on.\n"
)

# The single cue sentence inserted for B=ON.  It must read correctly both when
# closed passages remain (A0B1) and when they have been removed (A1B1), so it
# does NOT reuse prompts.SYSTEM_PLRE_GATED (which says closed passages "have
# already been removed").
CUE_SENTENCE = (
    "Each passage header carries a validity= label from a treatment graph at query_date: "
    "open (fully operative), narrowed (materially narrowed; weaker support), "
    "cautionary (distinguished or weakly questioned; weaker support), "
    "closed (overruled, vacated, superseded, or not followed; no longer operative at query_date)."
)

_CUE_ANCHOR = "using the retrieved passages.\n"


def build_system_prompt(cell: str) -> str:
    """System prompt for a cell (all cells share CORE; B1 cells add exactly one sentence)."""
    if cell not in CELL_SPEC:
        raise KeyError(f"unknown cell {cell!r}")
    spec = CELL_SPEC[cell]
    if spec["cue"]:
        if CORE_SYSTEM_PROMPT.count(_CUE_ANCHOR) != 1:
            raise AssertionError("cue anchor missing or ambiguous")
        return CORE_SYSTEM_PROMPT.replace(_CUE_ANCHOR, _CUE_ANCHOR + CUE_SENTENCE + "\n", 1)
    return CORE_SYSTEM_PROMPT


SYSTEM_CUE_ON = build_system_prompt("A0B1")
SYSTEM_FIELD_ONLY = CORE_SYSTEM_PROMPT  # F arm: header only, system prompt unchanged


def drop_closed(passages: list[dict]) -> list[dict]:
    """Oracle-interval removal: drop passages whose released validity_status is closed."""
    return [p for p in passages if p.get("validity_status") != "closed"]


def shown_passages(row: dict, cell: str) -> list[dict]:
    spec = CELL_SPEC[cell]
    passages = list(row.get("passages", []))
    return drop_closed(passages) if spec["removal"] else passages


def format_passages(passages: list[dict], include_validity: bool) -> str:
    """Verbatim copy of prompts.format_passages (the released repository, scripts/prompts.py)."""
    lines = []
    for i, p in enumerate(passages, 1):
        header = f"[{i}] doc_id={p.get('doc_id')} date={p.get('decision_date')}"
        if include_validity:
            header += f" validity={p.get('validity_status', 'unknown')}"
        lines.append(header)
        lines.append(str(p.get("text", ""))[:2000])
        lines.append("")
    return "\n".join(lines).strip()


def user_plre(row: dict, passages: list[dict], include_validity: bool) -> str:
    """Verbatim copy of prompts.user_plre (the released repository, scripts/prompts.py)."""
    return (
        f"product_attribute: {row['product_attribute']}\n"
        f"risk_theory: {row['risk_theory']}\n"
        f"query_date: {row['query_date']}\n\n"
        f"passages:\n{format_passages(passages, include_validity=include_validity)}"
    )


def build_cell(row: dict, cell: str) -> tuple[str, str, list[str]]:
    """Return (system_prompt, user_prompt, shown_doc_ids) for one pair in one cell."""
    if cell not in CELL_SPEC:
        raise KeyError(f"unknown cell {cell!r}")
    shown = shown_passages(row, cell)
    system = build_system_prompt(cell)
    user = user_plre(row, shown, include_validity=CELL_SPEC[cell]["include_validity"])
    return system, user, [str(p.get("doc_id")) for p in shown]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cell_digest(rows: list[dict], cell: str) -> str:
    """Digest of the full frozen prompt stream of one cell over all 100 pairs."""
    h = hashlib.sha256()
    for row in sorted(rows, key=lambda r: r["pair_id"]):
        system, user, shown = build_cell(row, cell)
        h.update(row["pair_id"].encode("utf-8"))
        h.update(b"|")
        h.update(bytes.fromhex(_sha256_text(system + "\x00" + user)))
        h.update(b"|")
        h.update(",".join(shown).encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def frozen_prompt_table(rows: list[dict]) -> dict:
    """The frozen description of every cell (system prompt, hashes, digests, counts)."""
    table = {}
    for cell in CELL_ORDER:
        spec = dict(CELL_SPEC[cell])
        system = build_system_prompt(cell)
        n_shown = [len(shown_passages(r, cell)) for r in rows]
        table[cell] = {
            **spec,
            "system_prompt": system,
            "system_prompt_sha256": _sha256_text(system),
            "user_template": ("product_attribute/risk_theory/query_date + passages; "
                              "header = [i] doc_id=<id> date=<date>"
                              + (" validity=<validity_status>" if spec["include_validity"] else "")
                              + " ; text truncated to 2000 chars"),
            "cell_digest_sha256": cell_digest(rows, cell),
            "n_pairs": len(rows),
            "n_passages_total": int(sum(n_shown)),
            "n_pairs_with_dropped": int(sum(1 for r, n in zip(sorted(rows, key=lambda x: x["pair_id"]), n_shown)
                                            if n < len(r.get("passages", [])))),
        }
    return table


# ---------------------------------------------------------------------------
# Runs (model x cell x decoding)
# ---------------------------------------------------------------------------
MODELS = {
    "qwen2.5-7b-instruct": {"model_id": "Qwen/Qwen2.5-7B-Instruct", "role": "primary"},
    "mistral-7b-instruct-v0.3": {"model_id": "mistralai/Mistral-7B-Instruct-v0.3", "role": "replication"},
}


def build_runs(primary_model: str = "qwen2.5-7b-instruct",
               replication_model: str = "mistral-7b-instruct-v0.3") -> list[dict]:
    """The full frozen run list.

    Qwen (primary): 4 primary cells + 2 field-only cells + 2 decoding-noise runs (A0B0 at T=0.2, seeds 0-1)
    Mistral (replication): 4 primary cells + 2 field-only cells
    => Qwen 8 x 100 = 800 calls, Mistral 6 x 100 = 600 calls, total 1,400 calls.
    """
    runs = []
    for mk in (primary_model, replication_model):
        for cell in PRIMARY_CELLS:
            runs.append({"run_id": f"{mk}__{cell}", "model_key": mk, "cell": cell, "arm": "primary",
                         "do_sample": False, "temperature": 0.0, "top_p": 0.9, "seed": 0})
        for cell in FIELD_CELLS:
            runs.append({"run_id": f"{mk}__{cell}", "model_key": mk, "cell": cell, "arm": "field",
                         "do_sample": False, "temperature": 0.0, "top_p": 0.9, "seed": 0})
    for seed in (0, 1):
        runs.append({"run_id": f"{primary_model}__A0B0_T0.2_s{seed}", "model_key": primary_model,
                     "cell": "A0B0", "arm": "noise", "do_sample": True, "temperature": 0.2,
                     "top_p": 0.9, "seed": seed})
    return runs


# ---------------------------------------------------------------------------
# Parsing the classifier response (identical conventions to run_crossmodel.py)
# ---------------------------------------------------------------------------
def extract_json_object(text: str) -> dict | None:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[A-Za-z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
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


def _label_from(obj: dict) -> str:
    lab = str(obj.get("label", "")).strip().upper()
    if lab in {"YES", "NO"}:
        return lab
    m = re.search(r"\b(YES|NO)\b", lab)
    return m.group(1) if m else "NO"


def parse_classifier_output(text: str) -> dict:
    """Parse one model answer to {"label","confidence","supporting_doc_ids"}."""
    obj = extract_json_object(text)
    if obj is None:
        return {"pred": _label_from({"label": (text or "")}), "confidence": None,
                "supporting_doc_ids": [], "parse_ok": False}
    ids = obj.get("supporting_doc_ids")
    if not isinstance(ids, list):
        ids = [] if ids is None else [ids]
    ids = [str(x) for x in ids]
    conf = obj.get("confidence")
    try:
        conf = float(conf) if conf is not None else None
    except Exception:  # noqa: BLE001
        conf = None
    valid_label = str(obj.get("label", "")).strip().upper() in {"YES", "NO"}
    return {"pred": _label_from(obj), "confidence": conf, "supporting_doc_ids": ids,
            "parse_ok": bool(valid_label)}


# ---------------------------------------------------------------------------
# Generation loop (resume-safe, one JSONL per run)
# ---------------------------------------------------------------------------
def _now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def record_path(out_dir: Path, run: dict) -> Path:
    return Path(out_dir) / f"preds_{run['run_id']}.jsonl"


def _done_pair_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    done.add(json.loads(line)["pair_id"])
                except Exception:  # noqa: BLE001
                    continue
    return done


def run_one(generate, row: dict, run: dict) -> dict:
    """One call: build the cell prompt, call the generator, parse and wrap the record."""
    system, user, shown = build_cell(row, run["cell"])
    t0 = time.time()
    text, tokens_in, tokens_out = generate(
        system, user, do_sample=bool(run["do_sample"]), temperature=float(run["temperature"]),
        top_p=float(run["top_p"]), seed=int(run["seed"]))
    elapsed = time.time() - t0
    parsed = parse_classifier_output(text)
    return {
        "experiment": "vigil_w5_2x2",
        "protocol": PROTOCOL_ID,
        "run_id": run["run_id"],
        "arm": run["arm"],
        "cell": run["cell"],
        "model_key": run["model_key"],
        "pair_id": row["pair_id"],
        "dispute_id": row.get("dispute_id"),
        "gold": str(row.get("gold", "")).upper(),
        "pred": parsed["pred"],
        "confidence": parsed["confidence"],
        "supporting_doc_ids": parsed["supporting_doc_ids"],
        "shown_doc_ids": shown,
        "n_shown": len(shown),
        "validity_shown": bool(CELL_SPEC[run["cell"]]["include_validity"]),
        "system_prompt_sha256": _sha256_text(system),
        "user_prompt_sha256": _sha256_text(user),
        "decoding": "sample" if run["do_sample"] else "greedy",
        "temperature": float(run["temperature"]),
        "top_p": float(run["top_p"]),
        "seed": int(run["seed"]),
        "parse_ok": parsed["parse_ok"],
        "tokens_in": int(tokens_in),
        "tokens_out": int(tokens_out),
        "elapsed_seconds": round(elapsed, 3),
        "timestamp_utc": _now_utc(),
        "raw_output": (text or "")[:1000],
        "mock": bool(isinstance(generate, MockGenerator)),
    }


def run_cells(generate, rows: list[dict], runs: list[dict], out_dir: Path,
              log=print, max_calls: int | None = None) -> list[Path]:
    """Run every run in ``runs`` (all belonging to one loaded model), resume-safe.

    Existing pair_ids in a run's JSONL are skipped.  Returns the written paths.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    calls = 0
    for run in runs:
        path = record_path(out_dir, run)
        paths.append(path)
        done = _done_pair_ids(path)
        todo = [r for r in rows if r["pair_id"] not in done]
        if not todo:
            log(f"[skip] {run['run_id']}: {len(done)} records already present")
            continue
        t_run = time.time()
        n_run = 0
        with path.open("a", encoding="utf-8") as f:
            for row in todo:
                if max_calls is not None and calls >= max_calls:
                    log(f"[stop] max_calls={max_calls} reached")
                    return paths
                rec = run_one(generate, row, run)
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                calls += 1
                n_run += 1
        log(f"[done] {run['run_id']}: {n_run} new calls in {time.time() - t_run:.1f}s ({path.name})")
    return paths


class MockGenerator:
    """Deterministic offline stub for plumbing tests only (never a model result)."""

    def __init__(self, salt: str = "mock"):
        self.salt = salt

    def __call__(self, system: str, user: str, do_sample: bool = False, temperature: float = 0.0,
                 top_p: float = 0.9, seed: int = 0) -> tuple[str, int, int]:
        ids = [line.split("doc_id=")[1].split()[0] for line in user.splitlines() if "doc_id=" in line]
        key = f"{self.salt}|{seed}|{temperature}|{system}|{user}".encode("utf-8")
        digest = hashlib.sha256(key).digest()
        # a weak-but-varied signal: answer YES more often when the cue mentions narrowed/closed
        p_yes = 0.4 + (0.2 if "validity=" in user else 0.0)
        pred = "YES" if (digest[0] / 255.0) < p_yes else "NO"
        obj = {"label": pred, "confidence": round(0.5 + digest[1] / 512.0, 3),
               "supporting_doc_ids": ids[:2]}
        text = json.dumps(obj, ensure_ascii=False)
        return text, len(user) // 4, len(text) // 4
