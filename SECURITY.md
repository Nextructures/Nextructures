# Security Policy

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.
Use GitHub Private Vulnerability Reporting (Security tab -> Report a vulnerability) or email **Khalid Ragab** directly at `khalidragab0101@gmail.com` with reproduction steps.

## Security Principles

- Nextructures runs **local-first** (SQLite) with **zero required external servers** and **telemetry disabled by default**.
- No hardcoded passwords, backdoors, API keys, or remote license kill switches are permitted.
- Every commit and release is scanned by `scripts/check_oss_compliance.py`.
