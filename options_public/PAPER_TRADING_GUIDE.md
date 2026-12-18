# Paper Trading & Research Terminal

## Installation
Apply the patch to the existing standalone Options MarketFlow GitHub project root.
Restart the app and open http://127.0.0.1:5010/paper or click Paper Trading in the navigation. No new dependencies.

## Accounts and saved data
- Simulation: independent synthetic option chain and persistent clock/seed. No broker connection required.
- Live broker quotes: uses the existing adapter, API budget and chain cache. No broker order placement.
- Both start with ₹100,000 virtual capital. Each account has its own balance, positions, saved trades, fees, slippage and equity.
- Change initial capital before the first trade, and configure the virtual fee and slippage at any time.
- Select Review in the journal to see the exact saved entry/exit prices, timestamps, quote/OI context, fees, result and notes. Search by contract, date, reason or note. Export CSV for offline analysis.

Data is saved in SQLite, outside the source tree:
- Windows: `%LOCALAPPDATA%\OneMarketPlanner\paper_trades.sqlite3`
- Linux/macOS: `$XDG_STATE_HOME/OneMarketPlanner/paper_trades.sqlite3` if set, otherwise `~/.local/state/OneMarketPlanner/paper_trades.sqlite3`

Close the application before copying the file for backup. To restore, close the application and place the copy back at the same path. This is a private local ledger for the OS user, not cloud sync or separate public accounts. Keep it out of GitHub. Changing browsers or restarting the application does not erase it. Switching modes displays the corresponding ledger.

## Order ticket
Choose an underlying, expiry and CE/PE contract. Buy or sell (short), specify whole quantity **units**, optional SL/target in option premium, and a thesis. The ticket estimates reserve and fill. A virtual market order validates available funds on the server. Open positions can be monitored or exited in full or partially, using a fresh matching chain. Live short collateral is an illustrative reserve, not actual broker/exchange margin: 20% of underlying spot × quantity plus premium × quantity. A short can lose more than its reserve.

The fill uses the available ask for a buy, bid for a sell, otherwise LTP, plus configured slippage. Fees are a flat virtual fee per fill, not a statutory tax or broker-specific charge model. The engine does not infer exchange lot size, verified exchange quote freshness, market depth or queue position. Verify units separately. It uses the application snapshot timestamp and weekday market-session indicator for live execution eligibility; exchange holidays and actual broker data delay must be checked separately.

## Monitoring and expiry
Only the currently selected underlying/expiry is monitored while the page is open and refresh is enabled. Stop/target rules evaluate each fresh snapshot; fills can gap past the trigger. Other contracts keep their last recorded mark. No background execution when the paper page is closed, hidden, disconnected, or paused. Live orders require an executable market-session quote. Expired live-data positions may be closed using Settle with an explicitly entered final premium (zero allowed) and source note; the journal clearly labels manual settlement. The input is not automatically verified.
The simulated clock advances on requests while the page is active, with bounded catch-up; at the end, close open simulated positions and choose New simulation session. This retains all trades and balances.

## Performance
Realized P&L is closed gross profit/loss less allocated entry and exit fees. Open P&L includes the remaining entry fee. Available cash, reserved virtual capital and equity are calculated separately. Win rate and profit factor are calculated from closed exits (partial exits count individually). Drawdown is the peak-to-trough loss from recorded equity samples, not continuous exchange MTM. Export CSV for more detailed analysis.

## Current scope
Virtual market orders, full and partial exit, snapshot SL/target, notes and journal, simple sampled equity analytics, separate live/sim accounts. Pending limit/stop entry orders, trailing stops, broker-calculated margin, exact statutory fee schedules, multi-instrument background execution and real order placement are not implemented.

## Validation
Run `python -m unittest discover -v` and `python release_check.py`. The included `browser_validation.py` covers virtual open/exit and journal reopening on desktop, tablet and phone when Chromium is installed. The build environment currently has no usable Chromium binary; real browser interaction and live authenticated broker sessions are not yet verified.

Integrated ledger: paper_trades.sqlite3; independent broker mode: paper_trades_alternate.sqlite3. Both are in the OneMarketPlanner state directory.
