"""Parse benchmark configuration and execute experiments."""

import argparse
import contextlib
import csv
import json
import sys
from pathlib import Path

DEFAULT_FAMILIES = (
    ("ML-KEM-", "kem"),
    ("BIKE-", "kem"),
    ("HQC-", "kem"),
    ("Classic-McEliece-", "kem"),
    ("ML-DSA-", "signature"),
    ("SLH_DSA_PURE_", "signature"),
)
OPERATIONS = {
    "kem": ("keygen", "encaps", "decaps"),
    "signature": ("keygen", "sign", "verify"),
}


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def nonnegative_int(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be non-negative")
    return number


def build_parser():
    parser = argparse.ArgumentParser(description="PQC benchmark configuration")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser(
        "validate-config",
        help="validate and print a configuration; do not run benchmarks",
    )
    run = commands.add_parser("run", help="run measurements and persist results")
    analyze = commands.add_parser("analyze", help="summarize a persisted run as JSON")
    analyze.add_argument("directory", type=Path)
    analyze.add_argument("--bootstrap-samples", type=positive_int, default=2000)
    analyze.add_argument("--seed", type=int, default=0)
    report = commands.add_parser("report", help="generate a self-contained HTML report")
    report.add_argument("directory", type=Path, help="existing run directory")
    report.add_argument("--output", type=Path, required=True, help="new report directory")
    report.add_argument("--bootstrap-samples", type=positive_int, default=2000)
    report.add_argument("--seed", type=int, default=0)
    compare = commands.add_parser("compare", help="compare run medians as descriptive JSON")
    compare.add_argument("directories", type=Path, nargs="+", help="baseline followed by candidate runs")
    dashboard = commands.add_parser("dashboard", help="generate an offline interactive dashboard")
    dashboard.add_argument("directory", type=Path, help="existing run directory")
    dashboard.add_argument("--output", type=Path, required=True, help="new HTML file")
    dashboard.add_argument("--bootstrap-samples", type=positive_int, default=2000)
    dashboard.add_argument("--seed", type=int, default=0)
    for command in (validate, run):
        add_configuration_arguments(command)
    return parser


def add_configuration_arguments(command):
    command.add_argument(
        "--algorithm", action="append", dest="algorithms",
        help="enabled algorithm name; repeat to select more than one",
    )
    command.add_argument(
        "--operation", action="append", choices=("keygen", "encaps", "decaps", "sign", "verify"),
        help="operation to include; repeat to select more than one",
    )
    command.add_argument("--repetitions", type=positive_int, default=100)
    command.add_argument("--warmup", type=nonnegative_int, default=5)
    command.add_argument("--output", type=Path, default=Path("results"))


def resolve_config(args, enabled_kems, enabled_signatures):
    kems, signatures = set(enabled_kems), set(enabled_signatures)
    if args.algorithms is None:
        selected = []
        for prefix, family in DEFAULT_FAMILIES:
            candidates = sorted(name for name in (kems if family == "kem" else signatures)
                                if name.startswith(prefix)
                                and not (prefix == "ML-DSA-" and name.endswith("-extmu")))
            if not candidates:
                raise ValueError(f"no enabled algorithms in default family: {prefix}")
            selected.extend(candidates)
    else:
        selected = args.algorithms
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate algorithms are not allowed")
    requested = args.operation
    if requested and len(set(requested)) != len(requested):
        raise ValueError("duplicate operations are not allowed")

    entries = []
    used_operations = set()
    for name in selected:
        if name in kems and name in signatures:
            raise ValueError(f"ambiguous algorithm family: {name}")
        if name in kems:
            family = "kem"
        elif name in signatures:
            family = "signature"
        else:
            raise ValueError(f"algorithm not enabled: {name}")
        available = OPERATIONS[family]
        operations = [op for op in available if requested is None or op in requested]
        if not operations:
            raise ValueError(f"no selected operation applies to algorithm: {name}")
        used_operations.update(operations)
        entries.append({"name": name, "family": family, "operations": operations})

    if requested and set(requested) != used_operations:
        raise ValueError("some selected operations do not apply to any selected algorithm")

    output = args.output.expanduser()
    if output.exists() and not output.is_dir():
        raise ValueError(f"output is not a directory: {output}")
    parent = output
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    if not parent.is_dir():
        raise ValueError(f"output has a non-directory parent: {parent}")

    return {
        "algorithms": entries,
        "repetitions": args.repetitions,
        "warmup": args.warmup,
        "output": str(output),
    }


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in ("analyze", "report", "compare", "dashboard"):
        from .analysis import analyze_run

        try:
            if args.command == "dashboard":
                from .dashboard import generate_dashboard

                summary = generate_dashboard(
                    args.directory, args.output, args.bootstrap_samples, args.seed
                )
            elif args.command == "compare":
                from .compare import compare_runs

                summary = compare_runs(args.directories)
            elif args.command == "report":
                from .report import generate_report

                summary = generate_report(
                    args.directory, args.output, args.bootstrap_samples, args.seed
                )
            else:
                summary = analyze_run(args.directory, args.bootstrap_samples, args.seed)
        except (OSError, ValueError, csv.Error) as exc:
            parser.exit(1, f"error: unable to {args.command} run: {exc}\n")
        print(json.dumps(summary, indent=2))
        return 0
    try:
        # The binding can print diagnostics during import; keep stdout JSON-only.
        with contextlib.redirect_stdout(sys.stderr):
            import oqs
    except (ImportError, OSError) as exc:
        parser.exit(1, f"error: unable to load liboqs-python: {exc}\n")
    try:
        with contextlib.redirect_stdout(sys.stderr):
            config = resolve_config(
                args, oqs.get_enabled_kem_mechanisms(), oqs.get_enabled_sig_mechanisms()
            )
    except ValueError as exc:
        parser.error(str(exc))
    if args.command == "validate-config":
        print(json.dumps(config, indent=2))
        return 0
    from .results import run_experiment

    try:
        with contextlib.redirect_stdout(sys.stderr):
            result = run_experiment(config, oqs)
    except OSError as exc:
        parser.exit(1, f"error: unable to write results: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "completed" else 1
