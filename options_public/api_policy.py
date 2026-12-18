"""Conservative application budgets, not broker entitlement claims."""
from pathlib import Path
import time,datetime as dt,sqlite3,threading
from collections import deque
from .universe import IST
# second/minute/day budget, refresh seconds, socket cap (implemented)
PROFILES={
 'fyers':{'standard':(4,40,4000,15,80),'prime':(8,400,400000,5,1000),'eco':(2,20,2500,30,50)},
 'dhan':{'data':(1,30,3000,30,0)},
 'upstox':{'standard':(2,60,4000,20,0),'plus':(2,60,4000,20,0)},
 'angel':{'smartapi':(1,30,3000,45,0)},
 'zerodha':{'connect':(1,30,3000,30,0)},
 'groww':{'data':(2,60,3000,30,0)}
}
DEFAULT={k:next(iter(v)) for k,v in PROFILES.items()}
GUIDES={
 'fyers':{'name':'FYERS','url':'https://myapi.fyers.in/','fields':['app_id'],'note':'Create an API app, authorize with FYERS and generate an access token. Standard is default; choose Prime only with active subscription. Data socket supported; TBT not used.'},
 'dhan':{'name':'Dhan','url':'https://dhanhq.co/docs/v2/','fields':['client_id','master_file'],'note':'Activate market-data entitlement, generate access token in Dhan API dashboard, enter client ID. For stocks, provide official equity CSV path or underlying_ids mapping. Trading-only access is insufficient.'},
 'upstox':{'name':'Upstox','url':'https://upstox.com/developer/api-documentation/','fields':['master_file'],'note':'Create an app and complete official OAuth token flow. Supply official NSE instrument JSON/JSON.gz path or underlying_ids mapping for stocks. Plus does not enable streaming in this preview.'},
 'angel':{'name':'Angel One','url':'https://smartapi.angelone.in/','fields':['api_key','public_ip','mac_address','master_file'],'note':'Create SmartAPI app, complete official login and obtain JWT access token. Download official scrip master JSON. Enter actual IP and MAC required by broker. Never enter PIN or TOTP secret here.'},
 'zerodha':{'name':'Zerodha','url':'https://kite.trade/','fields':['api_key'],'note':'Paid Kite Connect market-data entitlement is required; Personal free API excludes market data. Create app, complete official login and exchange request token for access token outside this app.'},
 'groww':{'name':'Groww','url':'https://groww.in/trade-api/docs','fields':[],'note':'Activate eligible Trading API market-data access and generate access token through official portal. Optional expiries mapping if live expiry discovery fails.'}
}
class BudgetError(RuntimeError):pass
class Budget:
 def __init__(self,broker,profile=None,path=None,clock=time.time):
  self.broker=broker;self.profile=profile or DEFAULT[broker]
  self.limits=PROFILES[broker][self.profile];self.clock=clock;self.lock=threading.RLock();self.cooldown=0
  self.db=sqlite3.connect(str(Path(__file__).resolve().parent / "api_usage.sqlite3") if path is None else path,check_same_thread=False,timeout=10)
  self.db.execute('CREATE TABLE IF NOT EXISTS usage(broker TEXT, ts REAL)');self.db.execute('CREATE INDEX IF NOT EXISTS usage_idx ON usage(broker,ts)');self.db.commit()
 def reserve(self):
  with self.lock,self.db:
   now=self.clock();self.db.execute('BEGIN IMMEDIATE')
   self.db.execute('DELETE FROM usage WHERE ts<?',(now-172800,))
   counts=self.counts(now)
   if now<self.cooldown or any(n>=limit for n,limit in zip(counts,self.limits)):
    raise BudgetError('API budget reached; wait for quota reset')
   self.db.execute('INSERT INTO usage VALUES (?,?)',(self.broker,now))
 def counts(self,now=None):
  now=self.clock() if now is None else now
  start=dt.datetime.fromtimestamp(now,IST).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
  return [self.db.execute('SELECT COUNT(*) FROM usage WHERE broker=? AND ts>?',(self.broker,x)).fetchone()[0] for x in (now-1,now-60,start-0.000001)]
 def backoff(self,seconds=60):
  self.cooldown=max(self.cooldown,self.clock()+max(60,seconds))
 def status(self):
  with self.lock:
   counts=self.counts();a,b,c,r,cap=self.limits
   return dict(broker=self.broker,profile=self.profile,used=counts,limits=[a,b,c],refresh=r*(4 if counts[2]>=c*.9 else 2 if counts[2]>=c*.75 else 1),socket_cap=cap,cooldown=max(0,int(self.cooldown-self.clock())),feed='FYERS socket + snapshots' if cap else 'Snapshot only',scope='This installation only; other applications also consume broker quota.')
