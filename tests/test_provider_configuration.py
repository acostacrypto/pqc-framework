import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "docker" / "ensure-x25519-bikel1.sh"
DISABLED = "{65042, 128, -1, 0, -1, 0, 1},"
ENABLED = "{65042, 128, TLS1_3_VERSION, 0, DTLS1_3_VERSION, 0, 1},"


class ProviderConfigurationTests(unittest.TestCase):
    def run_script(self, content):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "capabilities.c"
            file.write_text(content)
            result = subprocess.run(
                ["sh", str(SCRIPT), str(file)], capture_output=True, text=True, check=False
            )
            return result, file.read_text()

    def test_enables_known_disabled_entry(self):
        result, text = self.run_script(DISABLED + "\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(text, ENABLED + "\n")

    def test_accepts_exact_existing_enabled_entry(self):
        result, text = self.run_script(ENABLED + "\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(text, ENABLED + "\n")

    def test_rejects_missing_duplicate_or_mixed_entries(self):
        for content in ("unknown\n", ENABLED + "\n" + ENABLED, ENABLED + "\n" + DISABLED):
            with self.subTest(content=content):
                result, text = self.run_script(content)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(text, content)


if __name__ == "__main__":
    unittest.main()
