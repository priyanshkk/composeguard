# Launch posts — ComposeGuard

Ready-to-publish drafts. Replace nothing except the link if you want to add a UTM tag. Repo: https://github.com/priyanshkk/composeguard · Demo/docs: https://priyanshkk.github.io/composeguard/

---

## X / Twitter thread

**1/**
I got tired of finding `POSTGRES_PASSWORD: hunter2` in copy-pasted docker-compose files.

So I built ComposeGuard: an offline Docker Compose validator that catches hardcoded secrets, duplicate ports, privileged containers and unpinned images before you deploy.

12 rules · Python · zero telemetry · CI-ready 🧵

**2/**
`docker compose config` tells you the YAML is valid.
ComposeGuard tells you whether it's safe to run.

- 4 errors, 2 warnings, 4 info in the sample stack
- readiness score out of 100
- exit code 1 on errors
- `--json` for scripts

**3/**
The rules I wish I had when I started self-hosting:
CG002 hardcoded secrets
CG003 privileged: true
CG005 duplicate host ports
CG007 missing healthchecks
CG008 missing env_file
CG011 duplicate container names

**4/**
It never phones home. No Docker daemon, no API key, no account. Just:

`pip install composeguard`
`composeguard docker-compose.yml`

Docs + browser quick check: https://priyanshkk.github.io/composeguard/

**5/**
If you run a homelab or ship Compose files in CI, I'd love your feedback — especially rules I'm missing.

⭐ https://github.com/priyanshkk/composeguard

---

## Hacker News (Show HN)

**Title:** Show HN: ComposeGuard – offline Docker Compose auditor for homelabs and CI

**Body:**
Hi HN,

I built ComposeGuard after one too many copy-pasted Compose files with hardcoded passwords and colliding host ports.

`docker compose config` validates syntax; ComposeGuard checks deployment readiness. It currently has 12 deterministic rules: unpinned images, hardcoded credentials in `environment`, `privileged: true`, missing restart policies, duplicate published ports, broad interface bindings, missing healthchecks, missing `env_file`, obsolete `version:`, undefined `depends_on` targets and duplicate `container_name`.

It is a Python CLI with one dependency (PyYAML), emits a plain-text or JSON report, scores the stack out of 100 and returns a non-zero exit code based on `--fail-on error|warning|never`. Everything runs locally — no Docker daemon, no telemetry, no API key.

Repo: https://github.com/priyanshkk/composeguard
Docs and a lightweight browser checker: https://priyanshkk.github.io/composeguard/

I'd especially like feedback on false positives and on which homelab-specific rules would be worth adding next. Thanks!

---

## Reddit — r/homelab / r/selfhosted

**Title:** I built an offline Compose-file auditor after finding a hardcoded password in my own stack

**Body:**
TL;DR: `pip install composeguard` → `composeguard docker-compose.yml` gives you a readiness score and explains every problem in plain English. No cloud, no daemon, no account.

I keep seeing the same issues in Compose files shared here: `image: nginx:latest`, `POSTGRES_PASSWORD: actuallyapassword`, two containers fighting over port 8080, `privileged: true` copied from a tutorial, and `env_file` entries that only exist on the original author's machine.

ComposeGuard checks 12 of those deterministically and works on a whole homelab folder:

```
composeguard ~/homelab/*/docker-compose.yml --fail-on warning
```

It also has `--json` for scripts and a browser-side quick checker on the docs site: https://priyanshkk.github.io/composeguard/

Repo (MIT): https://github.com/priyanshkk/composeguard

What rule would you add first? I'm collecting ideas for v0.2.

---

## LinkedIn

Post:

Most self-hosting incidents don't start with a sophisticated attack. They start with a copied `docker-compose.yml`.

I built ComposeGuard to catch the boring-but-expensive mistakes before deployment: hardcoded secrets, duplicate host ports, privileged containers, unpinned images and missing env files.

It's fully offline, written in Python, CI-friendly (JSON + exit codes), and MIT licensed.

Repo: https://github.com/priyanshkk/composeguard
Live docs: https://priyanshkk.github.io/composeguard/

If you run a homelab or maintain Compose stacks, I'd value your feedback.

---

## dev.to / Hashnode outline

Title: "I built an offline Docker Compose validator after my homelab kept breaking"

Sections:
1. The three-line Compose file that cost me an evening
2. Why `docker compose config` isn't enough
3. The 12 rules (table from the README)
4. Reading the report: errors, warnings, score
5. Wiring it into GitHub Actions
6. What I deliberately left out (no secret scanner, no Docker API)
7. Try it + feedback link

---

## Quick star-growth checklist

- [ ] Publish the X thread (quote-tweet your own best result screenshot)
- [ ] Submit the Show HN post in the morning (US time)
- [ ] Post to r/selfhosted and r/homelab on different days
- [ ] Add the repo to your LinkedIn "Projects" section
- [ ] Ask 3–5 people who run homelabs to try it and file one issue
- [ ] Pin `composeguard` on your GitHub profile
