# Phase 10 — Broker-specific onboarding and API usage
## Start
Install Python 3.10+, open this folder in CMD, run python -m pip install -r requirements.txt then python app.py. Open http://127.0.0.1:5010. Settings > select broker > plan > access token > additional configuration JSON > Test & connect. No live orders. Do not expose localhost via public tunnels.
The broker-specific setup guidance appears in Settings, with official portal links. Create and authorize your own app and obtain a valid token using the broker's own documented workflow; the preview does not perform OAuth or store password/PIN/TOTP secrets. Never share tokens in GitHub, screenshots, tickets or chat. Tokens are memory-only.

## FYERS
1. Open https://myapi.fyers.in/, create API app, register the redirect URL required by the official auth flow.
2. Authorize using FYERS; exchange auth code for access token using official SDK workflow. Use actual client ID including suffix as issued.
3. Settings: FYERS > standard (default), prime only if subscribed, or eco. Token field: access token. JSON: {"app_id":"YOUR_APP_ID"}
4. Connect; choose an underlying. Socket volume updates are available when connected; snapshots fallback. FYERS full data socket is not true exchange aggressor-side volume.
Official Standard limits 5/sec, 50/min, 5000/day, 100 socket symbols; Prime 10/sec, 500/min, 500000/day, 5000 symbols. Effective October 16, 2026.
Application budgets deliberately below these limits. The cap applies across broker account connections; reserve capacity for other apps. Prime is self-declared, not automatically verified.

## Dhan
1. Open Dhan API dashboard and activate market data entitlement (not merely trading API).
2. Generate a valid access token; copy client ID. For stock options obtain official instrument master CSV.
3. JSON: {"client_id":"YOUR_CLIENT_ID","master_file":"C:/path/to/instruments.csv"} or use underlying_ids with actual equity IDs.
4. Stock mapping uses master columns SEM_TRADING_SYMBOL and SEM_SMST_SECURITY_ID; if master format differs provide explicit mapping. Native option chain; snapshot-only. Dhan chain throttling also retains 3 second spacing.
Official data API 5/sec, quote API 1/sec; application budget is more conservative.

## Upstox
1. Create API app in developer portal https://upstox.com/developer/api-documentation/ and register redirect URI. Complete OAuth code/token exchange through official workflow.
2. Download NSE instrument JSON/JSON.gz. JSON: {"master_file":"C:/path/to/NSE.json.gz"} or explicit underlying_ids mapping using NSE_EQ instrument keys.
3. Select standard or plus only if subscribed; both use conservative identical preview budgets. Native chain and snapshot updates. Streaming and Plus-only expired instruments not implemented.

## Angel One
1. Open https://smartapi.angelone.in/ and create SmartAPI app. Complete broker login using official SDK; obtain JWT access token.
2. Download official scrip master JSON. Obtain actual broker-required IP and MAC values.
3. JSON: {"api_key":"YOUR_KEY","public_ip":"YOUR_IP","mac_address":"YOUR_MAC","master_file":"C:/path/to/OpenAPIScripMaster.json"}
4. Quote-based chain assembled from master; current OI available when returned, previous OI missing unless sourced. SmartAPI FAQ describes free access; verify account entitlement.
5. Snapshot-only. No PIN/TOTP entered in this application.

## Zerodha
1. Open https://kite.trade/ and select paid Kite Connect market-data app, not free Personal. Free Personal does not provide live/historical data.
2. Create app, register redirect URL; login and exchange request token with official SDK outside app.
3. JSON: {"api_key":"YOUR_API_KEY"}; access token field. Instrument CSV is requested automatically. Chain assembled from quotes; previous OI missing. Snapshot-only.

## Groww
1. Open https://groww.in/trade-api/docs and activate eligible Trading API access. Generate token through official portal.
2. JSON: {} unless expiry discovery fails, then provide {"expiries":{"NIFTY":["ACTUAL-YYYY-MM-DD"]}} with real active dates.
3. Native chain; snapshot-only; missing previous OI and previous close are not fabricated. Live data quote group documented 10/sec and 300/min; do not assume those are identical limits for all endpoints.

## Application budgets (per installation, not entitlement)
Broker / profile | requests/sec | requests/min | requests/IST day | refresh | socket budget
FYERS standard | 4 | 40 | 4000 | 15s | 80
FYERS prime | 8 | 400 | 400000 | 5s | 1000 (current UI subscribes max 120)
FYERS eco | 2 | 20 | 2500 | 30s | 50
Dhan data | 1 | 30 | 3000 | 30s | 0
Upstox standard/plus | 2 | 60 | 4000 | 20s | 0
Angel smartapi | 1 | 30 | 3000 | 45s | 0
Zerodha connect | 1 | 30 | 3000 | 30s | 0
Groww data | 2 | 60 | 3000 | 30s | 0
Every actual adapter HTTP attempt or FYERS SDK call is counted before dispatch. Local database persists counts across restarts, conservatively shared by broker across local accounts, not credentials. Other apps are not counted. No bypass of account-level limits. Local quota refresh slows at 75% and 90%; local budget denies new calls once exhausted. HTTP 429/403 and FYERS SDK -429 pause requests; cooldown in memory only. Cache successful chain and chart responses; manual refresh also respects cache. Auto refresh pauses outside weekday 09:15–15:30 IST; holiday calendar not integrated. One initial/manual request outside hours is allowed. UI shows daily usage and refresh; /api/usage provides local second/minute/day counters. No global account quota discovery. Rate limits can change; verify official docs.
## Validation boundaries
**Broker testing scope:** FYERS is the only API reported as tested for this project. Dhan, Upstox, Angel One, Zerodha and Groww adapters have not been verified end-to-end against live accounts.

The automated validation in this repository uses mocked normalization and deterministic full-session quota tests; it does not verify live broker connectivity, subscription entitlements, current API behavior, or data completeness. No browser visual or real-load test is included. Non-FYERS WebSockets, futures reference, robust automatic token renewal, broker-wide plan discovery, full capability negotiation and exchange holiday calendar remain pending. On-demand stock universe remains 52 underlyings. Do not treat the adapters as production-validated.
## Official references
https://support.fyers.in/portal/en/kb/articles/what-are-the-fyers-api-rate-limits-for-standard-and-prime-plans
https://dhan.co/support/platforms/dhanhq-api/what-are-the-api-rate-limits-for-dhan/
https://upstox.com/developer/api-documentation/rate-limiting/
https://smartapi.angelone.in/docs/MarketData
https://smartapi.angelone.in/faq
https://zerodha.com/products/api
https://groww.in/trade-api/docs/python-sdk
