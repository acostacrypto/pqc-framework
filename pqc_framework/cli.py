"""Parse and validate benchmark configuration without running measurements."""

import argparse
import contextlib
import json
import sys
from pathlib import Path

DEFAULT_ALGORITHMS = (
    "ML-KEM-768",
    "HQC-3",
    "ML-DSA-65",
    "SLH_DSA_PURE_SHA2_128F",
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
    validate.add_argument(
        "--algorithm", action="append", dest="algorithms",
        help="enabled algorithm name; repeat to select more than one",
    )
    validate.add_argument(
        "--operation", action="append", choices=("keygen", "encaps", "decaps", "sign", "verify"),
        help="operation to include; repeat to select more than one",
    )
    validate.add_argument("--repetitions", type=positive_int, default=30)
    validate.add_argument("--warmup", type=nonnegative_int, default=5)
    validate.add_argument("--output", type=Path, default=Path("results"))
    return parser


def resolve_config(args, enabled_kems, enabled_signatures):
    selected = args.algorithms if args.algorithms is not None else DEFAULT_ALGORITHMS
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate algorithms are not allowed")
    requested = args.operation
    if requested and len(set(requested)) != len(requested):
        raise ValueError("duplicate operations are not allowed")

    kems, signatures = set(enabled_kems), set(enabled_signatures)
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
    print(json.dumps(config, indent=2))
    return 0
