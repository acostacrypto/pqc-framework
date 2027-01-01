"""Offline CLI integration tests, enabled explicitly in the liboqs container."""

import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(os.environ.get("PQC_INTEGRATION") == "1", "requires liboqs container")
class OfflineCLITests(unittest.TestCase):
    def cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-m", "pqc_framework", *map(str, arguments)],
            capture_output=True, text=True, check=False,
        )

    def test_run_analyze_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs"
            run = self.cli(
                "run", "--algorithm", "ML-KEM-768", "--algorithm", "ML-DSA-65",
                "--repetitions", "2", "--warmup", "1", "--output", output,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            directory = Path(result["directory"])
            metadata = json.loads((directory / "metadata.json").read_text())
            with (directory / "observations.csv").open(newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(metadata["status"], "completed")
            env = metadata["environment"]
            native = Path(env["liboqs_loaded_path"])
            self.assertEqual(env["liboqs_loaded_sha256"], hashlib.sha256(native.read_bytes()).hexdigest())
            self.assertTrue(env["liboqs_python_binding_sha256"])
            self.assertTrue(env["python_executable_sha256"])
            self.assertTrue(env["openssl_cli_version"])
            self.assertTrue(env["project_source_sha256"]["results.py"])
            self.assertEqual(len(rows), 12)
            self.assertEqual({row["run_id"] for row in rows}, {result["run_id"]})
            self.assertTrue(all(row["status"] == "ok" and int(row["duration_ns"]) >= 0 for row in rows))

            analysis = self.cli("analyze", directory, "--bootstrap-samples", "100")
            self.assertEqual(analysis.returncode, 0, analysis.stderr)
            summary = json.loads(analysis.stdout)
            self.assertEqual(len(summary["groups"]), 6)
            self.assertTrue(all(group["successful"] == 2 for group in summary["groups"]))
            self.assertTrue(all(group["median_ci_95_ns"] is None for group in summary["groups"]))

            report_path = Path(tmp) / "report"
            report = self.cli("report", directory, "--output", report_path)
            self.assertEqual(report.returncode, 0, report.stderr)
            self.assertEqual(json.loads(report.stdout)["run_id"], result["run_id"])
            original = (report_path / "index.html").read_bytes()
            self.assertIn(b"<svg", original)
            duplicate = self.cli("report", directory, "--output", report_path)
            self.assertNotEqual(duplicate.returncode, 0)
            self.assertEqual((report_path / "index.html").read_bytes(), original)

            dashboard_path = Path(tmp) / "dashboard.html"
            dashboard = self.cli("dashboard", directory, "--output", dashboard_path)
            self.assertEqual(dashboard.returncode, 0, dashboard.stderr)
            self.assertEqual(json.loads(dashboard.stdout)["run_id"], result["run_id"])
            self.assertIn('id="algorithm"', dashboard_path.read_text())
            self.assertNotEqual(self.cli("dashboard", directory, "--output", dashboard_path).returncode, 0)

            second = self.cli(
                "run", "--algorithm", "ML-KEM-768", "--algorithm", "ML-DSA-65",
                "--repetitions", "2", "--warmup", "1", "--output", output,
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            second_dir = json.loads(second.stdout)["directory"]
            comparison = self.cli("compare", directory, second_dir)
            self.assertEqual(comparison.returncode, 0, comparison.stderr)
            changes = json.loads(comparison.stdout)["comparisons"][0]["groups"]
            self.assertEqual(len(changes), 6)
            self.assertTrue(all(change["difference_ns"] is not None for change in changes))

    def test_invalid_algorithm_fails_without_creating_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs"
            result = self.cli("run", "--algorithm", "not-an-algorithm", "--output", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("algorithm not enabled", result.stderr)
            self.assertFalse(output.exists())

    def test_invalid_input_analysis_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.cli("analyze", Path(tmp) / "missing")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unable to analyze run", result.stderr)

    def test_runtime_does_not_include_pip_distribution(self):
        import importlib.metadata

        names = {dist.metadata["Name"].lower() for dist in importlib.metadata.distributions()}
        self.assertNotIn("pip", names)
        self.assertIn("liboqs-python", names)


if __name__ == "__main__":
    unittest.main()
