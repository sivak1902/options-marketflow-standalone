# Security policy

## Intended deployment

Options MarketFlow is a local, single-user research application. It binds to `127.0.0.1` by default and is not designed as a multi-user or internet-facing service. Do not expose it publicly without a separately reviewed authentication, authorization, transport-security and deployment design.

## Protect credentials and data

- Enter broker tokens only in the local Settings page. Never commit tokens, API secrets, OTPs, screenshots containing credentials, or broker SDK logs.
- Treat broker SDK logs and locally recorded market data as confidential. Check broker/exchange terms before storing or sharing data.
- Revoke any token or secret that may have been exposed.
- Runtime data under `data/` is intentionally excluded from Git by `.gitignore`.

## Reporting a vulnerability

Please do not report exploitable details in a public issue. If GitHub private vulnerability reporting is enabled, use it; otherwise contact the repository owner privately and include the affected version and sanitized reproduction steps.

## Current limitations

CI smoke tests do not constitute a penetration test, dependency audit, broker certification, or live-feed validation. Keep dependencies updated and investigate security advisories before release.
