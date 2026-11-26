"""Command-line entry point for ComposeGuard."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .auditor import audit_files

LABELS = {"error": "ERROR", "warning": "WARN ", "info": "INFO "}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="composeguard",
        description="Offline Docker Compose validator and deployment readiness auditor.",
        epilog="Example: composeguard docker-compose.yml --fail-on warning",
    )
    parser.add_argument("paths", nargs="+", help="Compose file(s) to audit")
    parser.add_argument("--json", action="store_true", help="Emit a JSON report for CI or scripts")
    parser.add_argument(
        "--fail-on",
        choices=("error", "warning", "never"),
        default="error",
        help="Minimum severity that makes the command exit non-zero (default: error)",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress the human-readable report")
    parser.add_argument("--version", action="version", version=f"composeguard {__version__}")
    return parser


def render_text(reports: list[dict]) -> str:
    lines: list[str] = []
    for report in reports:
        counts = report["counts"]
        lines.append(f"{report['file']}  ({report['services']} services)")
        if not report["findings"]:
            lines.append("  OK - no issues found.")
        for finding in report["findings"]:
            lines.append(
                f"  {LABELS[finding['severity']]} {finding['rule']}  {finding['service']:<16} {finding['message']}"
            )
        lines.append(
            f"  Score {report['score']}/100  |  {counts['error']} errors, "
            f"{counts['warning']} warnings, {counts['info']} info"
        )
        lines.append("")
    return "\n".join(lines).rstrip()


def should_fail(reports: list[dict], fail_on: str) -> bool:
    if fail_on == "never":
        return False
    if fail_on == "error":
        return any(report["counts"]["error"] for report in reports)
    return any(report["counts"]["error"] or report["counts"]["warning"] for report in reports)


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    reports = audit_files(list(args.paths))

    if args.json:
        print(json.dumps(reports if len(reports) > 1 else reports[0], indent=2))
    elif not args.quiet:
        print(render_text(reports))

    return 1 if should_fail(reports, args.fail_on) else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
