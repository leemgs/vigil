"""Checks the across-seed summary on hand-made predictions (no API calls).

The paper's §5.4 quotes the F1 mean and standard deviation over seeds 0 and 1;
this test pins the arithmetic of that summary so the text and the script cannot
drift apart.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import multi_seed_summary as mss  # noqa: E402

DATA = [
    {"pair_id": "p1", "query_date": "2024-01-01", "passages": [
        {"doc_id": "c", "validity_status": "closed"}, {"doc_id": "o", "validity_status": "open"}]},
    {"pair_id": "p2", "query_date": "2024-01-01", "passages": [
        {"doc_id": "n", "validity_status": "narrowed"}]},
    {"pair_id": "p3", "query_date": "2024-01-01", "passages": [
        {"doc_id": "o3", "validity_status": "open"}]},
]


def pred(system: str, pid: str, gold: str, p: str, cited: list[str], seed: int) -> dict:
    return {"system": system, "seed": seed, "pair_id": pid, "gold": gold, "pred": p,
            "supporting_doc_ids": cited, "shown_doc_ids": [x["doc_id"] for x in next(r for r in DATA if r["pair_id"] == pid)["passages"]]}


# seed 0: vigil_full answers YES on p1 (wrong, cites the closed passage it never
# sees in the gated condition, so that citation counts as stale) and p2; gate
# only gets both right.  seed 1: vigil_full adds p3 as well.
PREDS = {
    0: {
        "vigil_full": [pred("vigil_full", "p1", "NO", "YES", ["c"], 0),
                       pred("vigil_full", "p2", "YES", "NO", [], 0),
                       pred("vigil_full", "p3", "YES", "YES", ["o3"], 0)],
        "gate_only": [pred("gate_only", "p1", "NO", "NO", ["o"], 0),
                      pred("gate_only", "p2", "YES", "YES", ["n"], 0),
                      pred("gate_only", "p3", "YES", "YES", ["o3"], 0)],
    },
    1: {
        "vigil_full": [pred("vigil_full", "p1", "NO", "YES", ["c"], 1),
                       pred("vigil_full", "p2", "YES", "NO", [], 1),
                       pred("vigil_full", "p3", "YES", "YES", ["o3"], 1)],
        "gate_only": [pred("gate_only", "p1", "NO", "NO", ["o"], 1),
                      pred("gate_only", "p2", "YES", "YES", ["n"], 1),
                      pred("gate_only", "p3", "YES", "YES", ["o3"], 1)],
    },
}


def write(tmp_path: Path) -> tuple[Path, Path]:
    data = tmp_path / "pairs.jsonl"
    data.write_text("".join(json.dumps(r) + "\n" for r in DATA))
    out = tmp_path / "preds"
    out.mkdir()
    for seed, systems in PREDS.items():
        for system, rows in systems.items():
            (out / f"preds_{system}_seed{seed}.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in rows))
    return data, out


def test_prf_and_stale_rates():
    closed = mss.closed_ids_by_pair(DATA)
    rows = mss.annotate(PREDS[0]["vigil_full"], closed)
    p, r, f1 = mss.prf(rows)
    assert (round(p, 3), round(r, 3), round(f1, 3)) == (0.5, 0.5, 0.5)
    cite, pair = mss.stale_rates(rows)
    assert round(cite, 3) == 0.5            # one of the two citations points at the closed doc
    assert round(pair, 3) == 0.333          # and it is on one of the three pairs


def test_mean_std_is_population_spread():
    m, sd = mss.mean_std([0.806, 0.784])
    assert round(m, 4) == 0.795
    assert round(sd, 4) == 0.011


def test_report_lists_each_seed_and_the_mean(tmp_path, capsys):
    data, preds = write(tmp_path)
    out = tmp_path / "metrics_multiseed.txt"
    sys.argv = ["multi_seed_summary.py", "--data", str(data), "--preds-dir", str(preds),
                "--seeds", "0,1", "--reference", "vigil_full", "--out", str(out)]
    mss.main()
    text = capsys.readouterr().out
    assert "2 seed(s) [0, 1]" in text
    assert "F1@0" in text and "F1@1" in text and "F1 mean" in text
    assert out.read_text().strip() == text.strip()
    # both systems reported with two F1 values each
    assert text.count("vigil_full") >= 2 and text.count("gate_only") >= 2


def test_reference_minus_system_is_signed_correctly(tmp_path, capsys):
    data, preds = write(tmp_path)
    sys.argv = ["multi_seed_summary.py", "--data", str(data), "--preds-dir", str(preds),
                "--seeds", "0,1", "--reference", "vigil_full"]
    mss.main()
    text = capsys.readouterr().out
    line = next(l for l in text.splitlines() if "vigil_full minus gate_only" in l)
    # vigil_full scores 0.5 and gate only 1.0 on both seeds, so every per-seed
    # difference is -0.5 and the mean over seeds is -0.5 as well
    assert line.split()[-6:-4] == ["-0.500", "-0.500"]
    assert "mean -0.500" in line
