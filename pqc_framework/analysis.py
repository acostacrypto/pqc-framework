"""Descriptive statistics for a single persisted benchmark run."""

import csv
import json
import math
import random
import statistics
from pathlib import Path

from .results import FIELDS


def quantile(values, probability):
    """Linearly interpolated empirical quantile, using positions (n - 1) * p."""
    if not values or not 0 <= probability <= 1:
        raise ValueError("quantile requires observations and a probability in [0, 1]")
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def bootstrap_interval(values, samples, seed):
    """Percentile bootstrap interval for the median, conditional on iid samples."""
    rng = random.Random(seed)
    n = len(values)
    medians = [
        statistics.median(rng.choices(values, k=n))
        for _ in range(samples)
    ]
    return [quantile(medians, 0.025), quantile(medians, 0.975)]


def analyze_run(directory, bootstrap_samples=2000, seed=0):
    """Analyze successful rows and explicitly describe incomplete measurements."""
    if bootstrap_samples < 1:
        raise ValueError("bootstrap samples must be positive")
    directory = Path(directory)
    with (directory / "metadata.json").open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    if metadata.get("schema_version") != 1:
        raise ValueError("unsupported metadata schema")
    try:
        run_id = metadata["run_id"]
        config = metadata["config"]
        repetitions = config["repetitions"]
        if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
            raise ValueError("invalid repetition count")
        groups = {}
        for algorithm in config["algorithms"]:
            family = algorithm.get("family")
            if family is None:
                operations = set(algorithm["operations"])
                if operations & {"encaps", "decaps"} and not operations & {"sign", "verify"}:
                    family = "kem"
                elif operations & {"sign", "verify"} and not operations & {"encaps", "decaps"}:
                    family = "signature"
                else:
                    family = "unknown"
            if family not in ("kem", "signature", "unknown"):
                raise ValueError("invalid configured algorithm family")
            operations = set(algorithm["operations"])
            if ((family == "kem" and operations & {"sign", "verify"})
                    or (family == "signature" and operations & {"encaps", "decaps"})):
                raise ValueError("operation does not match configured algorithm family")
            for operation in algorithm["operations"]:
                key = (algorithm["name"], operation)
                if key in groups:
                    raise ValueError("duplicate configured algorithm/operation")
                groups[key] = {"values": [], "failed": 0, "iterations": set(), "family": family}
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid metadata configuration") from exc
    if not groups:
        raise ValueError("no configured operations")

    with (directory / "observations.csv").open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("invalid observations CSV header")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("invalid observation row")
            key = (row["algorithm"], row["operation"])
            if row["run_id"] != run_id or key not in groups:
                raise ValueError("observation does not match metadata")
            try:
                iteration = int(row["iteration"])
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid observation iteration") from exc
            group = groups[key]
            if not 1 <= iteration <= repetitions or iteration in group["iterations"]:
                raise ValueError("duplicate or out-of-range observation iteration")
            group["iterations"].add(iteration)
            if row["status"] == "ok":
                try:
                    duration = int(row["duration_ns"])
                except (TypeError, ValueError) as exc:
                    raise ValueError("invalid successful duration") from exc
                if duration < 0:
                    raise ValueError("negative duration")
                group["values"].append(duration)
            elif row["status"] == "error" and row["duration_ns"] == "":
                group["failed"] += 1
            else:
                raise ValueError("invalid observation status or duration")

    summaries = []
    for (algorithm, operation), group in sorted(groups.items()):
        values = group["values"]
        n = len(values)
        q1 = quantile(values, 0.25) if values else None
        q3 = quantile(values, 0.75) if values else None
        # Small samples yield especially unstable intervals; report no CI.
        interval = (
            bootstrap_interval(values, bootstrap_samples, f"{seed}:{algorithm}:{operation}")
            if n >= 30 else None
        )
        summaries.append({
            "algorithm": algorithm,
            "family": group["family"],
            "operation": operation,
            "successful": n,
            "failed": group["failed"],
            "missing": repetitions - len(group["iterations"]),
            "median_ns": statistics.median(values) if values else None,
            "q1_ns": q1,
            "q3_ns": q3,
            "iqr_ns": q3 - q1 if values else None,
            "median_ci_95_ns": interval,
        })
    return {
        "schema_version": 1,
        "run_id": run_id,
        "run_status": metadata.get("status"),
        "method": {
            "quantile": "linear interpolation at (n - 1) * p",
            "confidence_interval": "95% percentile bootstrap for the median",
            "bootstrap_samples": bootstrap_samples,
            "seed": seed,
            "minimum_successful_for_ci": 30,
            "assumptions": "independent, identically distributed observations within each group",
        },
        "warnings": [
            "Independence and identical distribution are not verified; serial correlation or drift can invalidate intervals.",
            "Bootstrap intervals quantify sampling variability, not systematic error or security.",
            "Incomplete groups and shared CI hardware require particular care when interpreting results.",
        ],
        "groups": summaries,
    }
