"""Command-line interface for URIA."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .analytics import analyze
from .dataset import load_dataset
from .errors import DataValidationError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="uria",
        description="Calculate reliability indicators for urban infrastructure assets.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze_parser = commands.add_parser("analyze", help="analyze a JSON asset and failure dataset")
    analyze_parser.add_argument("--input", "-i", required=True, help="path to the JSON dataset")
    analyze_parser.add_argument(
        "--output", "-o", default="-", help="report path; use '-' for standard output (default)"
    )
    return parser


def _write_report(payload: str, destination: str) -> None:
    if destination == "-":
        sys.stdout.write(payload)
        return
    target = Path(destination)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=target.parent, prefix=f".{target.name}.",
            suffix=".tmp", delete=False,
        ) as handle:
            temporary_name = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, target)
    except OSError:
        if temporary_name is not None:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
        raise


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.output != "-" and Path(args.input).resolve() == Path(args.output).resolve():
            raise DataValidationError("output path must differ from the input dataset path")
        dataset = load_dataset(args.input)
        report = analyze(dataset)
        payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        _write_report(payload, args.output)
    except DataValidationError as exc:
        print(f"uria: error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"uria: error: cannot write report: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
