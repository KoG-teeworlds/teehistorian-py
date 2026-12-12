"""Command line: ``teehistorian-py redact <in> <out> --policy <file>``."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

import teehistorian_py as th

from .redaction import PolicyError, RedactionError, load_policy, redact_file


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="teehistorian-py")
    commands = parser.add_subparsers(dest="command", required=True)
    redact = commands.add_parser(
        "redact",
        help="write a redacted copy of a recording; the input is only read",
        description="Write a redacted copy and its manifest. Nothing is overwritten.",
    )
    redact.add_argument("input", help="the raw recording (opened read-only)")
    redact.add_argument("output", help="the copy to create; it must not exist")
    redact.add_argument("--policy", required=True, help="policy file (.json, or .yaml with PyYAML)")
    redact.add_argument(
        "--manifest", help="manifest path (default: <output>.redaction.json); it must not exist"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        policy = load_policy(args.policy)
        manifest = redact_file(args.input, args.output, policy, args.manifest)
    except (PolicyError, RedactionError, th.TeehistorianError, OSError) as error:
        print(f"teehistorian-py: {error}", file=sys.stderr)
        return 1
    counts = ", ".join(f"{name} {n}" for name, n in manifest["redacted"].items()) or "nothing"
    print(
        f"{args.output}: policy {policy.id} v{policy.version}, replaced {counts}"
        f" in {manifest['chunks']['changed']} of {manifest['chunks']['total']} chunks, verified"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
