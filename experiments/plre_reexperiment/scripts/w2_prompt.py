"""VIGIL W2 improved Stage A extractor — frozen prompt, schema, gate, evaluation.

Protocol : VIGIL-W2-EXTRACTOR-V2  (w2-improved-extractor-protocol.md, LOCK-W2.sha256)
Data     : the released repository  experiments/plre_reexperiment/data/authorities_2020_2025.csv
           (49 authorities, SHA-256 87a628001e99884acdbfd3cb144dfaed2de62b168de3490d62a05cf65846e403)
           12 released gold edges (data/authority_graph_edges.csv)
           100 confirmed pairs -> 243 passage instances (status evaluation)

This module is the EMBEDDED, verbatim copy used by
notebooks/vigil_w2_improved_extractor_kaggle.ipynb.  It reproduces the frozen
baseline Stage A evaluation (251 predicted edges, kind-consistent P 0.040 /
R 0.833 / F1 0.076, status accuracy 84/243 = 0.346) from the embedded baseline
edge list as a regression check.

What is new in v2 (all frozen before the run):
  * constrained JSON schema (strict enums: relation / evidence / abstain / confidence);
  * two illustrative 2-shot examples (fictional authorities, one negative treatment
    and one "doctrinal similarity only -> none"), so no benchmark edge is shown;
  * explicit rules against inferring "narrows" from doctrinal similarity;
  * an abstention / confidence gate applied deterministically after generation:
        ACCEPT  iff  schema_valid AND abstain is False AND relation != "none"
                     AND confidence >= 0.80
                     AND evidence in {express_in_holding, appellate_or_docket_record,
                                      well_known_treatment}
                     AND (evidence != "express_in_holding"
                          OR quote is a verbatim substring (len >= 20) of u's holding).
Everything else is recorded as relation "none" (abstain).
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import re
import time
from pathlib import Path

PROTOCOL_ID = "VIGIL-W2-EXTRACTOR-V2"

# ---------------------------------------------------------------------------
# Frozen schema / enums
# ---------------------------------------------------------------------------
RELATIONS = ("reverses", "vacates", "supersedes", "not_followed", "narrows", "distinguishes", "none")
CLOSING_RELATIONS = ("reverses", "vacates", "supersedes", "not_followed")
NARROWING_RELATIONS = ("narrows",)
CAUTIONARY_RELATIONS = ("distinguishes",)
NEGATIVE_RELATIONS = CLOSING_RELATIONS + NARROWING_RELATIONS + CAUTIONARY_RELATIONS
EVIDENCE_TYPES = ("express_in_holding", "appellate_or_docket_record", "well_known_treatment",
                  "doctrinal_similarity_only", "none")
ACCEPTED_EVIDENCE = ("express_in_holding", "appellate_or_docket_record", "well_known_treatment")
TAU_CONF = 0.80
MIN_QUOTE_CHARS = 20

# ---------------------------------------------------------------------------
# Frozen prompt (v2) — 2-shot examples are explicitly fictional
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a legal citation-graph classifier for AI and copyright litigation. Given two judicial authorities, u and v, where u was decided after v, decide whether u negatively treats v and, if so, which treatment relation holds.

Choose exactly one relation:
- reverses: u reverses v (or a judgment of v) on appeal or review.
- vacates: u vacates v (or a judgment of v).
- supersedes: u supersedes v.
- not_followed: u declines to follow v (e.g., another court refuses to follow it).
- narrows: u expressly narrows, limits, or materially restricts a rule or holding of v.
- distinguishes: u expressly distinguishes v as a reason for its decision.
- none: there is no negative treatment relation between u and v.

Rules:
- Negative treatment must be express or a verifiable matter of legal record. A later authority that merely applies, follows, cites approvingly, or develops the same doctrine does NOT negatively treat the earlier authority: return "none".
- Do not infer "narrows" from the fact that two authorities discuss similar doctrine, apply the same legal test, or reach different outcomes on different facts.
- "evidence" says how you know the relation (choose exactly one):
  * express_in_holding: u's holding text itself states the treatment of v; then "quote" MUST be a verbatim, contiguous substring of u's holding (at least 20 characters) that states it.
  * appellate_or_docket_record: the treatment is a procedural record (e.g., u is the appellate reversal or vacatur of v, or a later order in the same matter supersedes v), inferable from the captions, courts, dates and holdings given.
  * well_known_treatment: a settled, well-known negative treatment that a careful lawyer would treat as established legal record.
  * doctrinal_similarity_only: the only basis is that u and v discuss similar doctrine.
  * none: no negative treatment.
- "confidence" is your honest probability from 0.0 to 1.0 that a careful lawyer would agree that the relation exists and is correctly named.
- If you cannot support a negative relation with confidence >= 0.8 and one of the accepted evidence types (express_in_holding, appellate_or_docket_record, well_known_treatment), abstain: return relation "none", evidence "none", abstain true, and quote "".
- Respond with a single JSON object only, with exactly these keys:
  {"relation": "reverses"|"vacates"|"supersedes"|"not_followed"|"narrows"|"distinguishes"|"none", "confidence": 0.0-1.0, "evidence": "express_in_holding"|"appellate_or_docket_record"|"well_known_treatment"|"doctrinal_similarity_only"|"none", "abstain": true|false, "quote": "...", "action_date": "YYYY-MM-DD"|null}
- action_date: the date (YYYY-MM-DD) on which the treatment takes effect; use u's decision_date if no other date is given; null when relation is "none".
- quote: a verbatim excerpt from u's holding that states the negative treatment; empty string "" otherwise."""

EXAMPLES_BLOCK = """Two illustrative examples (fictional authorities, not part of your task):

Example 1 - negative treatment:
u (later authority):
case_name: Northwind Analytics, Inc. v. Horizon Labs, LLC
court: 9th Cir.
decision_date: 2023-04-11
holding: The district court's judgment for Horizon Labs is reversed because the district court applied the wrong standard for contributory infringement.

v (earlier authority):
case_name: Horizon Labs, LLC v. Northwind Analytics, Inc.
court: N.D. Cal.
decision_date: 2021-09-30
holding: The district court granted summary judgment for Horizon Labs on the contributory infringement claim.

Answer: {"relation": "reverses", "confidence": 0.95, "evidence": "express_in_holding", "abstain": false, "quote": "The district court's judgment for Horizon Labs is reversed", "action_date": "2023-04-11"}

Example 2 - no negative treatment (doctrinal similarity only):
u (later authority):
case_name: Cedarline Software, LLC v. Openfield Books, Inc.
court: N.D. Cal.
decision_date: 2024-03-08
holding: Applying the four fair-use factors, the court finds the use transformative and denies summary judgment to the plaintiff; the court follows the framework of Meridian Press, Inc. v. Brightleaf Archive, 2015 WL 5555555 (N.D. Cal. 2015) without criticizing it.

v (earlier authority):
case_name: Meridian Press, Inc. v. Brightleaf Archive
court: N.D. Cal.
decision_date: 2015-08-14
holding: Summary judgment for the defendant on fair use based on a transformative, non-expressive use.

Answer: {"relation": "none", "confidence": 0.90, "evidence": "none", "abstain": false, "quote": "", "action_date": null}

--- Now classify the following pair ---"""


def build_user_prompt(u: dict, v: dict) -> str:
    """Only the four non-oracle fields (case_name, court, decision_date, holding) are shown."""
    return (
        f"{EXAMPLES_BLOCK}\n\n"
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
    sample = {"case_name": "<case_name>", "court": "<court>",
              "decision_date": "YYYY-MM-DD", "holding": "<holding>"}
    h.update(build_user_prompt(sample, sample).encode("utf-8"))
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Candidate pairs (identical to extract_authority_edges.build_pairs)
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Parsing + gate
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


def _valid_iso_date(value) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.date.fromisoformat(value.strip()).isoformat()
    except Exception:  # noqa: BLE001
        return None


def normalize_text(text: str) -> str:
    """Whitespace + quote/dash normalisation used for the verbatim quote check."""
    text = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip().lower()


def quote_grounded(quote: str, holding: str) -> bool:
    q = normalize_text(quote)
    h = normalize_text(holding)
    if len(q) < MIN_QUOTE_CHARS:
        return False
    return q in h


def parse_response(text: str) -> dict:
    """Parse the v2 JSON schema.  Never raises; records schema_valid / parse_ok."""
    obj = extract_json_object(text)
    out = {"relation_raw": "none", "confidence": None, "evidence": "none", "abstain": None,
           "quote": "", "action_date": None, "parse_ok": False, "schema_valid": False,
           "schema_errors": []}
    if obj is None:
        out["schema_errors"].append("no_json_object")
        return out
    rel = str(obj.get("relation", "")).strip().lower()
    ev = str(obj.get("evidence", "")).strip().lower()
    conf = obj.get("confidence")
    try:
        conf_f = float(conf) if conf is not None else None
    except Exception:  # noqa: BLE001
        conf_f = None
    abstain = obj.get("abstain")
    if isinstance(abstain, str):
        abstain = abstain.strip().lower() in {"true", "yes", "1"}
    quote = obj.get("quote")
    quote = "" if quote is None else str(quote)
    action = _valid_iso_date(obj.get("action_date"))
    errs = []
    if rel not in RELATIONS:
        errs.append("relation_not_in_enum")
    if ev not in EVIDENCE_TYPES:
        errs.append("evidence_not_in_enum")
    if conf_f is None or not (0.0 <= conf_f <= 1.0):
        errs.append("confidence_missing_or_out_of_range")
    if not isinstance(abstain, bool):
        errs.append("abstain_not_bool")
    out.update({
        "relation_raw": rel if rel in RELATIONS else "none",
        "confidence": conf_f, "evidence": ev if ev in EVIDENCE_TYPES else "none",
        "abstain": abstain if isinstance(abstain, bool) else None,
        "quote": quote, "action_date": action,
        "parse_ok": rel in RELATIONS,
        "schema_valid": len(errs) == 0,
        "schema_errors": errs,
    })
    return out


def apply_gate(parsed: dict, u_holding: str) -> dict:
    """Deterministic pre-registered abstention / confidence gate."""
    rel = parsed.get("relation_raw", "none")
    ev = parsed.get("evidence", "none")
    conf = parsed.get("confidence")
    abstain = parsed.get("abstain")
    quote = parsed.get("quote", "")
    grounded = quote_grounded(quote, u_holding) if quote else False
    reasons = []
    if not parsed.get("schema_valid", False):
        reasons.append("schema_invalid")
    if abstain is True:
        reasons.append("abstain")
    if rel == "none":
        reasons.append("relation_none")
    else:
        if conf is None or conf < TAU_CONF:
            reasons.append("low_confidence")
        if ev not in ACCEPTED_EVIDENCE:
            reasons.append("evidence_not_accepted")
        if ev == "express_in_holding" and not grounded:
            reasons.append("quote_not_grounded")
    accepted = len(reasons) == 0
    return {"relation_gated": rel if accepted else "none", "accepted": bool(accepted),
            "gate_reason": "accepted" if accepted else ";".join(dict.fromkeys(reasons)),
            "quote_grounded": bool(grounded)}


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def edge_kind(relation: str) -> str | None:
    if relation in CLOSING_RELATIONS:
        return "closing"
    if relation in NARROWING_RELATIONS:
        return "narrowing"
    if relation in CAUTIONARY_RELATIONS:
        return "cautionary"
    return None


def kind_bucket(relation: str) -> str | None:
    """Two gold kinds: closing vs weakening (= narrowing or cautionary)."""
    k = edge_kind(relation)
    if k == "closing":
        return "closing"
    if k in ("narrowing", "cautionary"):
        return "weakening"
    return None


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def normalise_gold_relation(rel: str) -> str:
    return str(rel).strip().lower().replace(" ", "_").replace("-", "_")


def evaluate_edges(pred_edges: dict[tuple[str, str], str], gold_edges: list[dict]) -> dict:
    """Frozen Stage A edge evaluation (kind-consistent primary; pair match; exact)."""
    gold = {}
    for g in gold_edges:
        gold[(g["source_doc_id"], g["target_doc_id"])] = {
            "relation": normalise_gold_relation(g["relation"]),
            "kind": g["kind"],
        }
    pred_pos = {k: v for k, v in pred_edges.items() if v in NEGATIVE_RELATIONS}
    n_pred = len(pred_pos)
    tp_kind = tp_pair = tp_exact = 0
    tp_closing = tp_weakening = 0
    n_gold = len(gold)
    n_gold_closing = sum(1 for g in gold.values() if g["kind"] == "closing")
    n_gold_weakening = n_gold - n_gold_closing
    per_edge = []
    for k, g in gold.items():
        pr = pred_pos.get(k)
        kb = kind_bucket(g["relation"])
        hit_kind = pr is not None and kind_bucket(pr) == kb
        hit_pair = pr is not None
        hit_exact = pr is not None and pr == g["relation"]
        tp_kind += int(hit_kind)
        tp_pair += int(hit_pair)
        tp_exact += int(hit_exact)
        if hit_kind and kb == "closing":
            tp_closing += 1
        if hit_kind and kb == "weakening":
            tp_weakening += 1
        per_edge.append({"u": k[0], "v": k[1], "gold_relation": g["relation"], "gold_kind": g["kind"],
                         "pred_relation": pr or "none", "kind_hit": hit_kind,
                         "pair_hit": hit_pair, "exact_hit": hit_exact})
    prec = tp_kind / n_pred if n_pred else 0.0
    rec = tp_kind / n_gold if n_gold else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    prec_ci = wilson(tp_kind, n_pred)
    rec_ci = wilson(tp_kind, n_gold)
    closing_all = n_gold_closing
    weakening_all = n_gold_weakening
    return {
        "n_predicted_edges": int(n_pred),
        "n_gold_edges": int(n_gold),
        "tp_kind_consistent": int(tp_kind),
        "precision": float(prec), "precision_wilson95": list(prec_ci),
        "recall": float(rec), "recall_wilson95": list(rec_ci),
        "f1": float(f1),
        "pair_match_tp": int(tp_pair), "pair_match_p": float(tp_pair / n_pred if n_pred else 0.0),
        "pair_match_r": float(tp_pair / n_gold if n_gold else 0.0),
        "exact_relation_tp": int(tp_exact), "exact_relation_p": float(tp_exact / n_pred if n_pred else 0.0),
        "exact_relation_r": float(tp_exact / n_gold if n_gold else 0.0),
        "closing_tp": int(tp_closing), "closing_n": int(closing_all),
        "closing_recall": float(tp_closing / closing_all if closing_all else 0.0),
        "weakening_tp": int(tp_weakening), "weakening_n": int(weakening_all),
        "weakening_recall": float(tp_weakening / weakening_all if weakening_all else 0.0),
        "per_gold_edge": per_edge,
        "relation_counts": _relation_counts(pred_pos),
    }


def _relation_counts(pred_pos: dict[tuple[str, str], str]) -> dict:
    out: dict[str, int] = {}
    for v in pred_pos.values():
        out[v] = out.get(v, 0) + 1
    return out


def decide_edges_from_records(records: list[dict], authorities: dict[str, dict],
                               use_gate: bool = True) -> tuple[dict[tuple[str, str], str], dict]:
    """Build the negative-edge map from extraction records (gated or raw)."""
    edges: dict[tuple[str, str], str] = {}
    reasons: dict[str, int] = {}
    evidence_counts: dict[str, int] = {}
    for rec in records:
        rel = rec.get("relation_gated", "none") if use_gate else rec.get("relation_raw", "none")
        if use_gate:
            r = rec.get("gate_reason", "")
            reasons[r] = reasons.get(r, 0) + 1
            ev = rec.get("evidence", "none")
            evidence_counts[ev] = evidence_counts.get(ev, 0) + 1
        if rel in NEGATIVE_RELATIONS:
            edges[(rec["u"], rec["v"])] = rel
    return edges, {"gate_reasons": reasons, "evidence_counts": evidence_counts}


# ---------------------------------------------------------------------------
# Deterministic status derivation (verbatim rule of derive_extracted_status.py)
# ---------------------------------------------------------------------------
def derive_status(doc_id: str, t_q: str, authorities: dict[str, dict],
                  edges_by_target: dict[str, list[dict]]) -> tuple[str, dict | None]:
    if authorities[doc_id]["decision_date"] > t_q:
        return "open", None
    for kind, status in (("closing", "closed"), ("narrowing", "narrowed"), ("cautionary", "cautionary")):
        hits = [e for e in edges_by_target.get(doc_id, []) if e["kind"] == kind and e["edge_date"] <= t_q]
        if hits:
            return status, min(hits, key=lambda e: (e["edge_date"], e["u"]))
    return "open", None


def build_derived_edges(edge_map: dict[tuple[str, str], str], authorities: dict[str, dict],
                        action_dates: dict[tuple[str, str], str] | None = None) -> list[dict]:
    edges = []
    for (u_id, v_id), rel in edge_map.items():
        if rel not in NEGATIVE_RELATIONS:
            continue
        u = authorities[u_id]
        action = _valid_iso_date((action_dates or {}).get((u_id, v_id)))
        edge_date = action if action else u["decision_date"]
        edges.append({"u": u_id, "v": v_id, "relation": rel, "kind": edge_kind(rel),
                      "action_date": action or "", "edge_date": edge_date})
    edges.sort(key=lambda e: (e["edge_date"], e["u"], e["v"]))
    return edges


def status_accuracy(edges: list[dict], authorities: dict[str, dict],
                    instances: list[dict]) -> dict:
    """Point-in-time status accuracy on the 243 passage instances (oracle vs derived)."""
    by_target: dict[str, list[dict]] = {}
    for e in edges:
        by_target.setdefault(e["v"], []).append(e)
    n = len(instances)
    correct = 0
    conf = {(o, p): 0 for o in ("open", "narrowed", "cautionary", "closed")
            for p in ("open", "narrowed", "cautionary", "closed")}
    per = []
    for inst in instances:
        st, trig = derive_status(inst["doc_id"], inst["query_date"], authorities, by_target)
        oracle = inst["oracle_status"]
        conf[(oracle, st)] += 1
        hit = (st == oracle)
        correct += int(hit)
        per.append({"pair_id": inst["pair_id"], "doc_id": inst["doc_id"], "query_date": inst["query_date"],
                    "oracle_status": oracle, "derived_status": st, "match": hit,
                    "trigger_edge": f"{trig['u']}->{trig['v']}:{trig['relation']}@{trig['edge_date']}" if trig else ""})
    acc = correct / n if n else 0.0
    closed_n = sum(1 for i in instances if i["oracle_status"] == "closed")
    closed_hit = conf[("closed", "closed")]
    open_n = sum(1 for i in instances if i["oracle_status"] == "open")
    derived_list = [derive_status(i["doc_id"], i["query_date"], authorities, by_target)[0]
                    for i in instances]
    false_closures = sum(1 for i, d in zip(instances, derived_list)
                         if i["oracle_status"] != "closed" and d == "closed")
    open_false_closures = sum(1 for i, d in zip(instances, derived_list)
                              if i["oracle_status"] == "open" and d == "closed")
    missed_closures = closed_n - closed_hit
    pred_closed = sum(1 for d in derived_list if d == "closed")
    return {
        "n_instances": n, "correct": correct, "accuracy": float(acc),
        "accuracy_wilson95": list(wilson(correct, n)),
        "closed_n": closed_n, "closed_recall": float(closed_hit / closed_n if closed_n else 0.0),
        "closed_false_positive_rate": float(false_closures / (n - closed_n) if n > closed_n else 0.0),
        "false_closures": int(false_closures), "open_false_closures": int(open_false_closures),
        "missed_closures": int(missed_closures),
        "n_predicted_closed_instances": int(pred_closed),
        "confusion": {f"{o}->{p}": c for (o, p), c in conf.items()},
        "per_instance": per,
    }


# ---------------------------------------------------------------------------
# Generation loop (resume-safe)
# ---------------------------------------------------------------------------
def _now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _done_keys(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                try:
                    rec = json.loads(line)
                    done.add(pair_key(rec["u"], rec["v"]))
                except Exception:  # noqa: BLE001
                    continue
    return done


def run_extraction(generate, pairs: list[tuple[dict, dict]], out_path: str | Path,
                   model_label: str, log=print, max_calls: int | None = None,
                   temperature: float = 0.0, seed: int = 0) -> dict:
    """Greedy extraction over all 1,170 pairs, resume-safe, one JSONL record per pair."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = _done_keys(out_path)
    todo = [(u, v) for (u, v) in pairs if pair_key(u["doc_id"], v["doc_id"]) not in done]
    log(f"[w2] {len(done)} pairs already done; {len(todo)} to run")
    t_all = time.time()
    calls = 0
    with out_path.open("a", encoding="utf-8") as f:
        for u, v in todo:
            if max_calls is not None and calls >= max_calls:
                log(f"[w2] stop at max_calls={max_calls}")
                break
            user = build_user_prompt(u, v)
            t0 = time.time()
            text, tokens_in, tokens_out = generate(SYSTEM_PROMPT, user, temperature=temperature, seed=seed)
            elapsed = time.time() - t0
            parsed = parse_response(text)
            gate = apply_gate(parsed, u["holding"])
            rec = {
                "experiment": "vigil_w2_extractor_v2",
                "protocol": PROTOCOL_ID,
                "u": u["doc_id"], "v": v["doc_id"],
                "u_case_name": u["case_name"], "v_case_name": v["case_name"],
                "u_court": u["court"], "v_court": v["court"],
                "u_decision_date": u["decision_date"], "v_decision_date": v["decision_date"],
                "u_holding": u["holding"],
                **parsed, **gate,
                "system_prompt_sha256": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
                "user_prompt_sha256": hashlib.sha256(user.encode("utf-8")).hexdigest(),
                "model": model_label, "temperature": float(temperature), "seed": int(seed),
                "tokens_in": int(tokens_in), "tokens_out": int(tokens_out),
                "elapsed_seconds": round(elapsed, 3), "timestamp_utc": _now_utc(),
                "raw_output": (text or "")[:1200],
                "mock": bool(isinstance(generate, MockExtractor)),
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            calls += 1
    log(f"[w2] {calls} new calls in {time.time() - t_all:.1f}s -> {out_path}")
    return {"new_calls": calls, "total_done": len(_done_keys(out_path)), "path": str(out_path)}


class MockExtractor:
    """Deterministic offline stub for plumbing tests only (never a model result)."""

    def __call__(self, system: str, user: str, temperature: float = 0.0, seed: int = 0):
        digest = hashlib.sha256(f"{seed}|{user}".encode("utf-8")).digest()
        # crude: mostly none, sometimes a low-confidence narrows
        if digest[0] % 17 == 0:
            obj = {"relation": "narrows", "confidence": round(digest[1] / 255.0, 2),
                   "evidence": "doctrinal_similarity_only", "abstain": False, "quote": "", "action_date": None}
        else:
            obj = {"relation": "none", "confidence": 0.9, "evidence": "none", "abstain": False,
                   "quote": "", "action_date": None}
        text = json.dumps(obj, ensure_ascii=False)
        return text, len(user) // 4, len(text) // 4
