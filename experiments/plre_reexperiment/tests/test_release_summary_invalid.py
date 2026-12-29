"""Synthetic input safety checks, without accessing any research data."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_release_package.py"


class ReleaseSummaryInputTest(unittest.TestCase):
    def test_invalid_input_preserves_existing_output(self):
        span_rows = (
            "source,relation,f1,recall\n"
            "gold_600_spans,Negative treatment (micro),0.1,0.2\n"
            "gold_600_spans,Keyword heuristic baseline (negative treatment micro),0.1,0.2\n"
        )
        valid_p2 = (
            "metric,relation_or_item,numerator,denominator,value\n"
            "edge_precision,Negative treatment (micro),1,2,\n"
            "edge_recall,Negative treatment (micro),1,2,\n"
            "missed_action_rate,Negative treatment actions,1,2,\n"
            "false_action_rate,Action-changing false actions,1,2,\n"
            "point_in_time_validity_accuracy,Validity status,,,0.1\n"
            "action_date_error_median_days,Action dates,,,1\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            data.mkdir()
            (data / "extractor_span_summary_stats.csv").write_text(span_rows)
            (data / "p2_citator_summary_stats.csv").write_text(valid_p2)
            outputs = [root / name for name in ("out.md", "out.csv", "out.json")]
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--exp-dir", str(root),
                 "--out", str(outputs[0]), "--csv", str(outputs[1]),
                 "--json", str(outputs[2])],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(all(p.exists() for p in outputs))
        for span, p2 in (
            (span_rows, valid_p2.replace("1,2,", "1,0,", 1)),
            (span_rows, valid_p2.replace("1,2,", "1,NaN,", 1)),
            (span_rows, valid_p2.replace("1,2,", "bad,2,", 1)),
            (span_rows + span_rows.splitlines()[1] + "\n", valid_p2),
            (span_rows + "too,short\n", valid_p2),
            (span_rows, "metric,metric\n"),
            ("source,relation,f1,recall\n", valid_p2),
        ):
            with self.subTest(span=span, p2=p2), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                data = root / "data"
                data.mkdir()
                (data / "extractor_span_summary_stats.csv").write_text(span)
                (data / "p2_citator_summary_stats.csv").write_text(p2)
                outputs = [root / name for name in ("out.md", "out.csv", "out.json")]
                for output in outputs:
                    output.write_text("preserved")
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--exp-dir", str(root),
                     "--out", str(outputs[0]), "--csv", str(outputs[1]),
                     "--json", str(outputs[2])],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("Cannot read release summary", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertTrue(all(p.read_text() == "preserved" for p in outputs))


if __name__ == "__main__":
    unittest.main()
