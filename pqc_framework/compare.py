"""Describe differences between completed benchmark runs, without causal claims."""

import json
from pathlib import Path

from .analysis import analyze_run


def load_run(directory):
    """Load validated descriptive summaries and their environment metadata."""
    directory = Path(directory)
    # Comparison uses medians only; bootstrap intervals are not used here.
    summary = analyze_run(directory, bootstrap_samples=1)
    with (directory / "metadata.json").open(encoding="utf-8") as handle:
        metadata = json.load(handle)
    groups = {
        (group["algorithm"], group["operation"]): group
        for group in summary["groups"]
    }
    return summary, metadata, groups


def complete(group, metadata):
    return (
        metadata.get("status") == "completed"
        and group is not None
        and group["successful"] > 0
        and group["failed"] == 0
        and group["missing"] == 0
    )


def compare_runs(directories):
    """Compare each later run against the first, preserving unmatched groups."""
    if len(directories) < 2:
        raise ValueError("at least two run directories are required")
    loaded = [load_run(directory) for directory in directories]
    ids = [summary["run_id"] for summary, _, _ in loaded]
    if len(set(ids)) != len(ids):
        raise ValueError("run identifiers must be distinct")

    baseline_summary, baseline_meta, baseline_groups = loaded[0]
    comparisons = []
    for summary, metadata, groups in loaded[1:]:
        differences = []
        for key in sorted(baseline_groups.keys() | groups.keys()):
            old, new = baseline_groups.get(key), groups.get(key)
            old_median = old["median_ns"] if old else None
            new_median = new["median_ns"] if new else None
            eligible = complete(old, baseline_meta) and complete(new, metadata)
            delta = new_median - old_median if eligible else None
            percent = (delta / old_median * 100) if eligible and old_median != 0 else None
            differences.append({
                "algorithm": key[0],
                "operation": key[1],
                "baseline_successful": old["successful"] if old else None,
                "candidate_successful": new["successful"] if new else None,
                "baseline_median_ns": old_median,
                "candidate_median_ns": new_median,
                "difference_ns": delta,
                "difference_percent": percent,
            })
        comparisons.append({
            "candidate_run_id": summary["run_id"],
            "groups": differences,
        })

    runs = [{
        "run_id": summary["run_id"],
        "status": metadata.get("status"),
        "started_at": metadata.get("started_at"),
        "config": metadata.get("config"),
        "signature_message": metadata.get("signature_message"),
        "environment": metadata.get("environment"),
    } for summary, metadata, _ in loaded]
    return {
        "schema_version": 1,
        "baseline_run_id": baseline_summary["run_id"],
        "runs": runs,
        "comparisons": comparisons,
        "warnings": [
            "Differences are descriptive, not significance tests or evidence of causation.",
            "Compare environments, versions, message, operation settings and system conditions before interpreting changes.",
            "Different implementations, hardware, load or uncontrolled frequency may confound comparisons.",
            "Deltas are omitted for incomplete, failed, missing or empty groups; percentage is omitted for a zero baseline.",
        ],
    }
