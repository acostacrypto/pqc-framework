"""Smoke-test the installed binding against the image's native library."""

import os

import oqs


def main():
    expected_library = "/opt/ossl/lib/liboqs.so"
    if oqs.native()._name != expected_library:
        raise SystemExit(f"Expected {expected_library}, loaded {oqs.native()._name}")

    versions = (oqs.oqs_python_version(), oqs.oqs_version())
    expected_versions = (
        os.environ["PQC_EXPECTED_LIBOQS_PYTHON_VERSION"],
        os.environ["PQC_EXPECTED_LIBOQS_VERSION"],
    )
    if versions != expected_versions:
        raise SystemExit(f"Unexpected versions (liboqs-python, liboqs): {versions}")

    with oqs.KeyEncapsulation("ML-KEM-768") as receiver:
        public_key = receiver.generate_keypair()
        with oqs.KeyEncapsulation("ML-KEM-768") as sender:
            ciphertext, expected_secret = sender.encap_secret(public_key)
        if receiver.decap_secret(ciphertext) != expected_secret:
            raise SystemExit("ML-KEM-768 smoke test: shared secrets differ")

    print(f"liboqs-python {versions[0]} / liboqs {versions[1]} ({expected_library})")
    print("ML-KEM-768 smoke test: OK")


if __name__ == "__main__":
    main()
