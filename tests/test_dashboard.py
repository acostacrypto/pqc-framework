import csv
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from pqc_framework.dashboard import generate_dashboard
from pqc_framework.results import FIELDS


def make_run(directory, algorithm="test"):
    metadata = {
        "schema_version": 1,
        "run_id": "run",
        "status": "completed",
        "config": {
            "repetitions": 2,
            "algorithms": [
                {"name": algorithm, "family": "signature", "operations": ["keygen", "sign"]},
                {"name": "kem-example", "family": "kem", "operations": ["keygen"]},
            ],
        },
    }
    (directory / "metadata.json").write_text(json.dumps(metadata))
    with (directory / "observations.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for operation in ("keygen", "sign"):
            for iteration in (1, 2):
                writer.writerow({
                    "run_id": "run", "algorithm": algorithm, "operation": operation,
                    "iteration": iteration, "duration_ns": 10 * iteration, "status": "ok",
                })
        for iteration in (1, 2):
            writer.writerow({
                "run_id": "run", "algorithm": "kem-example", "operation": "keygen",
                "iteration": iteration, "duration_ns": 10 * iteration, "status": "ok",
            })


class DashboardTests(unittest.TestCase):
    def test_escapes_embedded_data_and_prevents_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "run"
            run.mkdir()
            make_run(run, "</script><script>alert(1)</script>")
            output = root / "dashboard.html"
            result = generate_dashboard(run, output, 100)
            content = output.read_text()
            self.assertEqual(result["run_id"], "run")
            self.assertNotIn("</script><script>alert(1)</script>", content)
            payload = re.search(r'<script type="application/json" id="data">(.*?)</script>', content).group(1)
            self.assertIn("</script><script>alert(1)</script>",
                          [group["algorithm"] for group in json.loads(payload)["groups"]])
            with self.assertRaises(FileExistsError):
                generate_dashboard(run, output, 100)
            self.assertEqual(output.read_text(), content)

    def test_invalid_run_does_not_create_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "dashboard.html"
            with self.assertRaises(OSError):
                generate_dashboard(Path(tmp) / "missing", output)
            self.assertFalse(output.exists())

    @unittest.skipUnless(shutil.which("node"), "Node.js is required to exercise dashboard JavaScript")
    def test_filters_render_using_javascript(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "run"
            run.mkdir()
            make_run(run)
            output = root / "dashboard.html"
            generate_dashboard(run, output, 100)
            content = output.read_text()
            payload = re.search(r'<script type="application/json" id="data">(.*?)</script>', content).group(1)
            script = re.search(r"<script>\n(.*?)</script>", content, re.S).group(1)
            harness = """
class Element {
  constructor() { this.children = []; this.style = {}; this.events = {}; this.value = ""; this.textContent = ""; this.dataset = {}; }
  appendChild(child) { this.children.push(child); }
  replaceChildren() { this.children = []; }
  setAttribute() {}
  addEventListener(name, fn) { this.events[name] = fn; }
}
const elements = {};
for (const id of ["data", "category", "category-description", "language", "algorithm", "operation", "rows", "run", "method", "warnings", "count", "empty", "algorithm-count", "operation-count"]) elements[id] = new Element();
elements.language.value = "en";
elements.data.textContent = PAYLOAD;
const translatedTitle = new Element();
translatedTitle.dataset.i18n = "title";
const document = {documentElement: {}, querySelectorAll: () => [translatedTitle], getElementById: id => elements[id], createElement: () => new Element()};
""" .replace("PAYLOAD", json.dumps(payload))
            assertions = """
if (elements.category.value !== "kem" || elements.rows.children.length !== 1) throw Error("KEM view");
if (elements.rows.children[0].children[0].textContent !== "kem-example") throw Error("mixed categories");
elements.category.value = "signature";
elements.category.events.change();
if (elements.rows.children.length !== 2) throw Error("signature view");
elements.operation.value = "sign";
elements.operation.events.change();
if (elements.rows.children.length !== 1) throw Error("operation filter");
if (elements.rows.children[0].children[1].textContent !== "Sign (sign)") throw Error("wrong operation");
elements.language.value = "es";
elements.language.events.change();
if (document.documentElement.lang !== "es" || elements.category.value !== "signature") throw Error("language/category");
if (!translatedTitle.textContent.startsWith("Una mirada")) throw Error("static translation");
if (elements.rows.children[0].children[1].textContent !== "Firma (sign)") throw Error("translation/filter");
elements.algorithm.value = "absent";
elements.algorithm.events.change();
if (elements.rows.children.length !== 0) throw Error("algorithm filter");
console.log("Dashboard filters OK");
"""
            result = subprocess.run(
                ["node", "-"], input=harness + script + assertions,
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Dashboard filters OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
