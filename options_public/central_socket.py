"""Shared FYERS SymbolUpdate connection with leased workspace subscriptions."""
from collections import deque
import threading,time,math
from .runtime_paths import sdk_log_path
class SocketHub:
 def __init__(self,app_id,token,limit,factory=None):
  self.token=app_id+':'+token.removeprefix(app_id+':');self.limit=limit;self.factory=factory;self.lock=threading.RLock();self.owners={};self.active=set();self.ws=None;self.ready=False;self.closed=False;self.message='Idle';self.retry=0;self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
 def desired(self):
  with self.lock:
   # One lease per workspace. Reserve CPR's one slot even when idle.
   now=time.monotonic();self.owners={k:v for k,v in self.owners.items() if now-v['seen']<15}
   cpr=[];market=[];options=[]
   for k,v in self.owners.items():
    (cpr if k=='cpr' else options if k=='options' else market).extend(v['symbols'])
   return list(dict.fromkeys(cpr[:1]+(market+options)[:max(0,self.limit-1)]))[:self.limit]
 def poll(self,owner,session,symbols):
  if owner not in ('marketflow','cpr','options') or not isinstance(session,str) or not isinstance(symbols,list) or len(symbols)>6000:raise ValueError('Invalid subscription')
  with self.lock:
   state=self.owners.get(owner)
   if not state or state['session']!=session:state={'session':session,'queue':deque(maxlen=20000),'symbols':[],'seen':0,'dropped':0};self.owners[owner]=state
   state['symbols']=list(dict.fromkeys(s for s in symbols if isinstance(s,str) and len(s)<100 and s.startswith(('NSE:','BSE:','MCX:'))));state['seen']=time.monotonic();events=list(state['queue']);state['queue'].clear();selected=set(self.desired());return {'events':events,'ready':self.ready,'message':self.message,'selected':[s for s in state['symbols'] if s in selected],'active':[s for s in state['symbols'] if s in self.active],'dropped':state['dropped']}
 def status(self):
  with self.lock:return {'connected':self.ready,'message':self.message,'subscribed':len(self.active),'limit':self.limit,'requested':sum(len(v['symbols']) for v in self.owners.values()),'dropped':sum(v['dropped'] for v in self.owners.values())}
 def on_message(self,msg):
  if isinstance(msg,list):
   for m in msg:self.on_message(m)
   return
  if not isinstance(msg,dict):return
  symbol=msg.get('symbol') or msg.get('n')
  if not isinstance(symbol,str) or len(symbol)>=100 or msg.get('ltp') is None:return
  clean={'symbol':symbol}
  # Preserve supported numeric quote/contract fields when the broker sends them. Missing fields stay absent.
  for key in ('ltp','vol_traded_today','bid_price','ask_price','oi','open_interest','iv','implied_volatility','delta','gamma','theta','vega','prev_close_price','prev_close'):
   try:
    value=float(msg[key])
    if math.isfinite(value):clean[key]=msg[key] if isinstance(msg[key],(int,float)) else value
   except (KeyError,TypeError,ValueError,OverflowError):pass
  if 'ltp' not in clean:return
  with self.lock:
   for v in self.owners.values():
    if symbol in v['symbols']:
     if len(v['queue'])==v['queue'].maxlen:v['dropped']+=1
     v['queue'].append(clean)
 def on_connect(self):
  with self.lock:self.ready=True;self.active.clear();self.message='Connected'
  self.ws.keep_running()
 def on_close(self,*args):
  with self.lock:self.ready=False;self.active.clear();self.message='Disconnected; SDK reconnecting'
 def on_error(self,*args):
  with self.lock:self.message='FYERS socket error; see logs/check entitlement'
 def connect(self):
  try:
   if self.factory is None:
    from fyers_apiv3.FyersWebsocket.data_ws import FyersDataSocket
    factory=FyersDataSocket
   else:factory=self.factory
   self.ws=factory(access_token=self.token,log_path=sdk_log_path(),litemode=False,write_to_file=False,reconnect=True,on_connect=self.on_connect,on_message=self.on_message,on_error=self.on_error,on_close=self.on_close)
   self.ws.connect()
  except Exception:
   with self.lock:self.ws=None;self.ready=False;self.retry=time.monotonic()+30;self.message='Socket startup failed; retry scheduled'
 def run(self):
  while not self.closed:
   target=set(self.desired())
   with self.lock:
    if target and not self.ws and time.monotonic()>=self.retry:
     self.retry=time.monotonic()+30;self.message='Connecting';threading.Thread(target=self.connect,daemon=True).start()
    ws=self.ws;ready=self.ready;remove=self.active-target;add=[s for s in self.desired() if s not in self.active]
   if ready and ws:
    try:
     if remove:
      ws.unsubscribe(symbols=sorted(remove),data_type='SymbolUpdate')
      with self.lock:self.active-=remove
     for i in range(0,len(add),50):
      chunk=add[i:i+50];ws.subscribe(symbols=chunk,data_type='SymbolUpdate')
      with self.lock:self.active.update(chunk)
    except Exception:self.on_error();time.sleep(2)
   time.sleep(.35)
 def close(self):
  self.closed=True
  if self.ws:
   try:self.ws.close_connection()
   except Exception:pass
