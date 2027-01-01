import csv
import json
import tempfile
import unittest
from pathlib import Path

from pqc_framework.analysis import analyze_run, bootstrap_interval, quantile
from pqc_framework.results import FIELDS


def make_run(directory, rows, repetitions=30, status="completed"):
    metadata = {
        "schema_version": 1,
        "run_id": "test-run",
        "status": status,
        "config": {
            "repetitions": repetitions,
            "algorithms": [{"name": "test", "operations": ["keygen", "encaps"]}],
        },
    }
    (directory / "metadata.json").write_text(json.dumps(metadata))
    with (directory / "observations.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def row(iteration, duration, status="ok", operation="keygen", run_id="test-run"):
    return {
        "run_id": run_id, "algorithm": "test", "operation": operation,
        "iteration": iteration, "duration_ns": duration, "status": status,
    }


class AnalysisTests(unittest.TestCase):
    def test_quantiles_and_constant_bootstrap(self):
        self.assertEqual(quantile([4, 1, 3, 2], 0.25), 1.75)
        self.assertEqual(quantile([4, 1, 3, 2], 0.75), 3.25)
        self.assertEqual(bootstrap_interval([5] * 30, 100, 0), [5, 5])
        with self.assertRaises(ValueError):
            quantile([], 0.5)

    def test_summary_and_seed_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            make_run(directory, [row(i, i) for i in range(1, 31)])
            first = analyze_run(directory, 100, 42)
            second = analyze_run(directory, 100, 42)
            self.assertEqual(first, second)
            groups = {group["operation"]: group for group in first["groups"]}
            group = groups["keygen"]
            self.assertEqual(group["median_ns"], 15.5)
            self.assertEqual(group["q1_ns"], 8.25)
            self.assertEqual(group["q3_ns"], 22.75)
            self.assertEqual(group["iqr_ns"], 14.5)
            self.assertIsNotNone(group["median_ci_95_ns"])
            self.assertEqual(groups["encaps"]["missing"], 30)
            self.assertIsNone(groups["encaps"]["median_ns"])

    def test_failed_missing_and_small_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            make_run(directory, [row(1, 10), row(2, "", "error")], 4, "failed")
            summary = analyze_run(directory, 100)
            group = next(g for g in summary["groups"] if g["operation"] == "keygen")
            self.assertEqual((group["successful"], group["failed"], group["missing"]), (1, 1, 2))
            self.assertIsNone(group["median_ci_95_ns"])
            self.assertEqual(summary["run_status"], "failed")

    def test_invalid_rows_are_rejected(self):
        invalid_rows = [
            [row(1, 1), row(1, 2)],
            [row(31, 1)],
            [row(1, -1)],
            [row(1, "", "ok")],
            [row(1, 1, "error")],
            [row(1, 1, run_id="other")],
            [row(1, 1, operation="unknown")],
        ]
        for rows in invalid_rows:
            with self.subTest(rows=rows), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp)
                make_run(directory, rows)
                with self.assertRaises(ValueError):
                    analyze_run(directory, 100)

    def test_bad_header_and_bootstrap_count_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            make_run(directory, [])
            with self.assertRaises(ValueError):
                analyze_run(directory, 0)
            (directory / "observations.csv").write_text("bad,header\n")
            with self.assertRaises(ValueError):
                analyze_run(directory)

    def test_legacy_family_inference_and_ambiguous_keygen(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            make_run(directory, [row(1, 10)], repetitions=1)
            metadata = json.loads((directory / "metadata.json").read_text())
            metadata["config"]["algorithms"] = [
                {"name": "test", "operations": ["keygen"]},
            ]
            (directory / "metadata.json").write_text(json.dumps(metadata))
            group = analyze_run(directory, 10)["groups"][0]
            self.assertEqual(group["family"], "unknown")
            metadata["config"]["algorithms"][0]["family"] = "signature"
            (directory / "metadata.json").write_text(json.dumps(metadata))
            self.assertEqual(analyze_run(directory, 10)["groups"][0]["family"], "signature")

    def test_rejects_operations_in_wrong_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            make_run(directory, [row(1, 10)], repetitions=1)
            metadata = json.loads((directory / "metadata.json").read_text())
            metadata["config"]["algorithms"][0]["family"] = "signature"
            (directory / "metadata.json").write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError, "operation does not match"):
                analyze_run(directory, 10)


if __name__ == "__main__":
    unittest.main()
