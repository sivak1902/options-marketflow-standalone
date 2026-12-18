# GitHub preparation validation — 18 December 2026

## Verified locally

- Python 3.12.6 compile check: passed (`run.py`, `live_data_archive.py`, `options_public`, `tests`).
- Offline HTTP smoke tests: 4/4 passed. Covered Dashboard, Live Simulation, Settings, Paper Trading, Documentation, instrument catalogue, offline simulation response, security headers and rejection of an untrusted Host header.
- `python -m pip check`: passed for the current environment.
- Credential-pattern search: no token/secret-shaped values found in project Python/Markdown files.
- Project data directory contained only `.gitkeep` after test execution; local archives/databases are ignored by Git.

The GitHub Actions workflow is newly added and has not yet run on GitHub. Only Python 3.12.6 on this workstation was executed locally; Windows/Ubuntu and Python 3.10 CI matrix results remain pending. These tests are offline and do not validate broker authentication, live feed freshness, exchange-data permissions, physical-device rendering or sustained particle frame rate.

## Dependency release gate

The installed FYERS SDK is `fyers-apiv3 3.3.0`, whose package metadata pins `aiohttp==3.9.3`, `requests==2.31.0` and `setuptools==68.0.0`. The published GitHub advisories identify affected ranges that include those pinned versions: [aiohttp GHSA-5m98-qgg9-wh84](https://github.com/advisories/GHSA-5m98-qgg9-wh84), [Requests GHSA-9wx4-h78v-vm56](https://github.com/advisories/GHSA-9wx4-h78v-vm56), and [setuptools GHSA-cx63-2mw6-8hw5](https://github.com/advisories/GHSA-cx63-2mw6-8hw5). A full `pip-audit` was not run because it is not installed in the local environment. Do not describe this build as security-cleared or publish it publicly until the SDK dependency issue is resolved or risk-reviewed and documented.

## Publication blockers / owner decisions

- Confirm source and asset ownership and broker/exchange-data storage and redistribution terms.
- MIT license added at the user's direction; confirm that source/assets are owned or publishable under it.
- Create a private repository first, inspect its contents, and get the new GitHub CI run green.
- Resolve/review the FYERS SDK's pinned transitive dependency versions before public distribution.
- Validate real broker sessions and device/browser behavior with authorized accounts and devices.

No GitHub repository or remote was created, and nothing was pushed.
