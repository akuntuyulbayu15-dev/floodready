# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x   | ✅        |

## Design posture

FloodReady is deliberately low-risk software:

- Python standard library only; no third-party dependencies.
- No network access, no telemetry, no accounts, no credentials.
- No `eval`/`exec`, no subprocesses, no dynamic code loading.
- All numeric input is range-validated before use.
- It reads no files and writes nothing except its own stdout/stderr.

## Reporting a vulnerability

Please do **not** open a public issue for security problems. Use
GitHub's private vulnerability reporting ("Report a vulnerability"
under the repository's Security tab) if available, or contact the
maintainer privately. Include steps to reproduce and the impact you
foresee. You can expect an acknowledgement within a few days.

Safety-critical correctness bugs (e.g. an alert level that is too low
for given inputs) are treated with the same priority as security
reports — please report those privately too if publicising them first
could put people at risk, otherwise a normal issue with sources is fine.
