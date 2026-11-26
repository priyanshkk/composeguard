# Contributing to ComposeGuard

Thanks for taking the time. Small, focused contributions are very welcome.

## Quick start

```bash
git clone https://github.com/priyanshkk/composeguard.git
cd composeguard
python -m venv .venv
. .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
pip install pytest
python -m pytest
```

## Adding a rule

1. Add a pure function to `composeguard/rules.py` that yields `Finding` objects.
2. Register it in `RULES` and document its ID in `RULE_HELP`.
3. Add at least one test in `tests/test_composeguard.py` and a row to the rules table in `README.md`.
4. Make sure the rule is deterministic and works offline. No Docker API calls, no network.

## Reporting bugs

Open an issue with:
- the Compose file (redact secrets!)
- the exact command you ran
- the output and your Python version

## Good first issues

Look for issues labelled `good first issue`. Documentation improvements, more Compose syntax coverage and false-positive reports are all useful.

If this tool saved you time, a ⭐ on the repo is the easiest way to support it.
