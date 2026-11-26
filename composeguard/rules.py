"""Deterministic audit rules for Docker Compose files.

Every rule is pure: it receives the parsed Compose document plus the path of the
source file and returns a list of findings. No network calls, no Docker daemon.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

SEVERITIES = ("error", "warning", "info")
SECRET_HINTS = ("PASSWORD", "PASSWD", "TOKEN", "SECRET", "API_KEY", "APIKEY", "CREDENTIAL", "PRIVATE_KEY")


@dataclass(frozen=True, slots=True)
class Finding:
    rule: str
    severity: str
    service: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return asdict(self)


def _services(doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = doc.get("services")
    if not isinstance(raw, dict):
        return {}
    return {name: body for name, body in raw.items() if isinstance(body, dict)}


def _host_ports(value: Any) -> list[int]:
    """Extract published host ports from short or long Compose syntax."""
    ports: list[int] = []
    entries = value if isinstance(value, list) else [value]
    for entry in entries:
        if isinstance(entry, dict):
            published = entry.get("published")
            if published is None:
                continue
            entries_text = [str(published)]
        elif isinstance(entry, (str, int)):
            entries_text = [str(entry)]
        else:
            continue

        for text in entries_text:
            parts = text.split("/")[0].split(":")
            host = parts[0] if len(parts) < 3 else parts[1]
            first = host.split("-", 1)[0]
            if first.isdigit():
                ports.append(int(first))
    return ports


def _environment(body: dict[str, Any]) -> dict[str, str]:
    raw = body.get("environment")
    if isinstance(raw, dict):
        return {str(k): "" if v is None else str(v) for k, v in raw.items()}
    if isinstance(raw, list):
        result: dict[str, str] = {}
        for item in raw:
            text = str(item)
            if "=" in text:
                key, value = text.split("=", 1)
                result[key] = value
            else:
                result[text] = ""
        return result
    return {}


def _env_files(body: dict[str, Any]) -> list[str]:
    raw = body.get("env_file")
    if raw is None:
        return []
    entries = raw if isinstance(raw, list) else [raw]
    paths: list[str] = []
    for entry in entries:
        if isinstance(entry, str):
            paths.append(entry)
        elif isinstance(entry, dict) and isinstance(entry.get("path"), str):
            paths.append(entry["path"])
    return paths


def rule_invalid_document(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    if not isinstance(doc.get("services"), dict):
        yield Finding("CG000", "error", "-", "No valid 'services:' mapping found in this file.")


def rule_version_key(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    if "version" in doc:
        yield Finding("CG009", "info", "-", "'version:' is ignored by Compose v2; remove it to avoid confusion.")


def rule_unpinned_images(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        image = body.get("image")
        if not isinstance(image, str) or not image.strip():
            continue
        image = image.strip()
        if image.endswith(":latest") or ":" not in image.rsplit("/", 1)[-1]:
            yield Finding("CG001", "warning", name, f"Image '{image}' is not pinned to a version.")


def rule_hardcoded_secrets(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        for key, value in _environment(body).items():
            upper = key.upper()
            if not any(hint in upper for hint in SECRET_HINTS):
                continue
            stripped = value.strip()
            if not stripped or stripped.startswith("${"):
                continue
            yield Finding(
                "CG002",
                "error",
                name,
                f"Hardcoded value for {key}; use ${{VAR}} with an .env file or a secret manager.",
            )


def rule_privileged(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        if body.get("privileged") is True:
            yield Finding("CG003", "error", name, "privileged: true grants root-level host access.")


def rule_missing_restart(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        if "restart" not in body:
            yield Finding("CG004", "warning", name, "No restart policy; add 'restart: unless-stopped' for long-running services.")


def rule_port_conflicts(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    seen: dict[int, str] = {}
    for name, body in _services(doc).items():
        for port in _host_ports(body.get("ports", [])):
            if port in seen:
                yield Finding(
                    "CG005",
                    "error",
                    name,
                    f"Host port {port} is already published by service '{seen[port]}'.",
                )
            else:
                seen[port] = name


def rule_broad_port_binding(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        entries = body.get("ports", [])
        entries = entries if isinstance(entries, list) else [entries]
        for entry in entries:
            text = entry if isinstance(entry, str) else ""
            host_ip = text.split(":")[0] if len(text.split(":")) == 3 else ""
            if host_ip in {"0.0.0.0", "::", "*"}:
                yield Finding("CG006", "warning", name, f"Port {text} is exposed on all interfaces; bind to 127.0.0.1 if it is internal.")


def rule_missing_healthcheck(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        if "healthcheck" not in body:
            yield Finding("CG007", "info", name, "No healthcheck defined; add one for services others depend on.")


def rule_missing_env_file(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    for name, body in _services(doc).items():
        for env_file in _env_files(body):
            candidate = Path(env_file)
            if not candidate.is_absolute():
                candidate = base.parent / candidate
            if not candidate.exists():
                yield Finding("CG008", "error", name, f"env_file '{env_file}' does not exist next to this Compose file.")


def rule_unknown_dependency(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    services = _services(doc)
    for name, body in services.items():
        depends = body.get("depends_on", [])
        names = list(depends.keys()) if isinstance(depends, dict) else depends
        if not isinstance(names, list):
            continue
        for dependency in names:
            dependency = str(dependency)
            if dependency not in services:
                yield Finding("CG010", "error", name, f"depends_on references undefined service '{dependency}'.")


def rule_duplicate_container_name(doc: dict[str, Any], base: Path) -> Iterable[Finding]:
    seen: dict[str, str] = {}
    for name, body in _services(doc).items():
        container = body.get("container_name")
        if not isinstance(container, str) or not container:
            continue
        if container in seen:
            yield Finding(
                "CG011",
                "error",
                name,
                f"container_name '{container}' is already used by service '{seen[container]}'.",
            )
        else:
            seen[container] = name


RULES = (
    rule_invalid_document,
    rule_version_key,
    rule_unpinned_images,
    rule_hardcoded_secrets,
    rule_privileged,
    rule_missing_restart,
    rule_port_conflicts,
    rule_broad_port_binding,
    rule_missing_healthcheck,
    rule_missing_env_file,
    rule_unknown_dependency,
    rule_duplicate_container_name,
)

RULE_HELP = {
    "CG000": "Compose file must contain a services mapping.",
    "CG001": "Pin images to an explicit version instead of latest / implicit latest.",
    "CG002": "Never commit literal passwords, tokens or API keys in environment blocks.",
    "CG003": "Avoid privileged containers; use narrower capabilities instead.",
    "CG004": "Long-running services need an explicit restart policy.",
    "CG005": "Two services cannot publish the same host port.",
    "CG006": "Avoid exposing internal services on every network interface.",
    "CG007": "A healthcheck makes dependencies and restarts meaningful.",
    "CG008": "Referenced env_file must exist relative to the Compose file.",
    "CG009": "Compose v2 does not use the top-level version key.",
    "CG010": "depends_on must point to a service defined in the same file.",
    "CG011": "container_name values must be unique across services.",
}
