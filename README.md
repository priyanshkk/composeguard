# ComposeGuard

**Offline Docker Compose validator and deployment-readiness auditor for homelabs, self-hosted stacks and CI.**

`docker compose config` tells you whether the YAML is valid. **ComposeGuard tells you whether it is safe and maintainable to actually run** — before you deploy, before you expose a port to the internet, and before a hardcoded password ends up in Git.

- ✅ **100% offline** — no API key, no telemetry, no Docker daemon required
- ✅ **CI-friendly** — JSON output and severity-based exit codes
- ✅ **Homelab-aware** — catches the mistakes self-hosters actually make
- ✅ **Zero-config** — one command, Python 3.10+, single dependency (`PyYAML`)
- ✅ **12 deterministic rules** with stable IDs (`CG001` … `CG011`)

Live docs and quick checker: **https://priyanshkk.github.io/composeguard/**

---

## Why this exists

Self-hosting is growing fast: Vaultwarden, Jellyfin, Immich, Gitea, n8n and dozens of other services are deployed with Docker Compose. Most people copy a `docker-compose.yml` from a blog, change a few ports, and push it. That is where things break:

- two services publishing the same host port
- `POSTGRES_PASSWORD: actualpassword` committed in plain text
- `privileged: true` copied from a tutorial
- `image: nginx:latest` silently changing on every restart
- `env_file: .env` that only exists on someone else's laptop

ComposeGuard reads your Compose files, explains every problem in plain English, and gives you a readiness score.

---

## Install

```bash
pip install composeguard
```

Or run it from a checkout with no install step:

```bash
python -m composeguard docker-compose.yml
```

Requires **Python 3.10+** and `PyYAML>=6.0`. Nothing is uploaded anywhere.

---

## Quick start

```bash
composeguard docker-compose.yml
```

Sample output from [`examples/docker-compose.yml`](examples/docker-compose.yml):

```text
examples/docker-compose.yml  (3 services)
  ERROR CG002  api              Hardcoded value for DATABASE_PASSWORD; use ${VAR} with an .env file or a secret manager.
  ERROR CG003  api              privileged: true grants root-level host access.
  ERROR CG005  api              Host port 8080 is already published by service 'web'.
  ERROR CG008  api              env_file '.env.production' does not exist next to this Compose file.
  WARN  CG001  web              Image 'nginx:latest' is not pinned to a version.
  WARN  CG004  api              No restart policy; add 'restart: unless-stopped' for long-running services.
  INFO  CG007  api              No healthcheck defined; add one for services others depend on.
  INFO  CG007  database         No healthcheck defined; add one for services others depend on.
  INFO  CG007  web              No healthcheck defined; add one for services others depend on.
  INFO  CG009  -                'version:' is ignored by Compose v2; remove it to avoid confusion.
  Score 48/100  |  4 errors, 2 warnings, 4 info
```

Exit code is `1` when an error is found, so it drops straight into a CI pipeline.

### Audit a whole homelab

```bash
composeguard ~/homelab/*/docker-compose.yml
```

### JSON for scripts

```bash
composeguard docker-compose.yml --json
```

```json
{
  "file": "docker-compose.yml",
  "services": 3,
  "score": 48,
  "counts": { "error": 4, "warning": 2, "info": 4 },
  "findings": [
    {
      "rule": "CG002",
      "severity": "error",
      "service": "api",
      "message": "Hardcoded value for DATABASE_PASSWORD; use ${VAR} with an .env file or a secret manager."
    }
  ]
}
```

### Fail on warnings too

```bash
composeguard docker-compose.yml --fail-on warning
```

`--fail-on` accepts `error` (default), `warning` or `never`. Use `--quiet` to suppress output while keeping the exit code.

---

## Rules

| ID | Severity | What it catches |
| --- | --- | --- |
| `CG000` | error | Missing `services:` mapping or unreadable / invalid YAML |
| `CG001` | warning | Unpinned images (`:latest` or implicit latest) |
| `CG002` | error | Hardcoded passwords, tokens, API keys and credentials in `environment` |
| `CG003` | error | `privileged: true` containers |
| `CG004` | warning | Missing `restart` policy |
| `CG005` | error | Two services publishing the same host port |
| `CG006` | warning | Ports bound to all interfaces (`0.0.0.0`, `::`, `*`) |
| `CG007` | info | Missing `healthcheck` |
| `CG008` | error | Referenced `env_file` that does not exist |
| `CG009` | info | Obsolete top-level `version:` key in Compose v2 |
| `CG010` | error | `depends_on` pointing to an undefined service |
| `CG011` | error | Duplicate `container_name` across services |

Score starts at 100: `-10` per error, `-4` per warning, `-1` per info, floor 0. `${VAR}` references are never treated as hardcoded secrets.

Short and long `ports` syntax, list and mapping `environment` syntax, and `env_file` mappings are all supported.

---

## GitHub Actions

```yaml
name: ComposeGuard
on: [push, pull_request]

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install composeguard
      - run: composeguard docker-compose.yml --fail-on warning
```

---

## What it is not

ComposeGuard is a **readiness auditor**, not a replacement for `docker compose config` or a secret scanner like gitleaks. It intentionally uses a small, explicit rule set so results are deterministic and explainable. It never contacts Docker Hub or your running containers.

---

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
pip install pytest
python -m pytest
```

17 tests cover every rule, CLI exit codes, JSON output and error handling.

---

## License

MIT — see [LICENSE](LICENSE).

Built by [Priyanshu Kumar](https://github.com/priyanshkk) · [portfolio](https://priyanshkk.github.io/) · Python, TypeScript and privacy-first developer tools.
