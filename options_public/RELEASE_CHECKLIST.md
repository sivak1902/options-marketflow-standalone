# GitHub release checklist

## Before creating a repository

- [ ] Confirm that you own or have permission to publish all project source, images, fonts, copied code and documentation.
- [ ] Review each broker API and exchange-data agreement for use, storage, redistribution and screenshot restrictions.
- [ ] Decide whether the repository should be private or public. Keep it private until ownership/data-rights review is complete.
- [x] Add the user-selected MIT license; verify source/asset ownership and third-party data rights separately.
- [ ] Review for credentials, account data, private market data, local databases, CSV archives, logs, browser state and personal files.
- [ ] Revoke any credential that appeared in prior screenshots or files.

## After creating the repository

- [ ] Push to a private repository first and inspect the uploaded tree and commit diff.
- [ ] Wait for the GitHub Actions CI run; fix all failures.
- [ ] Enable Dependabot alerts and secret scanning/push protection if available.
- [ ] Review dependency update/security alerts before each release.
- [ ] Validate authorized broker connections, reconnects, API limits, timestamps, data freshness and missing-field behavior during market hours.
- [ ] Test supported browsers and actual mobile/tablet/desktop devices; measure sustained animation performance.
- [ ] Only change repository visibility after all above gates and permissions are reviewed.

## Initial Git commands

Run these from the project root after creating an empty private repository. Inspect `git status` before committing; do not blindly add ignored/unreviewed files.

```bash
git init
git add .
git status --short
git diff --cached --stat
git diff --cached
git commit -m "Prepare standalone Options MarketFlow"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

No remote repository was created and no content was pushed as part of this preparation.
