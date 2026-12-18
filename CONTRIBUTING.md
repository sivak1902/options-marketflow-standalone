# Contributing

Thank you for helping improve Options MarketFlow.

## Before opening an issue

- Search existing issues and include the app version/commit, Python version, operating system, route and a minimal reproduction.
- Remove all broker credentials, account identifiers and private market data from logs and screenshots.
- For a suspected security vulnerability, follow [`SECURITY.md`](SECURITY.md) instead of filing a public issue.

## Change guidelines

- Keep broker interactions read-only; this project does not place live orders.
- Do not fabricate missing feed values. Clearly label derived values as estimates.
- Keep market archives, databases, credentials, SDK logs and other local runtime artifacts out of commits.
- Update the in-app documentation when behavior, controls, calculations or data limitations change.
- Add or update offline tests for changed behavior. Tests must not require broker credentials or issue real API requests.

## Validate locally

```bash
python -m pip install -r requirements.txt
python -m compileall -q run.py live_data_archive.py options_public tests
python -m unittest discover -s tests -v
```

CI runs the same offline checks on Windows and Ubuntu. State any live broker, visual-device or market-session checks that were not performed in the pull request.
