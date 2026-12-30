import csv
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from pqc_framework.results import run_experiment


def config(output, warmup=1, repetitions=2):
    return {
        "algorithms": [
            {"name": "kem", "family": "kem", "operations": ["keygen"]},
            {"name": "sig", "family": "signature", "operations": ["sign"]},
        ],
        "warmup": warmup,
        "repetitions": repetitions,
        "output": str(output),
    }


FAKE_OQS = types.SimpleNamespace(
    KeyEncapsulation=object,
    Signature=object,
    oqs_python_version=lambda: "binding",
    oqs_version=lambda: "native",
    get_enabled_kem_mechanisms=lambda: ["kem"],
    get_enabled_sig_mechanisms=lambda: ["sig"],
)


class ResultsTests(unittest.TestCase):
    def test_success_creates_unique_runs_with_individual_observations(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch("pqc_framework.results.benchmark_kem", return_value=[42]), \
                patch("pqc_framework.results.benchmark_signature", return_value=[24]):
            first = run_experiment(config(tmp), FAKE_OQS)
            second = run_experiment(config(tmp), FAKE_OQS)
            self.assertNotEqual(first["run_id"], second["run_id"])
            directory = Path(first["directory"])
            metadata = json.loads((directory / "metadata.json").read_text())
            with (directory / "observations.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(metadata["status"], "completed")
            self.assertEqual(metadata["environment"]["liboqs"], "native")
            self.assertEqual(len(rows), 4)
            self.assertEqual([row["iteration"] for row in rows], ["1", "2", "1", "2"])
            self.assertEqual([row["duration_ns"] for row in rows], ["42", "42", "24", "24"])
            self.assertTrue(all(row["status"] == "ok" for row in rows))

    def test_failed_measurement_is_recorded_without_exception_text(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "pqc_framework.results.benchmark_kem",
            side_effect=[[12], RuntimeError("sensitive message")],
        ):
            result = run_experiment(config(tmp, warmup=0), FAKE_OQS)
            directory = Path(result["directory"])
            metadata_text = (directory / "metadata.json").read_text()
            metadata = json.loads(metadata_text)
            with (directory / "observations.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(result["status"], "failed")
            self.assertEqual(metadata["failure"]["iteration"], 2)
            self.assertEqual([row["status"] for row in rows], ["ok", "error"])
            self.assertEqual(rows[1]["duration_ns"], "")
            self.assertNotIn("sensitive message", metadata_text)

    def test_failed_warmup_is_recorded_in_metadata_only(self):
        with tempfile.TemporaryDirectory() as tmp, patch(
            "pqc_framework.results.benchmark_kem", side_effect=RuntimeError("secret")
        ):
            result = run_experiment(config(tmp), FAKE_OQS)
            directory = Path(result["directory"])
            metadata = json.loads((directory / "metadata.json").read_text())
            with (directory / "observations.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(metadata["failure"]["phase"], "warmup")
            self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
