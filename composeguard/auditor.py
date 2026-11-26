"""Load Compose documents and run the full rule set."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - dependency is declared in pyproject.toml
    raise SystemExit("ComposeGuard needs PyYAML. Install it with: pip install composeguard") from exc

from .rules import RULES, Finding

SEVERITY_PENALTY = {"error": 10, "warning": 4, "info": 1}


class AuditError(Exception):
    """Raised when a file cannot be read or parsed as YAML."""


def audit_document(doc: dict[str, Any], source: Path) -> list[Finding]:
    """Run every rule against an already parsed Compose document."""
    if not isinstance(doc, dict):
        doc = {}
    findings: list[Finding] = []
    for rule in RULES:
        findings.extend(rule(doc, source))
    order = {"error": 0, "warning": 1, "info": 2}
    return sorted(findings, key=lambda f: (order[f.severity], f.rule, f.service))


def audit_file(path: str | Path) -> dict[str, Any]:
    """Audit one Compose file and return a JSON-serialisable report."""
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise AuditError(f"File not found: {source}")
    try:
        text = source.read_text(encoding="utf-8")
    except OSError as exc:
        raise AuditError(f"Cannot read {source}: {exc}") from exc
    try:
        doc = yaml.safe_load(text) or {}
    except yaml.YAMLError as exc:
        raise AuditError(f"Invalid YAML in {source}: {exc}") from exc
    if not isinstance(doc, dict):
        doc = {}

    findings = audit_document(doc, source)
    counts = {severity: sum(1 for f in findings if f.severity == severity) for severity in SEVERITY_PENALTY}
    score = max(0, 100 - sum(SEVERITY_PENALTY[f.severity] for f in findings))
    return {
        "file": str(source),
        "services": len(doc.get("services", {})) if isinstance(doc.get("services"), dict) else 0,
        "score": score,
        "counts": counts,
        "findings": [f.as_dict() for f in findings],
    }


def audit_files(paths: list[str]) -> list[dict[str, Any]]:
    """Audit multiple files; parsing errors become error findings, not crashes."""
    reports: list[dict[str, Any]] = []
    for path in paths:
        try:
            reports.append(audit_file(path))
        except AuditError as exc:
            reports.append(
                {
                    "file": path,
                    "services": 0,
                    "score": 0,
                    "counts": {"error": 1, "warning": 0, "info": 0},
                    "findings": [Finding("CG000", "error", "-", str(exc)).as_dict()],
                }
            )
    return reports
