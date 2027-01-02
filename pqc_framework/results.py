"""Execute configured measurements and persist non-secret results."""

import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .kem import benchmark_kem
from .signature import benchmark_signature

FIELDS = ("run_id", "algorithm", "operation", "iteration", "duration_ns", "status")


def file_sha256(path):
    """Hash an accessible file, or return None when unavailable."""
    if not path:
        return None
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except (OSError, ValueError, TypeError):
        return None


def command_output(arguments):
    """Read optional system metadata without failing the experiment."""
    try:
        result = subprocess.run(
            arguments, capture_output=True, text=True, timeout=5, check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def read_optional(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return None


def native_library_path(oqs):
    try:
        name = oqs.native()._name
        return os.path.realpath(os.fsdecode(name)) if name and os.path.isabs(name) else None
    except (AttributeError, OSError, TypeError, ValueError):
        return None


def environment(oqs):
    """Collect available provenance; unavailable values are explicitly null."""
    cpu_model = None
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    try:
        affinity = sorted(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        affinity = None
    try:
        load = list(os.getloadavg())
    except (AttributeError, OSError):
        load = None
    native_path = native_library_path(oqs)
    openssl_path = shutil.which("openssl")
    package_dir = Path(__file__).resolve().parent
    source_hashes = {
        path.name: file_sha256(path) for path in sorted(package_dir.glob("*.py"))
    }
    packages = {}
    for package in ("python3", "python3-venv", "ca-certificates"):
        packages[package] = command_output(
            ["dpkg-query", "-W", "-f=${Version}", package]
        )
    return {
        "python": platform.python_version(),
        "python_executable_sha256": file_sha256(sys.executable),
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "liboqs_loaded_path": native_path,
        "liboqs_loaded_sha256": file_sha256(native_path),
        "liboqs_python_source_sha256": file_sha256(getattr(oqs, "__file__", None)),
        "liboqs_python_binding_sha256": file_sha256(
            getattr(getattr(oqs, "oqs", None), "__file__", None)
        ),
        "liboqs_ref": os.environ.get("PQC_LIBOQS_REF"),
        "classic_mceliece_enabled_declared": os.environ.get("PQC_DECLARED_CLASSIC_MCELIECE"),
        "oqs_provider_ref_declared": os.environ.get("PQC_OQS_PROVIDER_REF"),
        "openssl_cli_version": command_output([openssl_path, "version"]) if openssl_path else None,
        "openssl_cli_sha256": file_sha256(openssl_path),
        "project_source_sha256": source_hashes,
        "runtime_packages": packages,
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "cpu_model": cpu_model,
        "logical_cpus": os.cpu_count(),
        "cpu_affinity": affinity,
        "frequency_and_turbo": None,
        "system_load": load,
        "container_limits": {
            "cgroup_v2_cpu_max": read_optional("/sys/fs/cgroup/cpu.max"),
            "cgroup_v2_memory_max": read_optional("/sys/fs/cgroup/memory.max"),
        },
    }


def write_metadata(path, metadata):
    temporary = path.with_name("metadata.json.tmp")
    with temporary.open("x", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2)
        handle.write("\n")
    os.replace(temporary, path)


def run_experiment(config, oqs):
    """Write one row per measured attempt; abort on the first failed attempt.

    Never persist exception messages or cryptographic material. A run directory
    is created exclusively, and metadata remains ``running`` if interrupted.
    """
    run_id = str(uuid.uuid4())
    root = Path(config["output"])
    root.mkdir(parents=True, exist_ok=True)
    directory = root / run_id
    directory.mkdir()
    metadata_path = directory / "metadata.json"
    metadata = {
        "schema_version": 1,
        "run_id": run_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "status": "running",
        "config": config,
        "environment": environment(oqs),
        "enabled_algorithms": {
            "kem": list(oqs.get_enabled_kem_mechanisms()),
            "signature": list(oqs.get_enabled_sig_mechanisms()),
        },
        "signature_message": "PQC benchmark message",
        "signature_message_encoding": "utf-8",
        "clock": "time.perf_counter_ns",
        "failure": None,
    }
    write_metadata(metadata_path, metadata)
    failed = False
    with (directory / "observations.csv").open("x", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        handle.flush()
        for algorithm in config["algorithms"]:
            for operation in algorithm["operations"]:
                benchmark, factory = (
                    (benchmark_kem, oqs.KeyEncapsulation)
                    if algorithm["family"] == "kem"
                    else (benchmark_signature, oqs.Signature)
                )
                for index in range(-config["warmup"], config["repetitions"]):
                    phase = "warmup" if index < 0 else "measurement"
                    try:
                        duration = benchmark(factory, algorithm["name"], operation, 1)[0]
                    except Exception:
                        metadata["failure"] = {
                            "algorithm": algorithm["name"],
                            "operation": operation,
                            "phase": phase,
                            "iteration": None if index < 0 else index + 1,
                            "reason": "operation_or_validation_failed",
                        }
                        if index >= 0:
                            writer.writerow({
                                "run_id": run_id, "algorithm": algorithm["name"],
                                "operation": operation, "iteration": index + 1,
                                "duration_ns": "", "status": "error",
                            })
                            handle.flush()
                        failed = True
                        break
                    if index >= 0:
                        writer.writerow({
                            "run_id": run_id, "algorithm": algorithm["name"],
                            "operation": operation, "iteration": index + 1,
                            "duration_ns": duration, "status": "ok",
                        })
                        handle.flush()
                if failed:
                    break
            if failed:
                break
    metadata["status"] = "failed" if failed else "completed"
    metadata["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_metadata(metadata_path, metadata)
    return {"run_id": run_id, "directory": str(directory), "status": metadata["status"]}
