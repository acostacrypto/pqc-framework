import csv
import json
import tempfile
import unittest
from pathlib import Path

from pqc_framework.compare import compare_runs
from pqc_framework.results import FIELDS


def make_run(root, run_id, values, status="completed", operation="keygen", repetitions=None):
    directory = root / run_id
    directory.mkdir()
    metadata = {
        "schema_version": 1,
        "run_id": run_id,
        "status": status,
        "config": {
            "repetitions": repetitions if repetitions is not None else len(values),
            "algorithms": [{"name": "example", "operations": [operation]}],
        },
        "environment": {"liboqs": run_id},
    }
    (directory / "metadata.json").write_text(json.dumps(metadata))
    with (directory / "observations.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for i, value in enumerate(values, 1):
            writer.writerow({
                "run_id": run_id, "algorithm": "example", "operation": operation,
                "iteration": i, "duration_ns": value, "status": "ok",
            })
    return directory


class ComparisonTests(unittest.TestCase):
    def test_multiple_candidates_and_median_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = make_run(root, "base", [10, 20, 30])
            candidate = make_run(root, "candidate", [20, 30, 40])
            candidate2 = make_run(root, "candidate2", [5, 10, 15])
            result = compare_runs([base, candidate, candidate2])
            self.assertEqual(result["baseline_run_id"], "base")
            self.assertEqual(len(result["runs"]), 3)
            first = result["comparisons"][0]["groups"][0]
            self.assertEqual(first["difference_ns"], 10)
            self.assertEqual(first["difference_percent"], 50)
            self.assertEqual(result["runs"][1]["environment"]["liboqs"], "candidate")

    def test_incomplete_missing_and_zero_baselines_do_not_produce_misleading_deltas(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            zero = make_run(root, "zero", [0, 0])
            complete = make_run(root, "complete", [10, 10])
            incomplete = make_run(root, "incomplete", [20], status="failed", repetitions=2)
            other = make_run(root, "other", [20], operation="encaps")
            result = compare_runs([zero, complete, incomplete, other])
            group = result["comparisons"][0]["groups"][0]
            self.assertEqual(group["difference_ns"], 10)
            self.assertIsNone(group["difference_percent"])
            self.assertIsNone(result["comparisons"][1]["groups"][0]["difference_ns"])
            self.assertTrue(all(g["difference_ns"] is None for g in result["comparisons"][2]["groups"]))

    def test_rejects_fewer_than_two_or_duplicate_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = make_run(Path(tmp), "run", [1])
            for directories in ([run], [run, run]):
                with self.subTest(directories=directories), self.assertRaises(ValueError):
                    compare_runs(directories)


if __name__ == "__main__":
    unittest.main()
