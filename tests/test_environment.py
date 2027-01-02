import hashlib
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from pqc_framework.results import command_output, environment, file_sha256, native_library_path


class EnvironmentTests(unittest.TestCase):
    def test_hash_available_and_unavailable_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "file"
            file.write_bytes(b"test")
            self.assertEqual(file_sha256(file), hashlib.sha256(b"test").hexdigest())
            self.assertIsNone(file_sha256(Path(tmp) / "missing"))
            self.assertIsNone(file_sha256(None))

    def test_optional_command_failure_is_not_fatal(self):
        self.assertIsNone(command_output(["/nonexistent/pqc-test-command"]))

    def test_native_path_requires_an_absolute_path(self):
        oqs = types.SimpleNamespace(native=lambda: types.SimpleNamespace(_name="/tmp/liboqs.so"))
        self.assertEqual(native_library_path(oqs), os.path.realpath("/tmp/liboqs.so"))
        oqs.native = lambda: types.SimpleNamespace(_name="liboqs.so")
        self.assertIsNone(native_library_path(oqs))
        self.assertIsNone(native_library_path(object()))

    def test_optional_metadata_and_declared_refs(self):
        oqs = types.SimpleNamespace(oqs_python_version=lambda: "binding", oqs_version=lambda: "native")
        with patch("pqc_framework.results.command_output", return_value=None), \
                patch("pqc_framework.results.read_optional", return_value=None), \
                patch("pqc_framework.results.os.sched_getaffinity", side_effect=OSError), \
                patch.dict(os.environ, {
                    "PQC_LIBOQS_REF": "declared", "PQC_OQS_PROVIDER_REF": "provider",
                    "PQC_DECLARED_CLASSIC_MCELIECE": "ON",
                }):
            info = environment(oqs)
        self.assertEqual(info["liboqs"], "native")
        self.assertEqual(info["liboqs_ref"], "declared")
        self.assertEqual(info["oqs_provider_ref_declared"], "provider")
        self.assertEqual(info["classic_mceliece_enabled_declared"], "ON")
        self.assertIsNone(info["liboqs_loaded_sha256"])
        self.assertIsNone(info["cpu_affinity"])
        self.assertIsNone(info["runtime_packages"]["python3"])
        self.assertIsNone(info["container_limits"]["cgroup_v2_cpu_max"])
        self.assertIn("results.py", info["project_source_sha256"])


if __name__ == "__main__":
    unittest.main()
