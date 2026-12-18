# Security
## Scope
Local single-user read-only research software, not a multi-user or internet-facing service. The server binds exclusively to 127.0.0.1. Local processes are within the trust boundary.
## Protect your account
Use a fresh broker-issued access token. Never share your token, API secrets, screenshots containing credentials, PIN or OTP. Revoke exposed tokens using the broker portal. Disconnect or stop the process when finished. SDK logs are stored under the current user's OS state directory (OptionsMarketFlow/logs); treat them as confidential and do not attach them publicly. Never publish live market data without checking applicable permissions.
## Controls
Host/origin checks, CSRF token for connection changes, bounded JSON body/query fields, sanitized broker errors, per-response script CSP nonce, same-origin resources and no-store responses. Only supported read-only broker methods are allowed. Socket messages are reduced to required market fields. Inline CSS remains permitted for dynamic UI styling.
## Reporting
Use GitHub private vulnerability reporting if enabled by the repository owner. Otherwise ask the maintainer for a private channel. Do not post credentials or exploitation details in public issues. Include affected release, reproduction and sanitized details.
## Limitations
No independent penetration test, live broker validation or completed dependency vulnerability scan is claimed. The application is not a production hosting architecture. Keep Python and dependencies updated; CI advisory failures must be investigated before release.
