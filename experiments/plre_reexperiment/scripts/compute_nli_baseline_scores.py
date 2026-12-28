#!/usr/bin/env python3
"""Optional generator for the pretrained-NLI baseline scores on the 100 pairs.

This is the ONLY script in the release that needs the optional NLI extra
(``transformers`` + ``torch`` + a cached HuggingFace model).  It is run once,
offline, to produce the committed score table
``data/external_baseline_nli_scores.csv`` (pair_id, doc_id, template,
p_entailment, p_neutral, p_contradiction) that
``scripts/analyze_external_baselines.py`` reads.  The analysis itself, the
tests and ``reproduce_vigil.py`` never need the model or network: they only
read the committed score table.

Model: cross-encoder/nli-MiniLM2-L6-H768 (a small pretrained 3-way NLI
cross-encoder; 6 layers, CPU-friendly).  No fine-tuning was done on the 100
pairs or on any PLRE label: the scores are zero-shot outputs of a generic
NLI model applied to the released passage text.

Template (subject, hypothesis) pairs, all fixed before scoring:
  P1H2  premise = passage text
        hypothesis = "The product described as '<attribute>' creates legal
                      exposure for <risk_theory>."
  P1H3  premise = passage text
        hypothesis = "This authority establishes that the described product
                      (<attribute>) creates risk under <risk_theory>."
  P2H1  premise = "Authority: <passage text>\\nProduct: <attribute>"
        hypothesis = "The product creates liability exposure under the legal
                      risk theory: <risk_theory>."

Usage (needs: pip install torch transformers; downloads ~90 MB once)
  python scripts/compute_nli_baseline_scores.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --out data/external_baseline_nli_scores.csv \\
      --meta data/external_baseline_nli_scores.meta.json
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

MODEL_NAME = "cross-encoder/nli-MiniLM2-L6-H768"
MAX_LENGTH = 384
BATCH = 16

TEMPLATES = {
    "P1H2": (
        lambda r, p: p["text"],
        lambda r, p: f"The product described as '{r['product_attribute']}' creates legal exposure for {r['risk_theory']}.",
    ),
    "P1H3": (
        lambda r, p: p["text"],
        lambda r, p: f"This authority establishes that the described product ({r['product_attribute']}) creates risk under {r['risk_theory']}.",
    ),
    "P2H1": (
        lambda r, p: f"Authority: {p['text']}\nProduct: {r['product_attribute']}",
        lambda r, p: f"The product creates liability exposure under the legal risk theory: {r['risk_theory']}.",
    ),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("data/external_baseline_nli_scores.csv"))
    ap.add_argument("--meta", type=Path, default=Path("data/external_baseline_nli_scores.meta.json"))
    args = ap.parse_args()

    import numpy as np
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
    model.eval()
    id2label = {int(k): v for k, v in model.config.id2label.items()}
    col = {v: k for k, v in id2label.items()}
    for need in ("entailment", "neutral", "contradiction"):
        if need not in col:
            raise SystemExit(f"model labels missing {need}: {id2label}")

    rows = []
    for tname, (prem_fn, hyp_fn) in TEMPLATES.items():
        pairs = []
        keys = []
        for r in data:
            for p in r["passages"]:
                pairs.append((prem_fn(r, p), hyp_fn(r, p)))
                keys.append((r["pair_id"], p["doc_id"]))
        probs = []
        for i in range(0, len(pairs), BATCH):
            b = pairs[i:i + BATCH]
            x = tok([a for a, _ in b], [h for _, h in b], return_tensors="pt",
                    truncation=True, max_length=MAX_LENGTH, padding=True)
            with torch.no_grad():
                pr = torch.softmax(model(**x).logits, dim=-1).numpy()
            probs.append(pr)
        pr = np.vstack(probs)
        for (pid, did), row in zip(keys, pr):
            rows.append({
                "pair_id": pid, "doc_id": did, "template": tname,
                "p_entailment": f"{row[col['entailment']]:.6f}",
                "p_neutral": f"{row[col['neutral']]:.6f}",
                "p_contradiction": f"{row[col['contradiction']]:.6f}",
            })

    with args.out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "doc_id", "template", "p_entailment",
                                          "p_neutral", "p_contradiction"])
        w.writeheader()
        w.writerows(rows)

    meta = {
        "model": MODEL_NAME,
        "model_revision": getattr(model.config, "_commit_hash", None),
        "max_length": MAX_LENGTH,
        "templates": list(TEMPLATES),
        "n_rows": len(rows),
        "n_pairs": len(data),
        "n_passages": len(rows) // len(TEMPLATES),
        "note": ("Zero-shot generic NLI cross-encoder scores (no fine-tuning on PLRE labels); "
                 "generated once and committed so the analysis needs no model or network."),
    }
    args.meta.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows to {args.out} (model {MODEL_NAME})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
