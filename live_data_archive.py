"""Append-only CSV archive for live broker data (no retention/size pruning).

Each event stores both a backtest-friendly normalized row and the complete
source payload as JSON so fields added by a broker SDK are not discarded.
"""
from __future__ import annotations
import csv, json, os, threading
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE_DIR = Path(os.environ.get('OMP_LIVE_ARCHIVE_DIR', ROOT / 'data' / 'live_archive'))
_lock = threading.RLock()
_FIELDS = ('recorded_at_utc','recorded_at_local','module','event_type','symbol','underlying',
 'expiry','strike','option_type','resolution','open','high','low','close','ltp','volume',
 'open_interest','oi_change','bid','ask','bid_size','ask_size','iv','delta','gamma','theta',
 'vega','source','is_estimate','raw_json')

def _pick(obj, *names):
    for name in names:
        if name in obj and obj[name] is not None: return obj[name]
    return ''

def record(module: str, event_type: str, payload, *, source='broker', market_time=None,
           underlying=None, expiry=None, strike=None, option_type=None, resolution=None,
           normalized=None):
    """Append exactly one broker event/snapshot row; failures are surfaced to caller."""
    if not isinstance(payload, (dict, list, str, int, float, bool, type(None))):
        payload = repr(payload)
    raw = payload if isinstance(payload, dict) else {'payload': payload}
    n = dict(raw); n.update(normalized or {})
    now = datetime.now(timezone.utc)
    row = {k:'' for k in _FIELDS}
    row.update(recorded_at_utc=now.isoformat(timespec='milliseconds'),
      recorded_at_local=datetime.now().astimezone().isoformat(timespec='milliseconds'),
      module=module, event_type=event_type, symbol=_pick(n,'symbol','n','contract','name'),
      underlying=underlying or _pick(n,'underlying','underlying_symbol'), expiry=expiry or _pick(n,'expiry'),
      strike=strike if strike is not None else _pick(n,'strike','strike_price'),
      option_type=option_type or _pick(n,'option_type','side','type'), resolution=resolution or _pick(n,'resolution','tf'),
      open=_pick(n,'open','o'), high=_pick(n,'high','h'), low=_pick(n,'low','l'),
      close=_pick(n,'close','c'), ltp=_pick(n,'ltp','lp','last_price','price'),
      volume=_pick(n,'volume','vol_traded_today','v','totalTradedVolume'),
      open_interest=_pick(n,'open_interest','oi','openInterest'),
      oi_change=_pick(n,'oi_change','oich','change_oi'), bid=_pick(n,'bid','bid_price','bp'),
      ask=_pick(n,'ask','ask_price','sp'), bid_size=_pick(n,'bid_size','bid_qty','bq'),
      ask_size=_pick(n,'ask_size','ask_qty','sq'), iv=_pick(n,'iv','implied_volatility'),
      delta=_pick(n,'delta'), gamma=_pick(n,'gamma'), theta=_pick(n,'theta'), vega=_pick(n,'vega'),
      source=source, is_estimate=bool(n.get('is_estimate',False)),
      raw_json=json.dumps(payload, ensure_ascii=False, separators=(',',':'), default=str))
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    day=now.astimezone().strftime('%Y-%m-%d')
    # Separate writer processes avoid cross-process header/row interleaving.
    # Files remain ordinary append-only CSVs and can be concatenated by day.
    path=ARCHIVE_DIR / f'{module}_{day}_{os.getpid()}.csv'
    with _lock:
        new=not path.exists() or path.stat().st_size==0
        with path.open('a',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=_FIELDS,extrasaction='ignore')
            if new:w.writeheader()
            w.writerow(row);f.flush()
    return path

