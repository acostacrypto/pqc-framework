import contextlib
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from pqc_framework.cli import build_parser, main, resolve_config

KEMS = ["ML-KEM-768", "HQC-3"]
SIGNATURES = ["ML-DSA-65", "SLH_DSA_PURE_SHA2_128F"]


class ConfigurationTests(unittest.TestCase):
    def parse(self, *args):
        return build_parser().parse_args(["validate-config", *args])

    def test_default_configuration(self):
        config = resolve_config(self.parse(), KEMS, SIGNATURES)
        self.assertEqual(config["repetitions"], 30)
        self.assertEqual(config["warmup"], 5)
        self.assertEqual(len(config["algorithms"]), 4)
        self.assertEqual(config["algorithms"][0]["operations"], ["keygen", "encaps", "decaps"])
        self.assertEqual(config["algorithms"][2]["operations"], ["keygen", "sign", "verify"])

    def test_selected_operations_apply_by_family(self):
        args = self.parse("--algorithm", "ML-KEM-768", "--algorithm", "ML-DSA-65",
                          "--operation", "encaps", "--operation", "verify")
        config = resolve_config(args, KEMS, SIGNATURES)
        self.assertEqual(config["algorithms"][0]["operations"], ["encaps"])
        self.assertEqual(config["algorithms"][1]["operations"], ["verify"])

    def test_unknown_algorithm_and_inapplicable_operation(self):
        for args in [
            ("--algorithm", "missing"),
            ("--algorithm", "ML-KEM-768", "--operation", "sign"),
            ("--algorithm", "ML-KEM-768", "--operation", "keygen", "--operation", "verify"),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                resolve_config(self.parse(*args), KEMS, SIGNATURES)

    def test_duplicates_are_rejected(self):
        for args in [
            ("--algorithm", "ML-KEM-768", "--algorithm", "ML-KEM-768"),
            ("--operation", "keygen", "--operation", "keygen"),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                resolve_config(self.parse(*args), KEMS, SIGNATURES)

    def test_invalid_counts(self):
        for option, value in [("--repetitions", "0"), ("--repetitions", "-1"),
                              ("--warmup", "-1"), ("--warmup", "abc")]:
            with self.subTest(option=option, value=value), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    self.parse(option, value)

    def test_output_file_or_file_parent_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "file"
            file.touch()
            for path in [file, file / "nested"]:
                with self.subTest(path=path), self.assertRaises(ValueError):
                    resolve_config(self.parse("--output", str(path)), KEMS, SIGNATURES)

    def test_nested_output_is_not_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "new" / "results"
            config = resolve_config(self.parse("--output", str(output)), KEMS, SIGNATURES)
            self.assertEqual(config["output"], str(output))
            self.assertFalse(output.exists())

    def test_main_keeps_library_diagnostics_out_of_json(self):
        def noisy_kems():
            print("library diagnostic")
            return KEMS

        fake_oqs = types.SimpleNamespace(
            get_enabled_kem_mechanisms=noisy_kems,
            get_enabled_sig_mechanisms=lambda: SIGNATURES,
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(sys.modules, {"oqs": fake_oqs}), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            self.assertEqual(main(["validate-config"]), 0)
        self.assertEqual(len(json.loads(stdout.getvalue())["algorithms"]), 4)
        self.assertIn("library diagnostic", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
