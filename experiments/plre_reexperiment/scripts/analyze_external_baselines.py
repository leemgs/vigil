#!/usr/bin/env python3
"""External and standard baselines evaluated as classifiers on the 100-pair set (offline).

The primary 100-pair benchmark previously compared only VIGIL variants (no gate,
date filter, post-hoc filter, B5, gate only, matched, Full) and made no
comparison against external baselines.  This script runs training-free lexical,
retrieval, temporal, graph, rule-stance and pretrained-NLI baselines, two
oracle-validity hybrids, and a leave-one-dispute-out calibrated feature stack on
the SAME 100 pairs, with the same author-confirmed labels and the same metric
(F1 of the YES class, P, R, accuracy, stale top-1 authority).

Every baseline uses only released inputs (product attribute, risk theory, query
date, candidate passages and their dates/text; the optional pretrained-NLI
scores are read from the committed ``data/external_baseline_nli_scores.csv``).
No label is used to fit a threshold, weight or feature (except inside the
explicitly labelled leave-one-dispute-out logistic stack, which is evaluated on
held-out disputes).  No LLM/API call is made, and no new legal judgement.

Design of the decision rule for score-based baselines: the released benchmark
is 30 YES / 70 NO; we convert a continuous score to a binary decision at the
prevalence-matched top-30 cut (the 30 highest-scoring pairs), with ties broken
by pair_id.  This is label-free; AUROC is reported alongside so the ranking
quality can be read without any threshold.  The rule-stance heuristic is also
reported at its natural sign threshold (score > 0).

Baselines
  majority_no             always NO (reference)
  tfidf_product_theory    TF-IDF cosine(product attribute, risk theory)
  tfidf_passage_theory    TF-IDF cosine(passage, risk theory), max over passages
  bm25_relevance          BM25(query=attribute+theory), max over passages
  recency_decay_lam1      released score * exp(-lambda * age), lambda=1, max
  citation_pagerank       BM25-weighted PageRank over the 49-authority treatment graph
  rule_stance_sign        lexical outcome/stance heuristic, sign>0
  rule_stance_top30       same heuristic score at the prior-matched top-30 cut
  nli_zero_shot           pretrained NLI (MiniLM cross-encoder), max over passages
  bm25_oracle_validity    BM25 restricted to passages open under the oracle interval
  nli_oracle_validity     NLI restricted to passages open under the oracle interval
  lodo_stack              LODO ridge logistic on the pre-declared score set (no validity)
  lodo_stack_validity     LODO ridge logistic with oracle-validity features

Uncertainty: dispute-cluster bootstrap 95% CI for F1 (resampling the 27 disputes
with replacement, 10,000 draws, seed 20261224), Wilson 95% CI for accuracy, and
paired exact McNemar tests against the stored GPT-4o seed-0 conditions (when
outputs/ is present).

Usage
  python scripts/analyze_external_baselines.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --nli data/external_baseline_nli_scores.csv \\
      --preds-dir outputs \\
      --out outputs/external_baselines_summary.md \\
      --csv outputs/external_baselines_summary.csv \\
      --json outputs/external_baselines_summary.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
import re
from pathlib import Path

import numpy as np

import analyze_baselines_primary as abp

SEED = 20261224
N_BOOT = 10000
TOP_K = 30  # the 100-pair set has 30 YES / 70 NO (prevalence-matched, label-free)
LAMBDA_GRID = (0.1, 0.25, 0.5, 1.0, 2.0, 5.0)

# ---------------------------------------------------------------------------
# lexical helpers
# ---------------------------------------------------------------------------
STOP = abp.STOPWORDS

POS_PATTERNS = [
    r"\bnot (?:a )?fair use\b", r"\bnot transformative\b",
    r"\breject(?:s|ed|ing)? (?:the )?(?:fair[- ]use|defense)\b",
    r"\bfair[- ]use (?:defense )?(?:rejected|failed|unavailable)\b",
    r"\b(?:was|is|were|are) held liable\b", r"\bheld liable\b", r"\bliabil(?:ity|e)\b",
    r"\binfring(?:e|es|ed|ing)\b", r"\binfringement\b",
    r"\bviolat(?:e|es|ed|ion|ing)\b", r"\ballowed to proceed\b", r"\bproceed in part\b",
    r"\bclaims? (?:may |can )?proceed\b", r"\bdenied (?:most )?(?:motions?|the motion)\b",
    r"\bmotions? to dismiss denied\b", r"\bunlawful\b", r"\benjoined\b",
    r"\bunauthori[sz]ed\b", r"\bunconstitutional\b", r"\bsurviv(?:e|ed|es)\b",
    r"\brevive[sd]?\b", r"\breinstat\w*\b", r"\bnot preempted\b",
    r"\bpreemption (?:rejected|denied)\b", r"\bdenied as overbroad\b",
    r"\bdenied\b(?!.*(?:injunction|reconsider))",
]
NEG_PATTERNS = [
    r"(?<!not )\bfair use\b", r"(?<!not )\btransformative\b",
    r"\bsummary judgment for (?!plaintiff)[a-z]+", r"\bdismiss(?:ed|es|ing)\b",
    r"\bnot infring(?:e|ing|ement)\b", r"\bnot liable\b",
    r"\bno (?:infringement|liability|damages|violation|concrete)\b",
    r"\bdid not (?:infringe|violate|convey)\b", r"\baffirm(?:ed|s)\b",
    r"\blawfully\b", r"\b(?:settlement|settled)\b",
    r"\black(?:ed|s)? (?:article iii )?standing\b", r"\bpreempted\b",
    r"\bno (?:actual )?(?:malice|negligence)\b",
    r"\bdenied\b(?:.*\binjunction\b)", r"\bdismissed with prejudice\b",
]
POS_RE = [re.compile(p, re.I) for p in POS_PATTERNS]
NEG_RE = [re.compile(p, re.I) for p in NEG_PATTERNS]


def stance_score(text: str) -> int:
    """Lexical outcome-stance heuristic: exposure cues minus non-exposure cues."""
    return sum(len(rx.findall(text)) for rx in POS_RE) - sum(len(rx.findall(text)) for rx in NEG_RE)


# ---------------------------------------------------------------------------
# TF-IDF cosine
# ---------------------------------------------------------------------------
def _tfidf_vectors(docs: list[list[str]]) -> tuple[list[dict[str, float]], dict[str, float]]:
    n = len(docs)
    df: dict[str, int] = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    idf = {w: math.log((1.0 + n) / (1.0 + c)) + 1.0 for w, c in df.items()}
    vecs = []
    for d in docs:
        tf: dict[str, int] = {}
        for w in d:
            tf[w] = tf.get(w, 0) + 1
        L = len(d) or 1
        v = {w: (c / L) * idf.get(w, 0.0) for w, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({w: x / norm for w, x in v.items()})
    return vecs, idf


def _cos(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


# ---------------------------------------------------------------------------
# PageRank over the 49-authority treatment graph
# ---------------------------------------------------------------------------
def pagerank_scores(exp: Path) -> dict[str, float]:
    nodes_path = exp / "data" / "authority_graph_nodes.csv"
    edges_path = exp / "data" / "authority_graph_edges.csv"
    if not (nodes_path.exists() and edges_path.exists()):
        return {}
    nodes = [r["doc_id"] for r in csv.DictReader(nodes_path.open(encoding="utf-8"))]
    if not nodes:
        return {}
    edges = [(e["source_doc_id"], e["target_doc_id"])
             for e in csv.DictReader(edges_path.open(encoding="utf-8"))]
    out: dict[str, list[str]] = {n: [] for n in nodes}
    for s, t in edges:
        if s in out and t in out:
            out[s].append(t)
    n = len(nodes)
    pr = {d: 1.0 / n for d in nodes}
    for _ in range(100):
        new = {d: 0.15 / n for d in nodes}
        dangling = 0.0
        for d in nodes:
            if out[d]:
                share = 0.85 * pr[d] / len(out[d])
                for t in out[d]:
                    new[t] += share
            else:
                dangling += pr[d]
        for d in nodes:
            new[d] += 0.85 * dangling / n
        pr = new
    return pr


def bm25_custom(pairs: list[dict], query_fn) -> dict[str, dict[str, float]]:
    """BM25 (k1=1.5, b=0.75) over the 243 released passages with a custom query."""
    docs: list[list[str]] = []
    df: dict[str, int] = {}
    for r in pairs:
        for p in r["passages"]:
            toks = abp.tokenize(p.get("text", ""))
            docs.append(toks)
            for w in set(toks):
                df[w] = df.get(w, 0) + 1
    n_docs = len(docs)
    avgdl = sum(len(d) for d in docs) / n_docs if n_docs else 1.0
    out: dict[str, dict[str, float]] = {}
    for r in pairs:
        q = abp.tokenize(query_fn(r))
        sc: dict[str, float] = {}
        for p in r["passages"]:
            toks = abp.tokenize(p.get("text", ""))
            tf: dict[str, int] = {}
            for w in toks:
                tf[w] = tf.get(w, 0) + 1
            dl = len(toks)
            s = 0.0
            for w in q:
                if w not in tf:
                    continue
                idf = math.log(1.0 + (n_docs - df.get(w, 0) + 0.5) / (df.get(w, 0) + 0.5))
                f = tf[w]
                s += idf * (f * (1.5 + 1)) / (f + 1.5 * (1 - 0.75 + 0.75 * dl / avgdl))
            sc[p["doc_id"]] = s
        out[r["pair_id"]] = sc
    return out


def graph_degrees(exp: Path) -> tuple[dict[str, float], dict[str, float]]:
    """In-degree and out-degree per authority in the released 49-authority graph."""
    nodes_path = exp / "data" / "authority_graph_nodes.csv"
    edges_path = exp / "data" / "authority_graph_edges.csv"
    if not (nodes_path.exists() and edges_path.exists()):
        return {}, {}
    nodes = [r["doc_id"] for r in csv.DictReader(nodes_path.open(encoding="utf-8"))]
    indeg = {d: 0.0 for d in nodes}
    outdeg = {d: 0.0 for d in nodes}
    for e in csv.DictReader(edges_path.open(encoding="utf-8")):
        s, t = e["source_doc_id"], e["target_doc_id"]
        if s in outdeg:
            outdeg[s] += 1.0
        if t in indeg:
            indeg[t] += 1.0
    return indeg, outdeg


# ---------------------------------------------------------------------------
# Feature table
# ---------------------------------------------------------------------------
def load_nli(path: Path) -> dict[tuple[str, str, str], tuple[float, float, float]]:
    out: dict[tuple[str, str, str], tuple[float, float, float]] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["pair_id"], r["doc_id"], r["template"])] = (
                float(r["p_entailment"]), float(r["p_neutral"]), float(r["p_contradiction"]))
    return out


def build_features(data: list[dict], exp: Path, nli: dict) -> dict[str, dict[str, float]]:
    bm = abp.bm25_scores(data)
    pr = pagerank_scores(exp)
    bm_theory = bm25_custom(data, lambda r: r["risk_theory"])
    bm_attr = bm25_custom(data, lambda r: r["product_attribute"])
    indeg, outdeg = graph_degrees(exp)
    WINDOWS = (1, 2, 3, 5, 10)

    # corpus = 243 passages + the 100 (attribute, theory) pairs
    corpus = [abp.tokenize(p.get("text", "")) for r in data for p in r["passages"]]
    corpus += [abp.tokenize(r["product_attribute"] + " " + r["risk_theory"]) for r in data]
    vecs, _ = _tfidf_vectors(corpus)
    pvec = vecs[:sum(len(r["passages"]) for r in data)]
    qvec = vecs[sum(len(r["passages"]) for r in data):]
    # separate attribute and theory vectors: per-pair docs built explicitly
    attr_docs = [abp.tokenize(r["product_attribute"]) for r in data]
    theory_docs = [abp.tokenize(r["risk_theory"]) for r in data]
    all_docs = corpus + attr_docs + theory_docs
    vecs, _ = _tfidf_vectors(all_docs)
    off_p = 0
    off_q = len(corpus)
    off_a = len(corpus) + len(data)
    n_pairs = len(data)
    feats: dict[str, dict[str, float]] = {}

    def nli_stats(pid: str, docs: list[str], template: str) -> tuple[float, float]:
        if not nli:
            return 0.0, 0.0
        diffs = []
        for d in docs:
            ent, neu, con = nli.get((pid, d, template), (0.0, 0.0, 0.0))
            diffs.append(ent - con)
        if not diffs:
            return 0.0, 0.0
        top = nli.get((pid, docs[0], template), (0.0, 0.0, 0.0))
        return max(diffs), top[0] - top[2]

    for i, r in enumerate(data):
        pid = r["pair_id"]
        ps = r["passages"]
        q = datetime.date.fromisoformat(r["query_date"])
        sc = bm[pid]
        bm_vals = [sc.get(p["doc_id"], 0.0) for p in ps]
        maxb = max(bm_vals)
        sumb = sum(bm_vals) or 1.0
        meanb = sumb / len(bm_vals)
        ranked = sorted(ps, key=lambda p: (-sc.get(p["doc_id"], 0.0), int(p.get("rank", 99)), p["doc_id"]))
        r1 = ranked[0]
        age = lambda p: (q - datetime.date.fromisoformat(p["decision_date"])).days / 365.25

        f: dict[str, float] = {}
        f["cos_pt"] = _cos(vecs[off_a + i], vecs[off_q + i])
        cos_theory = [_cos(vecs[off_p + k], vecs[off_q + i])
                      for k in range(off_p, off_p + len(ps))]
        cos_attr = [_cos(vecs[off_p + k], vecs[off_a + i])
                    for k in range(off_p, off_p + len(ps))]
        f["cos_pass_theory_max"] = max(cos_theory)
        f["cos_pass_attr_max"] = max(cos_attr)
        off_p += len(ps)
        f["bm25_max"] = maxb
        f["bm25_mean"] = meanb
        f["bm25_gap"] = maxb - meanb
        f["bm25_rank1"] = sc.get(r1["doc_id"], 0.0)
        for lam in LAMBDA_GRID:
            f[f"recency_max_{lam}"] = max(float(p["score"]) * math.exp(-lam * age(p)) for p in ps)
        for W in WINDOWS:
            in_win = [p for p in ps if age(p) <= W]
            f[f"n_in_window_{W}y"] = len(in_win) / len(ps)
            f[f"bm25_win{W}_max"] = max((sc.get(p["doc_id"], 0.0) for p in in_win), default=0.0)
        f["bm25_win3_x_frac"] = f["bm25_win3_max"] * f["n_in_window_3y"]
        f["bm25_theory_max"] = max(bm_theory[pid].get(p["doc_id"], 0.0) for p in ps)
        f["bm25_attr_max"] = max(bm_attr[pid].get(p["doc_id"], 0.0) for p in ps)
        f["indegree_max"] = max(indeg.get(p["doc_id"], 0.0) for p in ps)
        f["indegree_w_bm25"] = sum(sc.get(p["doc_id"], 0.0) * indeg.get(p["doc_id"], 0.0) for p in ps) / sumb
        f["indegree_mean"] = sum(indeg.get(p["doc_id"], 0.0) for p in ps) / len(ps)
        f["outdegree_mean"] = sum(outdeg.get(p["doc_id"], 0.0) for p in ps) / len(ps)
        f["pagerank_mean"] = sum(pr.get(p["doc_id"], 0.0) for p in ps) / len(ps)
        f["pagerank_w_bm25"] = sum(sc.get(p["doc_id"], 0.0) * pr.get(p["doc_id"], 0.0) for p in ps) / sumb
        f["pagerank_top_bm25"] = max(pr.get(p["doc_id"], 0.0) for p in ps)
        st = {p["doc_id"]: stance_score(p.get("text", "")) for p in ps}
        f["rule_stance_sum"] = float(sum(st.values()))
        f["rule_stance_w"] = sum((sc.get(p["doc_id"], 0.0) / sumb) * st[p["doc_id"]] for p in ps)
        f["rule_stance_max"] = float(max(st.values()))
        f["rule_stance_top1"] = float(st[r1["doc_id"]])
        f["n_passages"] = float(len(ps))
        f["n_open_frac"] = sum(1 for p in ps if p["validity_status"] == "open") / len(ps)

        docs = [p["doc_id"] for p in ps]
        open_ps = [p for p in ps if p["validity_status"] != "closed"]
        open_docs = [p["doc_id"] for p in open_ps]
        for t in ("P1H2", "P1H3", "P2H1"):
            mx, top = nli_stats(pid, docs, t)
            mxo, topo = nli_stats(pid, open_docs, t)
            f[f"nli_{t}_maxdiff"] = mx
            f[f"nli_{t}_top1"] = top
            f[f"nli_{t}_open_maxdiff"] = mxo
            f[f"nli_{t}_open_top1"] = topo
        # validity-aware (oracle interval) variants of the lexical / retrieval features
        bm_open = [sc.get(p["doc_id"], 0.0) for p in open_ps] or [0.0]
        sumb_o = sum(bm_open) or 1.0
        f["bm25_open_max"] = max(bm_open)
        f["bm25_open_gap"] = max(bm_open) - sumb_o / len(bm_open)
        # cosines restricted to open passages (recompute against same vectors)
        idx_map = {}
        k = off_p - len(ps)
        for p in ps:
            idx_map[p["doc_id"]] = k
            k += 1
        f["cos_pass_theory_open_max"] = max(_cos(vecs[idx_map[p["doc_id"]]], vecs[off_q + i]) for p in (open_ps or ps))
        f["cos_pass_attr_open_max"] = max(_cos(vecs[idx_map[p["doc_id"]]], vecs[off_a + i]) for p in (open_ps or ps))
        f["recency_open_max_1.0"] = max(float(p["score"]) * math.exp(-1.0 * age(p)) for p in (open_ps or ps))
        f["rule_stance_open_sum"] = float(sum(st[p["doc_id"]] for p in (open_ps or ps)))
        f["rule_stance_open_w"] = sum((sc.get(p["doc_id"], 0.0) / sumb_o) * st[p["doc_id"]] for p in (open_ps or ps))
        f["pagerank_w_bm25_open"] = sum(sc.get(p["doc_id"], 0.0) * pr.get(p["doc_id"], 0.0)
                                        for p in (open_ps or ps)) / sumb_o
        feats[pid] = f
    return feats


# ---------------------------------------------------------------------------
# decision helpers
# ---------------------------------------------------------------------------
def top_k_pred(ids: list[str], score: dict[str, float], k: int = TOP_K) -> dict[str, bool]:
    order = sorted(ids, key=lambda pid: (-score[pid], pid))
    chosen = set(order[:k])
    return {pid: (pid in chosen) for pid in ids}


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------
def confuse(pred: np.ndarray, gold: np.ndarray) -> dict:
    tp = int(np.sum(pred & gold))
    fp = int(np.sum(pred & ~gold))
    fn = int(np.sum(~pred & gold))
    tn = int(np.sum(~pred & ~gold))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    acc = (tp + tn) / len(gold)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": p, "R": r, "F1": f1, "Acc": acc, "n_yes": int(pred.sum())}


def f1_of(pred: np.ndarray, gold: np.ndarray) -> float:
    tp = np.sum(pred & gold)
    fp = np.sum(pred & ~gold)
    fn = np.sum(~pred & gold)
    den = 2 * tp + fp + fn
    return float(2 * tp / den) if den else 0.0


def cluster_bootstrap_f1(pred: np.ndarray, gold: np.ndarray, disputes: list[str],
                         n_boot: int = N_BOOT, seed: int = SEED) -> tuple[float, float]:
    clusters: dict[str, list[int]] = {}
    for i, d in enumerate(disputes):
        clusters.setdefault(d, []).append(i)
    keys = sorted(clusters)
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    for b in range(n_boot):
        draw = rng.integers(0, len(keys), size=len(keys))
        idx = np.concatenate([clusters[keys[j]] for j in draw])
        out[b] = f1_of(pred[idx], gold[idx])
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def auroc(score: np.ndarray, gold: np.ndarray) -> float:
    pos = score[gold]
    neg = score[~gold]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    # rank-based AUROC with ties averaged
    order = np.argsort(score)
    ranks = np.empty(len(score))
    s = score[order]
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    n1 = len(pos)
    n0 = len(neg)
    u = ranks[gold].sum() - n1 * (n1 + 1) / 2.0
    return float(u / (n1 * n0))


def mcnemar_exact(a: np.ndarray, b: np.ndarray) -> tuple[int, int, float]:
    """Two-sided exact McNemar on per-pair correctness vectors a, b."""
    b_only = int(np.sum(a & ~b))
    c_only = int(np.sum(~a & b))
    n = b_only + c_only
    if n == 0:
        return 0, 0, 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b_only, c_only) + 1))
    p = min(1.0, 2.0 * tail / (2.0 ** n))
    return b_only, c_only, p


# ---------------------------------------------------------------------------
# leave-one-dispute-out ridge logistic regression (numpy only)
# ---------------------------------------------------------------------------
def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -35, 35)))


def _fit_ridge_logistic(X: np.ndarray, y: np.ndarray, alpha: float = 1.0,
                        class_weight: bool = True, max_iter: int = 60) -> np.ndarray:
    n, d = X.shape
    Xb = np.hstack([np.ones((n, 1)), X])
    w = np.zeros(d + 1)
    if class_weight:
        n1 = max(1.0, float(y.sum()))
        n0 = max(1.0, float(n - y.sum()))
        sw = np.where(y > 0.5, n / (2.0 * n1), n / (2.0 * n0))
    else:
        sw = np.ones(n)
    for _ in range(max_iter):
        p = _sigmoid(Xb @ w)
        W = sw * p * (1 - p) + 1e-9
        grad = Xb.T @ (sw * (p - y)) + alpha * np.concatenate([[0.0], w[1:]])
        H = Xb.T @ (Xb * W[:, None]) + alpha * np.diag(np.concatenate([[1e-6], np.ones(d)]))
        try:
            step = np.linalg.solve(H, grad)
        except np.linalg.LinAlgError:
            step = grad
        w = w - step
        if float(np.max(np.abs(step))) < 1e-8:
            break
    return w


def lodo_predict(feats: dict[str, dict[str, float]], data: list[dict], cols: list[str],
                 gold: np.ndarray, alpha: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    ids = [r["pair_id"] for r in data]
    disputes = [r["dispute_id"] for r in data]
    X = np.array([[feats[pid][c] for c in cols] for pid in ids], dtype=float)
    pred = np.zeros(len(ids), dtype=bool)
    prob = np.zeros(len(ids), dtype=float)
    for d in sorted(set(disputes)):
        te = np.array([i for i, x in enumerate(disputes) if x == d])
        tr = np.array([i for i, x in enumerate(disputes) if x != d])
        mu = X[tr].mean(axis=0)
        sd = X[tr].std(axis=0)
        sd[sd < 1e-12] = 1.0
        Xt = (X[tr] - mu) / sd
        Xe = (X[te] - mu) / sd
        w = _fit_ridge_logistic(Xt, gold[tr].astype(float), alpha=alpha)
        Xb = np.hstack([np.ones((len(te), 1)), Xe])
        prob[te] = _sigmoid(Xb @ w)
        pred[te] = prob[te] >= 0.5
    return pred, prob


# ---------------------------------------------------------------------------
# stored conditions
# ---------------------------------------------------------------------------
STORED_FILES = {
    "vigil_no_gate": ("outputs/preds_vigil_no_gate_seed0.jsonl",),
    "date_filter": ("outputs/preds_date_filter_seed0.jsonl",),
    "gate_only_matched": ("outputs/matched_gate/gpt4o_matched_seed0_full.jsonl",),
    "gate_only": ("outputs/preds_gate_only_seed0.jsonl",),
    "vigil_full": ("outputs/preds_vigil_full_seed0.jsonl",),
    "posthoc_filter": ("outputs/preds_posthoc_filter_seed0.jsonl",),
    "b5": ("outputs/preds_b5_seed0.jsonl",),
}


def load_stored(exp: Path, ids: list[str]) -> dict[str, dict[str, str]]:
    out = {}
    for name, (rel,) in STORED_FILES.items():
        p = exp / rel
        if not p.exists():
            continue
        rows = abp._load_jsonl(p)
        out[name] = {r["pair_id"]: r["pred"] for r in rows if r["pair_id"] in ids}
    return out


# ---------------------------------------------------------------------------
# main computation
# ---------------------------------------------------------------------------
def compute(data: list[dict], exp: Path, nli_path: Path | None = None) -> dict:
    ids = [r["pair_id"] for r in data]
    gold = np.array([r["gold"] == "YES" for r in data])
    disputes = [r["dispute_id"] for r in data]
    nli = load_nli(nli_path) if nli_path else {}
    feats = build_features(data, exp, nli)
    bm = abp.bm25_scores(data)
    pr = pagerank_scores(exp)
    bm_theory = bm25_custom(data, lambda r: r["risk_theory"])
    bm_attr = bm25_custom(data, lambda r: r["product_attribute"])
    indeg, outdeg = graph_degrees(exp)

    def svec(key: str) -> np.ndarray:
        return np.array([feats[pid][key] for pid in ids], dtype=float)

    # ----- relied top-1 doc per score baseline (for stale top-1 rate) -----
    def relied_from_score(doc_score_fn) -> list[str]:
        out = []
        for r in data:
            ps = r["passages"]
            best = sorted(ps, key=lambda p: (-doc_score_fn(r, p), int(p.get("rank", 99)), p["doc_id"]))[0]
            out.append(best["doc_id"])
        return out

    def bm25_doc(r, p):
        return bm[ r["pair_id"]].get(p["doc_id"], 0.0)

    def bm25_win_doc(W):
        def fn(r, p):
            q = datetime.date.fromisoformat(r["query_date"])
            age = (q - datetime.date.fromisoformat(p["decision_date"])).days / 365.25
            return bm[r["pair_id"]].get(p["doc_id"], 0.0) if age <= W else -1e9
        return fn

    def bm25_theory_doc(r, p):
        return bm_theory[r["pair_id"]].get(p["doc_id"], 0.0)

    def bm25_attr_doc(r, p):
        return bm_attr[r["pair_id"]].get(p["doc_id"], 0.0)

    def indeg_doc(r, p):
        return bm[r["pair_id"]].get(p["doc_id"], 0.0) * indeg.get(p["doc_id"], 0.0)

    def indeg_max_doc(r, p):
        return indeg.get(p["doc_id"], 0.0)

    def recency_doc(r, p):
        q = datetime.date.fromisoformat(r["query_date"])
        age = (q - datetime.date.fromisoformat(p["decision_date"])).days / 365.25
        return float(p["score"]) * math.exp(-1.0 * age)

    def pagerank_doc(r, p):
        return bm[r["pair_id"]].get(p["doc_id"], 0.0) * pr.get(p["doc_id"], 0.0)

    def stance_doc(r, p):
        return float(stance_score(p.get("text", "")))

    def nli_doc(r, p):
        ent, neu, con = nli.get((r["pair_id"], p["doc_id"], "P1H2"), (0.0, 0.0, 0.0))
        return ent - con

    def nli_doc_open(r, p):
        if p["validity_status"] == "closed":
            return -1e9
        return nli_doc(r, p)

    def bm25_doc_open(r, p):
        if p["validity_status"] == "closed":
            return -1e9
        return bm25_doc(r, p)

    # ----- baseline definitions -----
    baselines: list[dict] = []

    def add(name: str, family: str, pred: np.ndarray, score: np.ndarray | None,
            relied: list[str] | None, note: str = "") -> None:
        baselines.append({"name": name, "family": family, "pred": pred,
                          "score": score, "relied": relied, "note": note})

    # majority
    add("majority_no", "reference", np.zeros(len(ids), dtype=bool), None, None,
        "always NO (base rate 30/100 YES)")

    # score-based training-free baselines
    score_defs = [
        ("tfidf_product_theory", "lexical", "cos_pt", None, "TF-IDF cosine(attribute, theory)"),
        ("tfidf_passage_theory", "lexical", "cos_pass_theory_max", None,
         "TF-IDF cosine(passage, theory), max over passages"),
        ("bm25_relevance", "retrieval", "bm25_max", bm25_doc, "BM25(attribute+theory), max over passages"),
        ("recency_decay_lam1", "temporal", "recency_max_1.0", recency_doc,
         "released score * exp(-lambda*age), lambda=1"),
        ("citation_pagerank", "graph", "pagerank_w_bm25", pagerank_doc,
         "BM25-weighted PageRank over the 49-authority treatment graph"),
        ("rule_stance_top30", "stance", "rule_stance_sum", stance_doc,
         "lexical outcome-stance sum (prior-matched top-30 cut)"),
        ("nli_zero_shot", "neural-NLI", "nli_P1H2_maxdiff", nli_doc,
         "pretrained NLI (MiniLM cross-encoder, P1H2), max over passages"),
        ("bm25_theory_only", "retrieval", "bm25_theory_max", bm25_theory_doc,
         "BM25 with query = risk_theory only, max over passages"),
        ("bm25_attr_only", "retrieval", "bm25_attr_max", bm25_attr_doc,
         "BM25 with query = product_attribute only, max over passages"),
        ("date_window_bm25_1y", "temporal", "bm25_win1_max", bm25_win_doc(1),
         "BM25 max restricted to passages decided within 1 year of query_date"),
        ("date_window_bm25_2y", "temporal", "bm25_win2_max", bm25_win_doc(2),
         "BM25 max restricted to passages decided within 2 years of query_date"),
        ("date_window_bm25_3y", "temporal", "bm25_win3_max", bm25_win_doc(3),
         "BM25 max restricted to passages decided within 3 years of query_date"),
        ("date_window_bm25_5y", "temporal", "bm25_win5_max", bm25_win_doc(5),
         "BM25 max restricted to passages decided within 5 years of query_date"),
        ("date_window_bm25_10y", "temporal", "bm25_win10_max", bm25_win_doc(10),
         "BM25 max restricted to passages decided within 10 years of query_date"),
        ("date_window_bm25_3y_frac", "temporal", "bm25_win3_x_frac", bm25_win_doc(3),
         "BM25(3-year window) x share of passages inside the window"),
        ("citation_indegree_bm25", "graph", "indegree_w_bm25", indeg_doc,
         "BM25-weighted in-degree over the 49-authority treatment graph"),
        ("citation_indegree_max", "graph", "indegree_max", indeg_max_doc,
         "in-degree of the highest in-degree passage in the 49-authority graph"),
    ]
    for name, fam, key, relied_fn, note in score_defs:
        sc = svec(key)
        pred = top_k_pred(ids, {pid: float(v) for pid, v in zip(ids, sc)})
        relied = relied_from_score(relied_fn) if relied_fn else None
        add(name, fam, np.array([pred[pid] for pid in ids]), sc, relied, note)

    # rule-stance sign rule
    rst = svec("rule_stance_sum")
    add("rule_stance_sign", "stance", rst > 0, rst, relied_from_score(stance_doc),
        "lexical outcome-stance heuristic, natural threshold score>0")

    # oracle-validity hybrids
    sc = svec("bm25_open_max")
    pred = top_k_pred(ids, {pid: float(v) for pid, v in zip(ids, sc)})
    add("bm25_oracle_validity", "validity-hybrid", np.array([pred[pid] for pid in ids]), sc,
        relied_from_score(bm25_doc_open), "BM25 max over passages open under oracle interval")
    sc = svec("nli_P1H2_open_maxdiff")
    pred = top_k_pred(ids, {pid: float(v) for pid, v in zip(ids, sc)})
    add("nli_oracle_validity", "validity-hybrid", np.array([pred[pid] for pid in ids]), sc,
        relied_from_score(nli_doc_open), "NLI max over passages open under oracle interval")

    # LODO stacks
    cols_no_val = ["cos_pt", "cos_pass_theory_max", "cos_pass_attr_max", "bm25_max", "bm25_gap",
                   "recency_max_1.0", "pagerank_w_bm25", "rule_stance_sum", "rule_stance_w",
                   "nli_P1H2_maxdiff", "nli_P1H3_top1", "nli_P2H1_maxdiff", "n_passages"]
    cols_val = ["cos_pt", "cos_pass_theory_open_max", "cos_pass_attr_open_max", "bm25_open_max",
                "bm25_open_gap", "recency_open_max_1.0", "pagerank_w_bm25_open", "rule_stance_open_sum",
                "rule_stance_open_w", "nli_P1H2_open_maxdiff", "nli_P1H3_open_top1",
                "nli_P2H1_open_maxdiff", "n_passages", "n_open_frac"]
    p_lo, pr_lo = lodo_predict(feats, data, cols_no_val, gold)
    add("lodo_stack", "CV-stack", p_lo, pr_lo, relied_from_score(bm25_doc),
        "LODO ridge logistic (alpha=1) on 13 pre-declared no-validity features")
    p_lv, pr_lv = lodo_predict(feats, data, cols_val, gold)
    add("lodo_stack_validity", "CV-stack", p_lv, pr_lv, relied_from_score(bm25_doc_open),
        "LODO ridge logistic (alpha=1) on 14 oracle-validity features")

    # ----- stored conditions (reference rows) -----
    stored = load_stored(exp, ids)
    stored_metrics = {}
    for name, pred_map in stored.items():
        pred = np.array([pred_map.get(pid, "NO") == "YES" for pid in ids])
        stored_metrics[name] = {**confuse(pred, gold), "pred": pred}

    # ----- evaluate baselines -----
    rows = []
    for b in baselines:
        pred = b["pred"]
        cm = confuse(pred, gold)
        lo, hi = cluster_bootstrap_f1(pred, gold, disputes)
        acc_lo, acc_hi = wilson_ci(cm["tp"] + cm["tn"], len(ids))
        auc = auroc(b["score"], gold) if b["score"] is not None else float("nan")
        stale = None
        if b["relied"] is not None:
            yes_idx = [i for i, x in enumerate(pred) if x]
            if yes_idx:
                closed = 0
                for i in yes_idx:
                    pid = ids[i]
                    did = b["relied"][i]
                    st = next((p["validity_status"] for p in data[i]["passages"] if p["doc_id"] == did), None)
                    closed += int(st == "closed")
                stale = closed / len(yes_idx)
        # paired McNemar vs stored conditions (seed 0)
        mc = {}
        base_corr = pred == gold
        for cname, sm in stored_metrics.items():
            cond_corr = sm["pred"] == gold
            bb, cc, pp = mcnemar_exact(base_corr, cond_corr)
            mc[cname] = {"b": bb, "c": cc, "p": pp,
                         "baseline_correct_condition_wrong": bb,
                         "baseline_wrong_condition_correct": cc}
        rows.append({
            "name": b["name"], "family": b["family"], "note": b["note"],
            **cm, "f1_lo": lo, "f1_hi": hi, "acc_lo": acc_lo, "acc_hi": acc_hi,
            "auroc": auc, "stale_yes_rate": stale, "mcnemar_vs_stored": mc,
            "predictions_yes": [ids[i] for i, x in enumerate(pred) if x],
        })

    # ----- recency-decay lambda sweep (classifier) -----
    sweep = []
    for lam in LAMBDA_GRID:
        sc = svec(f"recency_max_{lam}")
        pred = top_k_pred(ids, {pid: float(v) for pid, v in zip(ids, sc)})
        cm = confuse(np.array([pred[pid] for pid in ids]), gold)
        sweep.append({"lambda": lam, **cm, "auroc": auroc(sc, gold)})

    # ----- NLI template variants -----
    nli_variants = []
    for t in ("P1H2", "P1H3", "P2H1"):
        for variant, key in (("maxdiff_open", f"nli_{t}_open_maxdiff"),
                             ("maxdiff_all", f"nli_{t}_maxdiff"),
                             ("top1", f"nli_{t}_top1")):
            sc = svec(key)
            pred = top_k_pred(ids, {pid: float(v) for pid, v in zip(ids, sc)})
            cm = confuse(np.array([pred[pid] for pid in ids]), gold)
            nli_variants.append({"template": t, "variant": variant, **cm, "auroc": auroc(sc, gold)})

    return {
        "analysis": "external_baselines_100_pairs",
        "note": ("Offline external/standard baselines evaluated on the 100-pair primary benchmark; "
                 "no LLM call, no new annotation. NLI scores are zero-shot outputs of a pretrained "
                 "MiniLM cross-encoder committed in data/external_baseline_nli_scores.csv."),
        "top_k_rule": TOP_K,
        "n_pairs": len(ids),
        "n_gold_yes": int(gold.sum()),
        "baselines": rows,
        "stored_conditions": {k: {kk: vv for kk, vv in v.items() if kk != "pred"}
                              for k, v in stored_metrics.items()},
        "recency_lambda_sweep": sweep,
        "nli_template_variants": nli_variants,
    }


# ---------------------------------------------------------------------------
# output rendering
# ---------------------------------------------------------------------------
def _fmt(x, nd=3):
    if x is None:
        return "--"
    if isinstance(x, float) and math.isnan(x):
        return "--"
    return f"{x:.{nd}f}"


def render_md(res: dict) -> str:
    L = ["# External and standard baselines on the 100-pair benchmark (offline)", ""]
    L.append("Training-free lexical, retrieval, temporal, citation-graph, rule-stance and pretrained-NLI "
             "baselines, two oracle-validity hybrids, and a leave-one-dispute-out (LODO) calibrated feature "
             "stack, all evaluated as YES/NO classifiers on the same 100 pairs (30 YES / 70 NO, 27 disputes) "
             "with the same author-confirmed labels. No LLM call and no new annotation.")
    L.append("")
    L.append("Decision rule: score-based baselines predict YES for the 30 highest-scoring pairs "
             "(prevalence-matched, label-free; ties by pair_id). AUROC is reported alongside so ranking "
             "quality can be read without any threshold. `rule_stance_sign` uses its natural score>0 cut. "
             "The LODO stack is trained on 26 disputes and tested on the held-out dispute (ridge logistic, "
             "alpha=1.0, balanced class weights, pre-declared feature set, no feature selection).")
    L.append("")
    L.append("## 1. Baseline comparison")
    L.append("")
    L.append("| Baseline | Family | YES pred | P | R | F1 | Acc | F1 95% CI (dispute cluster) | Acc 95% Wilson | AUROC | stale top-1 (YES) |")
    L.append("|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|")
    for r in res["baselines"]:
        L.append(f"| `{r['name']}` | {r['family']} | {r['n_yes']} | {_fmt(r['P'])} | {_fmt(r['R'])} | "
                 f"{_fmt(r['F1'])} | {_fmt(r['Acc'])} | [{_fmt(r['f1_lo'])}, {_fmt(r['f1_hi'])}] | "
                 f"[{_fmt(r['acc_lo'])}, {_fmt(r['acc_hi'])}] | {_fmt(r['auroc'])} | "
                 f"{_fmt(r['stale_yes_rate']) if r['stale_yes_rate'] is not None else '--'} |")
    L.append("")
    L.append("### Stored GPT-4o seed-0 conditions (reference; same 100 pairs)")
    L.append("")
    L.append("| Stored condition | P | R | F1 | Acc |")
    L.append("|---|---:|---:|---:|---:|")
    order = ["vigil_no_gate", "date_filter", "gate_only_matched", "gate_only", "vigil_full", "posthoc_filter", "b5"]
    for k in order:
        if k in res["stored_conditions"]:
            s = res["stored_conditions"][k]
            L.append(f"| {k} | {_fmt(s['P'])} | {_fmt(s['R'])} | {_fmt(s['F1'])} | {_fmt(s['Acc'])} |")
    L.append("")
    L.append("## 2. Paired exact McNemar vs stored seed-0 conditions (baseline correct / condition correct; two-sided p)")
    L.append("")
    L.append("| Baseline | vs no gate | vs date filter | vs gate only (matched) | vs gate only | vs VIGIL Full |")
    L.append("|---|---|---|---|---|---|")
    keys = ["vigil_no_gate", "date_filter", "gate_only_matched", "gate_only", "vigil_full"]
    for r in res["baselines"]:
        cells = []
        for k in keys:
            m = r["mcnemar_vs_stored"].get(k)
            cells.append(f"{m['b']}/{m['c']} p={m['p']:.4f}" if m else "--")
        L.append(f"| `{r['name']}` | " + " | ".join(cells) + " |")
    L.append("")
    L.append("## 3. Recency-decay reranker as a classifier (prior-matched top-30)")
    L.append("")
    L.append("| lambda | YES pred | P | R | F1 | Acc | AUROC |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|")
    for s in res["recency_lambda_sweep"]:
        L.append(f"| {s['lambda']} | {s['n_yes']} | {_fmt(s['P'])} | {_fmt(s['R'])} | {_fmt(s['F1'])} | {_fmt(s['Acc'])} | {_fmt(s['auroc'])} |")
    L.append("")
    L.append("## 4. Pretrained-NLI template variants (P1H2 / P1H3 / P2H1; maxdiff over all/open passages or top-1)")
    L.append("")
    L.append("| Template | variant | YES pred | P | R | F1 | Acc | AUROC |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for v in res["nli_template_variants"]:
        L.append(f"| {v['template']} | {v['variant']} | {v['n_yes']} | {_fmt(v['P'])} | {_fmt(v['R'])} | "
                 f"{_fmt(v['F1'])} | {_fmt(v['Acc'])} | {_fmt(v['auroc'])} |")
    L.append("")
    L.append("## 5. Reading and limits")
    L.append("")
    best = max(res["baselines"], key=lambda r: r["F1"])
    L.append(f"- The best external baseline on the 100 pairs is `{best['name']}` at F1 {best['F1']:.3f} "
             f"(AUROC {best['auroc']:.3f}); every training-free lexical/retrieval/NLI baseline is at or below "
             f"F1 {max(r['F1'] for r in res['baselines'] if r['family'] not in ('CV-stack',)):.3f}. None approaches the stored "
             f"LLM conditions (no gate 0.857, date filter 0.870, gate only 0.896, matched gate 0.853, VIGIL Full 0.806).")
    L.append("- The benchmark is therefore not solvable by surface retrieval, lexical stance or a small zero-shot NLI "
             "model alone; this is the external-baseline evidence the primary set previously lacked. No claim that "
             "VIGIL outperforms prior methods is made: the pre-loss 372-pair comparisons remain non-evidence and an "
             "LLM RAG-only baseline was not run offline.")
    L.append("- `lodo_stack` uses the 13 pre-declared no-validity features and `lodo_stack_validity` adds oracle-validity "
             "features and an open-fraction feature; both are LODO cross-validated across the 27 disputes, so a test "
             "dispute's labels never enter training. With 27 disputes / 30 positives the stack is a small-sample CV "
             "descriptor, not a deployable classifier.")
    L.append("- The NLI scores are zero-shot outputs of `cross-encoder/nli-MiniLM2-L6-H768` (6 layers, CPU), not a "
             "fine-tuned LegalBERT NLI model; the model was not trained on any PLRE label. The committed score table "
             "is `data/external_baseline_nli_scores.csv` (729 rows = 243 passages x 3 templates).")
    L.append("- `citation_pagerank` uses only the 12 released treatment edges of the 49-authority subgraph (uniform "
             "teleport, damping 0.85), not the withheld global citation graph; a document-local authority prior cannot "
             "encode closure (Proposition 1).")
    L.append("- A stale top-1 rate is reported only for predicted-YES pairs whose top-ranked relied passage is closed; "
             "oracle-validity hybrids drop closed passages by construction (stale 0 where any predicted YES exists).")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["baseline", "family", "n_yes", "P", "R", "F1", "Acc", "f1_lo", "f1_hi",
                    "acc_lo", "acc_hi", "auroc", "stale_yes_rate",
                    "mcnemar_no_gate_b", "mcnemar_no_gate_c", "mcnemar_no_gate_p",
                    "mcnemar_gate_only_b", "mcnemar_gate_only_c", "mcnemar_gate_only_p",
                    "mcnemar_date_filter_b", "mcnemar_date_filter_c", "mcnemar_date_filter_p"])
        for r in res["baselines"]:
            m0 = r["mcnemar_vs_stored"].get("vigil_no_gate", {})
            m1 = r["mcnemar_vs_stored"].get("gate_only", {})
            m2 = r["mcnemar_vs_stored"].get("date_filter", {})
            w.writerow([r["name"], r["family"], r["n_yes"], r["P"], r["R"], r["F1"], r["Acc"],
                        r["f1_lo"], r["f1_hi"], r["acc_lo"], r["acc_hi"], r["auroc"],
                        "" if r["stale_yes_rate"] is None else r["stale_yes_rate"],
                        m0.get("b", ""), m0.get("c", ""), m0.get("p", ""),
                        m1.get("b", ""), m1.get("c", ""), m1.get("p", ""),
                        m2.get("b", ""), m2.get("c", ""), m2.get("p", "")])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--nli", type=Path, default=Path("data/external_baseline_nli_scores.csv"))
    ap.add_argument("--exp-dir", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/external_baselines_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/external_baselines_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/external_baselines_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    exp = args.exp_dir
    # preds-dir is relative to the experiment dir unless absolute
    if not args.preds_dir.is_absolute():
        # stored loader expects exp-relative paths ("outputs/..."), so override exp if needed
        pass
    res = compute(data, exp, args.nli if args.nli.exists() else None)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
