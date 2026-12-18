# Options MarketFlow

Standalone, local-first options-flow dashboard extracted from One Market Planner. It runs independently of the planner gateway and other dashboard pages.

## Features

- HOFCE option-flow terminal: option-order-flow paths and particles, contract ladder, spot/ATM metrics, open-interest intelligence, replay, market direction, pressure and contract monitoring.
- Broker adapters for FYERS, Dhan, Upstox, Groww, Zerodha and Angel One. Available endpoints and fields depend on each broker's API access, subscription and supported SDK/API.
- Selected-contract detail, broker candle chart, volume/flow observations, estimated buy/sell/unclassified activity and buildup classification.
- Abnormal-volume alerts; editable volume-multiple fire threshold; fire, swallow and preview animations; particle style and H0/H6 classification controls.
- Responsive dashboard and Live Simulation, light/dark themes, per-page settings, Paper Trading and in-app documentation.
- Local CSV market archive and SQLite OI replay/paper ledgers. Read-only broker market data; no broker order placement.

## Live volume interpretation

Contract volume is the broker-reported cumulative volume when supplied; the app calculates observed increments between updates. It uses socket updates when available and falls back to option-chain snapshots otherwise. Buy/sell/unclassified flow is an estimate, not verified exchange aggressor volume: the live-socket heuristic compares the reported trade price with available bid/ask quotes, or with the previous price when quotes are unavailable. Snapshot-only increments remain unclassified unless the source provides a side. Update frequency and available fields depend on the broker feed.

## Screenshots

### In-app documentation

![Options MarketFlow documentation guide](documentation-guide.webp)

### Paper trading

![Options MarketFlow paper trading screen](paper-trading.webp)

### Live simulation

![Options MarketFlow live simulation screen](live-simulation.webp)

## Broker testing disclaimer

The project has been tested using the FYERS API only. The other broker adapters are included in the code, but have not been validated end-to-end with live accounts. The automated test suite uses offline/mock checks and does not verify live broker connectivity, account entitlements, current API behavior, or data completeness. Treat other adapters as unverified and independently test them with an authorized account before relying on them.

## Requirements and launch

- Python 3.10 or newer.
- A supported broker account and authorized API access are required for live data. Demo mode and documentation work without connecting a broker.

Windows:

```powershell
python -m pip install -r requirements.txt
python run.py
```

Or run `start.bat`. Then open `http://127.0.0.1:5010` and enter credentials in **Settings**. The app binds to localhost by default. Do not expose it to a public network without authentication and a hardened deployment architecture.

macOS/Linux:

```bash
python3 -m pip install -r requirements.txt
python3 run.py
```

The default port is `5010`; set `OPTIONS_MARKETFLOW_PORT` to use another local port.

## Local data and credentials

- Append-only market archive: `data/live_archive/`
- OI replay observations: `data/oi_observations.sqlite3`
- Paper-trading ledger: `data/paper_trades.sqlite3` (created on use)
- Broker SDK logs: `%LOCALAPPDATA%/OptionsMarketFlow/logs/` on Windows; the OS state directory on other systems.

Archive files and databases are local runtime state, excluded from Git, and retained until manually removed. The CSV archive captures chain/contract snapshots; individual socket tick increments update live UI/pressure but are not individually archived. Unavailable broker fields remain unavailable; any estimates are identified in the UI.

### Broker API keys and access tokens

- API keys and access tokens are submitted from **Settings** to the local app's `/connect` endpoint when you connect a broker.
- Credentials are kept in the running server process's memory while connected. The app does not save them in project settings files or browser `localStorage`.
- After a successful connection, the access-token input is cleared in the page. Disconnecting clears the active in-memory connection; restarting the app also removes credentials from memory, so enter them again to reconnect.
- Browser `localStorage` is used for visual/UI preferences, not broker credentials.
- Broker SDK logs are stored separately at the path above. Review and redact logs before sharing; SDK log contents can depend on the broker SDK and should not be assumed to be free of sensitive information.

## Testing

Run the offline smoke suite:

```bash
python -m compileall -q run.py live_data_archive.py options_public tests
python -m unittest discover -s tests -v
```

GitHub Actions runs this suite on Windows and Ubuntu using Python 3.10 and 3.12. The checks exercise local routes and security headers only; they do not authenticate a broker or validate current market feeds, entitlements, data rights, sustained animation performance, or physical-device behavior.

## Documentation and policies

- In-app documentation: `/documentation`
- Paper-trading guide: `options_public/PAPER_TRADING_GUIDE.md`
- Broker setup: `options_public/PHASE_10_BROKER_GUIDE.md`
- Security policy: [`SECURITY.md`](SECURITY.md)
- License: [`LICENSE`](LICENSE)
- Release readiness gates: [`options_public/RELEASE_CHECKLIST.md`](options_public/RELEASE_CHECKLIST.md)

The project source is licensed under MIT. This license does not grant rights to broker/exchange data, third-party SDKs/assets, trademarks, or other materials with separate terms. Confirm you have permission to publish the included source and assets and review each broker/exchange agreement before distributing the repository publicly.

## Disclaimer

This is a market-data and research interface, not investment advice. Broker and exchange data may be delayed, incomplete or subject to separate licensing. Verify source, freshness and permissions independently before relying on or redistributing data.
