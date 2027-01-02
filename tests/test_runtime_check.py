import contextlib
import importlib.util
import io
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


class FakeKEM:
    def __init__(self, _name):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def generate_keypair(self):
        return b"public"

    def encap_secret(self, _public):
        return b"ciphertext", b"secret"

    def decap_secret(self, _ciphertext):
        return b"secret"


class RuntimeCheckTests(unittest.TestCase):
    def load_check(self, binding, native, path="/opt/ossl/lib/liboqs.so"):
        fake = types.SimpleNamespace(
            native=lambda: types.SimpleNamespace(_name=path),
            oqs_python_version=lambda: binding,
            oqs_version=lambda: native,
            KeyEncapsulation=FakeKEM,
        )
        file = Path(__file__).resolve().parents[1] / "docker" / "check-runtime-python.py"
        spec = importlib.util.spec_from_file_location("runtime_check", file)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"oqs": fake}):
            spec.loader.exec_module(module)
        return module

    def test_each_pinned_profile_passes(self):
        for binding, native in (("0.16.0.2", "0.16.0"), ("0.17.0", "0.17.0")):
            with self.subTest(binding=binding), patch.dict(os.environ, {
                "PQC_EXPECTED_LIBOQS_PYTHON_VERSION": binding,
                "PQC_EXPECTED_LIBOQS_VERSION": native,
            }), contextlib.redirect_stdout(io.StringIO()):
                self.load_check(binding, native).main()

    def test_mismatched_library_version_or_path_fails(self):
        with patch.dict(os.environ, {
            "PQC_EXPECTED_LIBOQS_PYTHON_VERSION": "0.17.0",
            "PQC_EXPECTED_LIBOQS_VERSION": "0.17.0",
        }):
            with self.assertRaisesRegex(SystemExit, "Unexpected versions"):
                self.load_check("0.17.0", "0.16.0").main()
            with self.assertRaisesRegex(SystemExit, "Expected /opt/ossl"):
                self.load_check("0.17.0", "0.17.0", "/tmp/liboqs.so").main()


if __name__ == "__main__":
    unittest.main()
