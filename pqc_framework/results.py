"""Execute configured measurements and persist non-secret results."""

import csv
import json
import os
import platform
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .kem import benchmark_kem
from .signature import benchmark_signature

FIELDS = ("run_id", "algorithm", "operation", "iteration", "duration_ns", "status")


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
    return {
        "python": platform.python_version(),
        "liboqs_python": oqs.oqs_python_version(),
        "liboqs": oqs.oqs_version(),
        "liboqs_ref": os.environ.get("PQC_LIBOQS_REF"),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "cpu_model": cpu_model,
        "logical_cpus": os.cpu_count(),
        "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "frequency_and_turbo": None,
        "system_load": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
        "container_limits": None,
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
