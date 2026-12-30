import csv
import json
import tempfile
import unittest
from pathlib import Path

from pqc_framework.report import generate_report
from pqc_framework.results import FIELDS


def make_run(directory, name="test", status="completed"):
    metadata = {
        "schema_version": 1,
        "run_id": "run",
        "status": status,
        "config": {
            "repetitions": 2,
            "algorithms": [{"name": name, "operations": ["sign", "verify"]}],
        },
        "environment": {"cpu_model": "<script>alert(1)</script>"},
        "failure": None,
    }
    (directory / "metadata.json").write_text(json.dumps(metadata))
    with (directory / "observations.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow({
            "run_id": "run", "algorithm": name, "operation": "sign",
            "iteration": 1, "duration_ns": 42, "status": "ok",
        })
        writer.writerow({
            "run_id": "run", "algorithm": name, "operation": "sign",
            "iteration": 2, "duration_ns": "", "status": "error",
        })


class ReportTests(unittest.TestCase):
    def test_report_shows_results_warnings_and_escapes_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            run.mkdir()
            make_run(run, name="<script>bad</script>", status="failed")
            output = Path(tmp) / "report"
            result = generate_report(run, output, bootstrap_samples=100)
            document = (output / "index.html").read_text()
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(result["run_id"], "run")
            self.assertIn("failed", document)
            self.assertIn("&lt;script&gt;bad&lt;/script&gt;", document)
            self.assertNotIn("<script>", document)
            self.assertIn("<svg", document)
            self.assertIn("No successful observations", document)
            self.assertIn("not on a common scale", document)
            self.assertEqual(summary["run_status"], "failed")
            sign = next(group for group in summary["groups"] if group["operation"] == "sign")
            self.assertEqual((sign["successful"], sign["failed"], sign["missing"]), (1, 1, 0))
            self.assertIsNone(sign["median_ci_95_ns"])

    def test_existing_output_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            run.mkdir()
            make_run(run)
            output = Path(tmp) / "report"
            output.mkdir()
            marker = output / "index.html"
            marker.write_text("existing")
            with self.assertRaises(FileExistsError):
                generate_report(run, output)
            self.assertEqual(marker.read_text(), "existing")

    def test_invalid_input_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "report"
            with self.assertRaises(OSError):
                generate_report(Path(tmp) / "missing", output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
