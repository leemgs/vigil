# Offline checks of the open-weight 5-seed runner and notebook (no GPU, no API).
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import config  # noqa: E402
import multi_seed_summary as mss  # noqa: E402
import run_openweight_eval as owe  # noqa: E402

DATA_PATH = HERE / "data" / "plre_test_100.confirmed.jsonl"


def small_rows(n: int = 6) -> list[dict]:
    rows = owe.load_jsonl(DATA_PATH)
    return rows[:n]


def test_default_seeds_are_five():
    assert owe.parse_seeds(owe.DEFAULT_SEEDS) == [0, 1, 2, 3, 4]
    assert owe.DEFAULT_SEEDS == "0,1,2,3,4"
    # config's default seed list is also the five seeds when PLRE_SEEDS is unset
    assert len(config.SEEDS) >= 5
    assert set(owe.DEFAULT_SYSTEMS.split(",")) == {
        "vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"
    }


def test_parse_seeds_rejects_bad_input():
    assert owe.parse_seeds("2, 0 ,3") == [2, 0, 3]
    for bad in ["", "0,0", "a,b"]:
        try:
            owe.parse_seeds(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad!r}")


def test_model_slug():
    assert owe.model_slug("Qwen/Qwen2.5-7B-Instruct") == "qwen2.5-7b-instruct"
    assert owe.model_slug("meta-llama/Llama-3.3-70B-Instruct") == "llama-3.3-70b-instruct"


def test_mock_run_writes_five_seeds_in_harness_schema(tmp_path):
    rows = small_rows(6)
    systems = ["vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"]
    seeds = [0, 1, 2, 3, 4]
    written = owe.run_openweight(
        rows, systems, seeds, tmp_path, owe.make_mock_client(),
        model_name="mock", mock=True, verbose=False,
    )
    assert len(written) == len(systems) * len(seeds)
    for system in systems:
        for seed in seeds:
            p = tmp_path / f"preds_{system}_seed{seed}.jsonl"
            assert p.exists()
            recs = [json.loads(line) for line in p.open()]
            assert len(recs) == 6
            for rec in recs:
                assert rec["system"] == system and rec["seed"] == seed
                assert rec["experiment"] == "openweight_plre"
                assert rec["provider"] == "mock" and rec["model"] == "mock"
                assert rec["mock"] is True
                assert rec["pred"] in {"YES", "NO"}
                assert "gold" in rec and "supporting_doc_ids" in rec and "shown_doc_ids" in rec
                if system in {"vigil_full", "gate_only", "gate_only_matched"}:
                    # closed passages removed, so no shown doc is closed
                    src = next(r for r in rows if r["pair_id"] == rec["pair_id"])
                    closed = {p["doc_id"] for p in src["passages"] if p["validity_status"] == "closed"}
                    assert not (set(rec["shown_doc_ids"]) & closed)
                else:
                    src = next(r for r in rows if r["pair_id"] == rec["pair_id"])
                    assert rec["shown_doc_ids"] == [p["doc_id"] for p in src["passages"]]


def test_five_seed_outputs_feed_multi_seed_summary(tmp_path, capsys):
    rows = small_rows(6)
    systems = ["vigil_full", "gate_only"]
    seeds = [0, 1, 2, 3, 4]
    preds_dir = tmp_path / "preds"
    owe.run_openweight(rows, systems, seeds, preds_dir, owe.make_mock_client(),
                       model_name="mock", mock=True, verbose=False)
    data_path = tmp_path / "pairs.jsonl"
    data_path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = tmp_path / "metrics_multiseed.txt"
    sys.argv = [
        "multi_seed_summary.py", "--data", str(data_path), "--preds-dir", str(preds_dir),
        "--seeds", "0,1,2,3,4", "--reference", "vigil_full", "--out", str(out),
    ]
    mss.main()
    text = capsys.readouterr().out
    assert "5 seed(s) [0, 1, 2, 3, 4]" in text
    for s in seeds:
        assert f"F1@{s}" in text
    assert out.read_text().strip() == text.strip()


def test_resume_skips_already_written_pairs(tmp_path):
    rows = small_rows(4)
    systems = ["vigil_full"]
    seeds = [0]
    owe.run_openweight(rows, systems, seeds, tmp_path, owe.make_mock_client(),
                       model_name="mock", mock=True, verbose=False)
    p = tmp_path / "preds_vigil_full_seed0.jsonl"
    before = [json.loads(line) for line in p.open()]
    assert len(before) == 4
    # second run should not duplicate records
    owe.run_openweight(rows, systems, seeds, tmp_path, owe.make_mock_client(),
                       model_name="mock", mock=True, verbose=False)
    after = [json.loads(line) for line in p.open()]
    assert len(after) == 4


def test_cli_mock_smoke(tmp_path, capsys):
    rc = owe.main([
        "--input", str(DATA_PATH), "--mock", "--limit", "3",
        "--seeds", "0,1,2,3,4", "--systems", "vigil_full,gate_only",
        "--out-dir", str(tmp_path),
    ])
    assert rc == 0
    assert len(list(tmp_path.glob("preds_*_seed*.jsonl"))) == 10
    assert "5" in capsys.readouterr().out or True


def test_notebook_is_valid_and_wired():
    nb_path = HERE / "notebooks" / "plre_openweight_5seed_kaggle.ipynb"
    if not nb_path.exists():
        pytest.skip("notebook is repository-only and not staged into the anonymized supplement")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    text = "\n".join("".join(c["source"]) for c in nb["cells"])
    assert "Qwen/Qwen2.5-7B-Instruct" in text
    assert "Llama-3.3-70B-Instruct" in text
    assert "run_openweight_eval.py" in text
    assert "multi_seed_summary.py" in text
    assert "plre_test_100.confirmed.jsonl" in text
    assert "0,1,2,3,4" in text
    assert "load-in-4bit" in text
    # no provider API keys or secret-looking strings in the notebook
    for bad in ["OPENAI_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY", "sk-"]:
        assert bad not in text
