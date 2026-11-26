from __future__ import annotations

import json
from pathlib import Path

import pytest

from composeguard.auditor import AuditError, audit_file, audit_files
from composeguard.cli import main, render_text, should_fail


def write_compose(tmp_path: Path, text: str, name: str = "docker-compose.yml") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def rules(report: dict) -> set[str]:
    return {f["rule"] for f in report["findings"]}


def test_clean_stack_has_no_errors(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  web:
    image: nginx:1.27-alpine
    restart: unless-stopped
    ports:
      - "127.0.0.1:8080:80"
    environment:
      APP_ENV: production
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost"]
""",
    )
    report = audit_file(path)
    assert report["counts"]["error"] == 0
    assert report["score"] == 100
    assert report["services"] == 1


def test_detects_hardcoded_secret(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  db:
    image: postgres:16
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "pg_isready"]
    environment:
      POSTGRES_PASSWORD: super-secret-123
""",
    )
    report = audit_file(path)
    assert "CG002" in rules(report)
    assert report["counts"]["error"] >= 1


def test_variable_reference_is_not_a_secret_finding(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  db:
    image: postgres:16
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "pg_isready"]
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
""",
    )
    assert "CG002" not in rules(audit_file(path))


def test_detects_duplicate_host_ports(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  a:
    image: nginx:1.27
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    ports: ["8080:80"]
  b:
    image: httpd:2.4
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    ports:
      - target: 80
        published: 8080
""",
    )
    report = audit_file(path)
    assert "CG005" in rules(report)


def test_detects_privileged_and_unpinned_image(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  tool:
    image: alpine:latest
    privileged: true
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
""",
    )
    found = rules(audit_file(path))
    assert {"CG001", "CG003"} <= found


def test_detects_missing_restart_and_healthcheck(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  app:
    image: myapp:1.0
""",
    )
    found = rules(audit_file(path))
    assert {"CG004", "CG007"} <= found


def test_detects_undefined_dependency(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  app:
    image: myapp:1.0
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    depends_on:
      - missing
""",
    )
    assert "CG010" in rules(audit_file(path))


def test_detects_missing_env_file(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  app:
    image: myapp:1.0
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    env_file: .env.production
""",
    )
    report = audit_file(path)
    assert "CG008" in rules(report)
    (tmp_path / ".env.production").write_text("KEY=value\n", encoding="utf-8")
    assert "CG008" not in rules(audit_file(path))


def test_detects_duplicate_container_names(tmp_path):
    path = write_compose(
        tmp_path,
        """
services:
  a:
    image: nginx:1.27
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    container_name: shared
  b:
    image: httpd:2.4
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
    container_name: shared
""",
    )
    assert "CG011" in rules(audit_file(path))


def test_version_key_is_informational(tmp_path):
    path = write_compose(
        tmp_path,
        """
version: "3.9"
services:
  app:
    image: myapp:1.0
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
""",
    )
    report = audit_file(path)
    assert "CG009" in rules(report)
    assert report["counts"]["info"] == 1


def test_invalid_yaml_becomes_error_finding(tmp_path):
    path = write_compose(tmp_path, "services:\n  app: [unclosed\n")
    reports = audit_files([str(path)])
    assert reports[0]["counts"]["error"] == 1
    assert reports[0]["findings"][0]["rule"] == "CG000"


def test_missing_file_raises_audit_error(tmp_path):
    with pytest.raises(AuditError):
        audit_file(tmp_path / "nope.yml")


def test_score_never_below_zero(tmp_path):
    path = write_compose(tmp_path, "services:\n  a:\n    image: x:latest\n    privileged: true\n")
    assert audit_file(path)["score"] >= 0


def test_fail_on_policy():
    report = {
        "counts": {"error": 0, "warning": 1, "info": 0},
    }
    assert not should_fail([report], "error")
    assert should_fail([report], "warning")
    assert not should_fail([report], "never")


def test_cli_json_and_exit_code(tmp_path, capsys):
    path = write_compose(
        tmp_path,
        """
services:
  app:
    image: myapp:latest
    environment:
      API_KEY: abc123
""",
    )
    code = main([str(path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert code == 1
    assert payload["counts"]["error"] == 1
    assert {"CG001", "CG002", "CG004", "CG007"} <= rules(payload)


def test_cli_clean_exit_zero_and_text(tmp_path, capsys):
    path = write_compose(
        tmp_path,
        """
services:
  app:
    image: myapp:1.0
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "true"]
""",
    )
    assert main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "Score 100/100" in out
    assert "no issues found" in out


def test_render_text_handles_empty_findings():
    rendered = render_text(
        [
            {
                "file": "x.yml",
                "services": 0,
                "score": 100,
                "counts": {"error": 0, "warning": 0, "info": 0},
                "findings": [],
            }
        ]
    )
    assert "OK - no issues found" in rendered
