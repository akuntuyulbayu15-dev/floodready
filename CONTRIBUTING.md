# Contributing to FloodReady

Thanks for helping households prepare for floods. Contributions of all
sizes are welcome: code, documentation, translations, local threshold
knowledge, and checklist improvements.

## Ground rules

1. **Standard library only.** FloodReady must run offline on any
   Python 3.10+ install, including old laptops in evacuation posts.
   Pull requests adding runtime dependencies will be declined.
2. **Safety first.** This tool informs real evacuation decisions.
   Changes to thresholds or recommended actions must cite a source
   (BMKG, BPBD/BNPB, or peer-reviewed / official guidance) in the PR.
   When in doubt, err toward earlier warning, never later.
3. **No network, no telemetry, no accounts.** Ever.
4. **Official warnings take precedence** — keep that disclaimer visible
   in user-facing output.

## Development setup

```bash
git clone https://github.com/akuntuyulbayu15-dev/floodready.git
cd floodready
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

No installation or virtualenv is required for development, though
`pip install -e .` also works.

## Making a change

1. Open an issue first for anything larger than a typo or small fix,
   so we can agree on the approach.
2. Add or update tests for behaviour changes — threshold boundaries
   especially. The test suite must stay green:
   `PYTHONPATH=src python3 -m unittest discover -s tests`
3. Keep the core (`src/floodready/core.py`) pure: calculation and
   validation only, no I/O. CLI concerns belong in `cli.py`.
4. Update `README.md` and `CHANGELOG.md` (Unreleased section) when
   behaviour or thresholds change.
5. Write clear commit messages (`feat:`, `fix:`, `docs:`, `test:`).

## Reporting bugs

Use the bug report template. Include your Python version, the exact
command, what you expected, and what happened. For wrong alert levels,
include the input numbers and the source you believe is correct.

By participating you agree to our [Code of Conduct](CODE_OF_CONDUCT.md).
