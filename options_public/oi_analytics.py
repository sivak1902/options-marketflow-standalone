"""Demand-driven read-only OI workspace, served by the existing gateway."""
import math, re, sys, time, threading, collections, datetime as dt, http.client, json
from pathlib import Path
from urllib.parse import urlencode
ROOT=Path(__file__).resolve().parent
if str(ROOT/'apps') not in sys.path: sys.path.append(str(ROOT/'apps'))
from .universe import catalogue
from .universe import IST
from .oi_history import History, WINDOWS
from live_data_archive import record as archive_live

def num(x, nonnegative=False):
    if isinstance(x,bool): return None
    try:
        x=float(x)
        return x if math.isfinite(x) and (not nonnegative or x>=0) else None
    except (TypeError,ValueError,OverflowError): return None

def ratio(a,b): return a/b if a is not None and b is not None and b>0 else None
def buildup(p,o):
    if p is None or o is None:return 'Unavailable'
    if p==0 or o==0:return 'Neutral'
    return ('Long buildup' if p>0 else 'Short buildup') if o>0 else ('Short covering' if p>0 else 'Long unwinding')
def leg(e):
    out={k:num(e.get(v),k in ('oi','previous_oi','volume','ltp','bid','ask')) for k,v in {'oi':'oi','previous_oi':'prev_oi','change':'oich','change_pct':'oichp','ltp':'ltp','premium_change':'ltpch','premium_pct':'ltpchp','volume':'volume','bid':'bid','ask':'ask'}.items()}
    if out['change'] is None and out['oi'] is not None and out['previous_oi'] is not None:out['change']=out['oi']-out['previous_oi']
    if out['change_pct'] is None:
        p=ratio(out['change'],out['previous_oi']);out['change_pct']=100*p if p is not None else None
    g=e.get('greeks');g=g if isinstance(g,dict) else {}
    out.update({k:num(g.get(k,e.get(k)),k=='iv') for k in ('iv','delta','gamma','theta','vega')})
    out['symbol']=str(e.get('symbol',''));out['buildup']=buildup(out['premium_change'],out['change']);out['volume_oi']=ratio(out['volume'],out['oi'])
    return out

def normalise(raw,symbol,expiry,now):
    if not isinstance(raw,dict) or raw.get('s')!='ok':raise RuntimeError('Broker option chain unavailable ('+str(raw.get('code','unknown') if isinstance(raw,dict) else 'unknown')[:40]+')')
    b=raw.get('data');b=b if isinstance(b,dict) else {}; rows={};spot=None;future=None;spot_change=None;future_change=None
    expiries=[]
    for x in b.get('expiryData') or []:
        if isinstance(x,dict) and re.fullmatch(r'\d{9,11}',str(x.get('expiry',''))):expiries.append({'id':str(x['expiry']),'date':str(x.get('date',''))})
    expiries=sorted({x['id']:x for x in expiries}.values(),key=lambda x:int(x['id']))
    if expiry and expiries and expiry not in {x['id'] for x in expiries}:raise ValueError('Expiry no longer available')
    chosen=expiry or (expiries[0]['id'] if expiries else '')
    for e in b.get('optionsChain') or []:
        if not isinstance(e,dict):continue
        k=num(e.get('strike_price'));s=e.get('option_type')
        if e.get('symbol')==symbol and s not in ('CE','PE'):
            spot=num(e.get('ltp'),True);future=num(e.get('fp'),True);spot_change=num(e.get('ltpchp'));future_change=num(e.get('fpchp'))
        if s not in ('CE','PE') or k is None or k<=0:continue
        rows.setdefault(k,{'strike':k,'CE':None,'PE':None})[s]=leg(e)
    rows=sorted(rows.values(),key=lambda r:r['strike'])
    if not rows:raise RuntimeError('No option strikes returned by broker')
    def complete(side,key):
        vals=[(r[side] or {}).get(key) for r in rows]
        return sum(vals) if all(x is not None for x in vals) else None
    def leader(side,key,sign=1):
        candidates=[(r[side][key]*sign,r['strike']) for r in rows if r[side] and r[side].get(key) is not None and r[side][key]*sign>0]
        return max(candidates)[1] if candidates else None
    sums={s:{k:complete(s,k) for k in ('oi','change','volume')} for s in ('CE','PE')}
    a,c=num(b.get('callOi'),True),num(b.get('putOi'),True)
    aggregate=a is not None and c is not None
    if not aggregate:a,c=sums['CE']['oi'],sums['PE']['oi']
    pain=None
    if all(sums[s]['oi'] is not None for s in ('CE','PE')) and sums['CE']['oi']+sums['PE']['oi']>0:
        pain=min((sum(max(0,r['strike']-x['strike'])*x['CE']['oi']+max(0,x['strike']-r['strike'])*x['PE']['oi'] for x in rows),r['strike']) for r in rows)[1]
    atm=min(rows,key=lambda r:abs(r['strike']-spot))['strike'] if spot is not None and spot>0 else None
    vix=b.get('indiavixData') or {}
    return {'symbol':symbol,'expiry':chosen,'expiries':expiries,'spot':spot,'spot_change':spot_change,'future_price':future,'future_change':future_change,'vix':num(vix.get('ltp')) if isinstance(vix,dict) else None,'rows':rows,'atm':atm,'pcr':ratio(c,a),'pcr_basis':'Broker aggregate' if aggregate else 'Displayed strikes','call_oi':a,'put_oi':c,'volume_pcr':ratio(sums['PE']['volume'],sums['CE']['volume']),'sums':sums,'pain':pain,'leaders':{s:{'wall':leader(s,'oi'),'addition':leader(s,'change'),'unwinding':leader(s,'change',-1)} for s in ('CE','PE')},'received_at':now.isoformat()}

class Workspace:
    def __init__(self,engine,backends,control=None,clock=None,history_path=None):
        self.engine=engine;self.backends=backends;self.control=control;self.clock=clock or (lambda:dt.datetime.now(IST));self.lock=threading.Lock();self.history=collections.OrderedDict();self.contracts=collections.OrderedDict();self.recorded=History(history_path if history_path is not None else (':memory:' if clock else ROOT/'oi_observations.sqlite3'))
    def futures(self,symbol):
        if 'marketflow' not in self.backends or (self.control and not self.control.allowed('marketflow')):return None
        conn=http.client.HTTPConnection('127.0.0.1',self.backends['marketflow'],timeout=2)
        try:
            conn.request('GET','/api/oi-future?'+urlencode({'symbol':symbol}));r=conn.getresponse()
            if r.status==200:return json.loads(r.read()).get('future')
        except (OSError,ValueError,http.client.HTTPException):pass
        finally:conn.close()
        return None
    def require_enabled(self):
        if self.control and not self.control.allowed('oi'):
            raise RuntimeError('OI Analytics is disabled')
    def chain(self,symbol,expiry,strikes):
        self.require_enabled()
        cat=catalogue();allowed={x['symbol'] for x in cat['indices']+cat['fno_stocks']}
        if symbol not in allowed:raise ValueError('Select an instrument from the shared F&O catalogue')
        if expiry and not re.fullmatch(r'\d{9,11}',expiry):raise ValueError('Invalid expiry')
        if not 1<=strikes<=50:raise ValueError('Select 1–50 strikes per side')
        if self.engine is None:raise RuntimeError('Central API engine unavailable')
        self.require_enabled()
        raw=self.engine.call('optionchain',kwargs={'data':{'symbol':symbol,'strikecount':strikes,'timestamp':expiry,'greeks':'1'}},workspace='oi')
        self.require_enabled()
        now=self.clock();data=normalise(raw,symbol,expiry,now);data['future']=self.futures(symbol)
        # Observations only, not reconstructed historical OI. Keep aggregate series only so ATM range movement cannot distort it.
        active=now.weekday()<5 and dt.time(9,15)<=now.time()<dt.time(15,30)
        data['session_window']=active
        if active:
            # Keep the exact broker response as well as normalized per-leg rows
            # suitable for replay/backtest. CSV is append-only and has no expiry.
            try:
                archive_live('options_marketflow','option_chain_snapshot',raw,source='FYERS optionchain',underlying=symbol,expiry=data.get('expiry'))
                for row in data.get('rows',[]):
                    for side in ('CE','PE'):
                        leg=row.get(side)
                        if not leg: continue
                        archive_live('options_marketflow','option_contract_snapshot',leg,source='FYERS optionchain',underlying=symbol,expiry=data.get('expiry'),strike=row.get('strike'),option_type=side,normalized={'symbol':leg.get('symbol'),'ltp':leg.get('ltp'),'volume':leg.get('volume'),'open_interest':leg.get('oi'),'oi_change':leg.get('change'),'bid':leg.get('bid'),'ask':leg.get('ask'),'iv':leg.get('iv'),'delta':leg.get('delta'),'gamma':leg.get('gamma'),'theta':leg.get('theta'),'vega':leg.get('vega'),'premium_pct':leg.get('premium_pct'),'volume_oi':leg.get('volume_oi')})
            except Exception as exc:
                # Archive I/O errors must not take down the live chain endpoint.
                print(f'OMP live archive write failed (Options MarketFlow): {exc}',file=sys.stderr)
        with self.lock:
            for row in data['rows']:
                for side in ('CE','PE'):
                    legdata=row[side]
                    if legdata and legdata['symbol']:
                        self.contracts[legdata['symbol']]=(symbol,data['expiry'])
                        self.contracts.move_to_end(legdata['symbol'])
            while len(self.contracts)>2048:self.contracts.popitem(last=False)
        self.require_enabled()
        self.recorded.record(data,strikes,now)
        key=(symbol,data['expiry'],now.date().isoformat())
        with self.lock:
            if key not in self.history:self.history[key]=collections.deque(maxlen=400)
            q=self.history[key];self.history.move_to_end(key)
            if active and data['expiry'] and data['pcr_basis']=='Broker aggregate' and data['pcr'] is not None and (not q or now.timestamp()-q[-1]['ts']>=60):
                q.append({'ts':now.timestamp(),'time':now.strftime('%H:%M'),'ce':data['call_oi'],'pe':data['put_oi'],'pcr':data['pcr']})
            data['history']=list(q)
            while len(self.history)>100:self.history.popitem(last=False)
        return data

    def contract_chart(self,contract,symbol,expiry,resolution):
        self.require_enabled()
        if resolution not in ('1','5','15','60','D'):raise ValueError('Invalid chart timeframe')
        with self.lock: identity=self.contracts.get(contract)
        if identity!=(symbol,expiry):raise ValueError('Select a contract from the current option chain')
        if self.engine is None:raise RuntimeError('Central API engine unavailable')
        now=self.clock(); days={'1':2,'5':5,'15':10,'60':30,'D':90}[resolution]
        raw=self.engine.call('history',kwargs={'data':{'symbol':contract,'resolution':resolution,'date_format':'1','range_from':str((now-dt.timedelta(days=days)).date()),'range_to':str(now.date()),'cont_flag':'0'}},workspace='oi')
        if not isinstance(raw,dict) or raw.get('s')!='ok':raise RuntimeError('Broker contract candle history unavailable')
        rows={}
        for r in raw.get('candles') or []:
            if not isinstance(r,(list,tuple)) or len(r)<6:continue
            v=[num(x,True) for x in r[:6]]
            if any(x is None for x in v) or v[0]>now.timestamp() or v[2]<max(v[1],v[3],v[4]) or v[3]>min(v[1],v[4]):continue
            rows[v[0]]=v
        return {'contract':contract,'resolution':resolution,'candles':[rows[k] for k in sorted(rows)][-300:]}
    def replay(self,symbol,expiry,strikes,window):
        self.require_enabled()
        cat=catalogue();allowed={x['symbol'] for x in cat['indices']+cat['fno_stocks']}
        if symbol not in allowed or not re.fullmatch(r'\d{9,11}',expiry) or not 1<=strikes<=50 or window not in WINDOWS:raise ValueError('Invalid replay selection')
        return self.recorded.read(symbol,expiry,strikes,window,self.clock())

