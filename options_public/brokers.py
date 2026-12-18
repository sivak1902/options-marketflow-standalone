"""Read-only adapters. No order endpoints. Missing data remains null."""
from .runtime_paths import sdk_log_path
import datetime as dt, csv, io, time, math
from urllib.parse import quote
import json, urllib.request, urllib.error
from urllib.parse import urlencode
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
from .universe import IST,ticker
from .api_policy import Budget
from .oi_analytics import num
def epoch(d):
    return str(int(dt.datetime.combine(dt.date.fromisoformat(d),dt.time(),IST).timestamp()))
def dates(ids):
    return [{'expiry':epoch(d),'date':d} for d in sorted(set(ids))]
def select(ds, expiry):
    rows=dates(ds)
    if not rows: raise RuntimeError('No available expiries for underlying')
    result=next((r for r in rows if r['expiry']==expiry),None) if expiry else rows[0]
    if result is None: raise ValueError('Expiry no longer available')
    return rows,result['date']
def leg(k,s,id,ltp=None,oi=None,vol=None,close=None,prev=None,bid=None,ask=None,greeks=None,change=None,pct=None):
    ltp,close=num(ltp),num(close)
    if change is None and ltp is not None and close is not None: change=ltp-close
    if pct is None and change is not None and close and close>0:pct=100*change/close
    return dict(strike_price=k,option_type=s,symbol=str(id),ltp=ltp,oi=oi,volume=vol,prev_oi=prev,bid=bid,ask=ask,greeks=greeks or {},ltpch=change,ltpchp=pct)
def pack(symbol,spot,ex,legs, strikes,spot_change=None):
    if not legs:raise RuntimeError('No contracts returned')
    ks=sorted(set(float(x['strike_price']) for x in legs));spot=num(spot)
    if spot is None or spot<=0:raise RuntimeError('Underlying quote unavailable')
    i=min(range(len(ks)),key=lambda i:abs(ks[i]-spot)); wanted=set(ks[max(0,i-strikes):i+strikes+1])
    return {'s':'ok','data':{'expiryData':ex,'optionsChain':[{'symbol':symbol,'ltp':spot,'ltpchp':spot_change}]+[x for x in legs if float(x['strike_price']) in wanted]}}
def candles(rows):
    out=[]
    for r in rows:
        t=r[0]
        if isinstance(t,str): 
            try:t=float(t)
            except ValueError:
                stamp=dt.datetime.fromisoformat(t);t=(stamp if stamp.tzinfo else stamp.replace(tzinfo=IST)).timestamp()
        out.append([t,*r[1:6]])
    return {'s':'ok','candles':out}
class Broker:
    def __init__(self,config):
        self.config=config;self.session=urllib.request.build_opener(NoRedirect());self.last=0;self.cache={};self.budget=None;self.response_cache={}
    def req(self,path,params=None,body=None,raw=False,headers=None):
        delay=getattr(self,'min_interval',1.0)-(time.monotonic()-self.last)
        if delay>0:time.sleep(delay)
        if self.budget:self.budget.reserve()
        try:
            url=self.base+path+('?' + urlencode(params) if params else '')
            h=dict(headers or self.headers)
            if body is not None:h['Content-Type']='application/json'
            req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,headers=h)
            with self.session.open(req,timeout=20) as r:
                payload=r.read(32*1024*1024+1)
                if len(payload)>32*1024*1024:raise RuntimeError('Broker response too large')
                return payload.decode() if raw else json.loads(payload)
        except urllib.error.HTTPError as e:
            if self.budget and e.code in (429,403):
                try:wait=float(e.headers.get('Retry-After','60'))
                except (ValueError,TypeError):wait=60
                self.budget.backoff(wait)
            raise RuntimeError('Broker HTTP '+str(e.code)) from None
        except (OSError,ValueError):raise RuntimeError('Broker connection failed') from None
        finally:self.last=time.monotonic()
    def call(self,name,kwargs,workspace=None):
        if name not in ('optionchain','history'):raise ValueError('Unsupported read-only endpoint')
        d=kwargs['data']
        return self.chain(d['symbol'],d['timestamp'],d['strikecount']) if name=='optionchain' else self.history(d)
class Fyers(Broker):
    def __init__(self,c):
        super().__init__(c)
        from fyers_apiv3 import fyersModel
        self.sdk=fyersModel.FyersModel(client_id=c['app_id'],token=c['token'],is_async=False,log_path=sdk_log_path())
    def call(self,name,kwargs,workspace=None):
        if name not in ('optionchain','history'):raise ValueError('Unsupported read-only endpoint')
        if self.budget:self.budget.reserve()
        result=getattr(self.sdk,name)(**kwargs)
        if self.budget and isinstance(result,dict) and str(result.get('code')) in ('-429','429'):self.budget.backoff()
        return result
class Dhan(Broker):
    base='https://api.dhan.co/v2'
    def __init__(self,c):
        super().__init__(c);self.headers={'access-token':c['token'],'client-id':c['client_id']}
    def chain(self,symbol,expiry,n):
        t=ticker(symbol); sid={'NIFTY':13,'BANKNIFTY':25}.get(t) or self.config.get('underlying_ids',{}).get(t)
        if not sid:
            if 'equity_ids' not in self.cache:
                path=self.config.get('master_file')
                if path:
                    with open(path,encoding='utf-8-sig') as f:
                        self.cache['equity_ids']={r.get('SEM_TRADING_SYMBOL'):r.get('SEM_SMST_SECURITY_ID') for r in csv.DictReader(f) if r.get('SEM_EXM_EXCH_ID')=='NSE' and r.get('SEM_INSTRUMENT_NAME')=='EQUITY'}
                else:self.cache['equity_ids']={}
            sid=self.cache['equity_ids'].get(t)
        if not sid:raise RuntimeError('Configure Dhan equity security ID for '+t)
        p={'UnderlyingScrip':int(sid),'UnderlyingSeg':'IDX_I' if symbol.endswith('-INDEX') else 'NSE_EQ'}
        ex=self.req('/optionchain/expirylist',body=p)['data']; ex,date=select(ex,expiry)
        # Dhan option-chain throttle: one request per 3 seconds.
        wait=3-(time.monotonic()-self.cache.get('chain_time',0))
        if wait>0:time.sleep(wait)
        self.cache['chain_time']=time.monotonic()
        d=self.req('/optionchain',body={**p,'Expiry':date})['data'];ls=[]
        for k,row in d['oc'].items():
            for side in ('CE','PE'):
                x=row.get(side.lower())
                if x and x.get('security_id'):
                    ls.append(leg(k,side,x['security_id'],x.get('last_price'),x.get('oi'),x.get('volume'),x.get('previous_close_price'),x.get('previous_oi'),x.get('top_bid_price'),x.get('top_ask_price'),{**(x.get('greeks') or {}),'iv':x.get('implied_volatility')}))
        for l in ls:self.cache[l['symbol']]=symbol.endswith('-INDEX')
        return pack(symbol,d.get('last_price'),ex,ls,n)
    def history(self,d):
        p={'securityId':d['symbol'],'exchangeSegment':'NSE_FNO','instrument':'OPTIDX' if self.cache.get(d['symbol'],True) else 'OPTSTK','fromDate':d['range_from'],'toDate':d['range_to']}
        if d['resolution']!='D':p['interval']=int(d['resolution'])
        else:p['expiryCode']=0;p['oi']=False
        x=self.req('/charts/historical' if d['resolution']=='D' else '/charts/intraday',body=p)
        return candles(zip(*(x[k] for k in ('timestamp','open','high','low','close','volume'))))
class Upstox(Broker):
    base='https://api.upstox.com'
    def __init__(self,c):
        super().__init__(c);self.headers={'Authorization':'Bearer '+c['token'],'Accept':'application/json'}
    def chain(self,symbol,expiry,n):
        t=ticker(symbol); key={'NIFTY':'NSE_INDEX|Nifty 50','BANKNIFTY':'NSE_INDEX|Nifty Bank'}.get(t) or self.config.get('underlying_ids',{}).get(t)
        if not key:
            if 'equity_ids' not in self.cache:
                path=self.config.get('master_file')
                if path:
                    import gzip
                    opener=gzip.open if path.endswith('.gz') else open
                    with opener(path,'rt',encoding='utf-8') as f:self.cache['equity_ids']={x['trading_symbol']:x['instrument_key'] for x in json.load(f) if x.get('segment')=='NSE_EQ'}
                else:self.cache['equity_ids']={}
            key=self.cache['equity_ids'].get(t)
        if not key:raise RuntimeError('Configure Upstox equity instrument key for '+t)
        ex,date=select([x['expiry'] for x in self.req('/v2/option/contract',{'instrument_key':key})['data']],expiry)
        rows=self.req('/v2/option/chain',{'instrument_key':key,'expiry_date':date})['data']; ls=[]
        for r in rows:
            for side,k in [('CE','call_options'),('PE','put_options')]:
                x=r.get(k) or {}; m=x.get('market_data') or {}
                if x.get('instrument_key'):ls.append(leg(r['strike_price'],side,x['instrument_key'],m.get('ltp'),m.get('oi'),m.get('volume'),m.get('close_price'),m.get('prev_oi'),m.get('bid_price'),m.get('ask_price'),x.get('option_greeks')))
        return pack(symbol,rows[0]['underlying_spot_price'],ex,ls,n)
    def history(self,d):
        tf=d['resolution']; unit,interval=('days','1') if tf=='D' else ('minutes',tf)
        path='/v3/historical-candle/'+quote(d['symbol'],safe='')+'/'+unit+'/'+interval
        return candles(self.req(path+'/'+d['range_to']+'/'+d['range_from'])['data']['candles'])
class Groww(Broker):
    base='https://api.groww.in'
    def __init__(self,c):
        super().__init__(c);self.headers={'Authorization':'Bearer '+c['token'],'X-API-VERSION':'1.0','Accept':'application/json'}
    def chain(self,symbol,expiry,n):
        t=ticker(symbol); ds=self.config.get('expiries',{}).get(t,[])
        if not ds:ds=[d for d in self.req('/v1/historical/expiries',{'exchange':'NSE','underlying_symbol':t})['payload']['expiries'] if d>=dt.datetime.now(IST).date().isoformat()]
        ex,date=select(ds,expiry)
        d=self.req('/v1/option-chain/exchange/NSE/underlying/'+quote(t,safe=''),{'expiry_date':date})['payload'];ls=[]
        for k,row in d['strikes'].items():
            for s in ('CE','PE'):
                x=row.get(s)
                if x:
                    identity=x['trading_symbol'];self.cache[identity]='NSE-'+t+'-'+dt.date.fromisoformat(date).strftime('%d%b%y')+'-'+format(float(k),'g')+'-'+s
                    ls.append(leg(k,s,identity,x.get('ltp'),x.get('open_interest'),x.get('volume'),greeks=x.get('greeks')))
        return pack(symbol,d['underlying_ltp'],ex,ls,n)
    def history(self,d):
        tf={'D':'1day','60':'1hour'}.get(d['resolution'],d['resolution']+'minute')
        return candles(self.req('/v1/historical/candles',{'exchange':'NSE','segment':'FNO','groww_symbol':self.cache[d['symbol']],'start_time':d['range_from']+' 09:15:00','end_time':d['range_to']+' 15:30:00','candle_interval':tf})['payload']['candles'])
class Zerodha(Broker):
    base='https://api.kite.trade'
    def __init__(self,c):
        super().__init__(c);self.headers={'X-Kite-Version':'3','Authorization':'token '+c['api_key']+':'+c['token']}
    def chain(self,symbol,expiry,n):
        t=ticker(symbol)
        if 'master' not in self.cache:self.cache['master']=list(csv.DictReader(io.StringIO(self.req('/instruments/NFO',raw=True))))
        rows=[x for x in self.cache['master'] if x['name']==t and x['instrument_type'] in ('CE','PE')]
        ex,date=select([x['expiry'] for x in rows if x['expiry']>=dt.datetime.now(IST).date().isoformat()],expiry)
        rows=[x for x in rows if x['expiry']==date]
        spotkey='NSE:'+{'NIFTY':'NIFTY 50','BANKNIFTY':'NIFTY BANK'}.get(t,t)
        spot=self.req('/quote',[('i',spotkey)])['data'][spotkey]['last_price']
        ks=sorted(set(float(x['strike']) for x in rows));i=min(range(len(ks)),key=lambda i:abs(ks[i]-spot));wanted=set(ks[max(0,i-n):i+n+1])
        rows=[x for x in rows if float(x['strike']) in wanted];ls=[]
        q=self.req('/quote',[('i','NFO:'+x['tradingsymbol']) for x in rows])['data']
        for x in rows:
            key='NFO:'+x['tradingsymbol'];m=q.get(key)
            if not m:continue
            self.cache[key]=x['instrument_token'];depth=m.get('depth',{})
            ls.append(leg(x['strike'],x['instrument_type'],key,m.get('last_price'),m.get('oi'),m.get('volume'),m.get('ohlc',{}).get('close'),bid=(depth.get('buy') or [{}])[0].get('price'),ask=(depth.get('sell') or [{}])[0].get('price')))
        return pack(symbol,spot,ex,ls,n)
    def history(self,d):
        tf={'1':'minute','D':'day'}.get(d['resolution'],d['resolution']+'minute')
        return candles(self.req('/instruments/historical/'+self.cache[d['symbol']]+'/'+tf,{'from':d['range_from']+' 09:15:00','to':d['range_to']+' 15:30:00'})['data']['candles'])
class Angel(Broker):
    base='https://apiconnect.angelone.in'
    def __init__(self,c):
        super().__init__(c);self.headers={'Authorization':'Bearer '+c['token'],'X-PrivateKey':c['api_key'],'X-UserType':'USER','X-SourceID':'WEB','X-ClientLocalIP':c.get('local_ip','127.0.0.1'),'X-ClientPublicIP':c['public_ip'],'X-MACAddress':c['mac_address']}
    def chain(self,symbol,expiry,n):
        t=ticker(symbol)
        if 'master' not in self.cache:
            import json
            from pathlib import Path
            self.cache['master']=json.loads(Path(self.config['master_file']).read_text())
        rows=[x for x in self.cache['master'] if x['name']==t and x['exch_seg']=='NFO' and x['instrumenttype'] in ('OPTIDX','OPTSTK')]
        for x in rows:x['_date']=dt.datetime.strptime(x['expiry'],'%d%b%Y').date().isoformat()
        ex,date=select([x['_date'] for x in rows if x['_date']>=dt.datetime.now(IST).date().isoformat()],expiry)
        token={'NIFTY':'99926000','BANKNIFTY':'99926009'}.get(t) or next((x['token'] for x in self.cache['master'] if x['exch_seg']=='NSE' and x['symbol']==t+'-EQ'),None)
        if token is None:raise RuntimeError('Underlying token unavailable')
        def quotes(exchange,tokens):
            return self.req('/rest/secure/angelbroking/market/v1/quote/',body={'mode':'FULL','exchangeTokens':{exchange:tokens}})['data']['fetched']
        spot=quotes('NSE',[token])[0]['ltp'];rows=[x for x in rows if x['_date']==date]
        ks=sorted(set(float(x['strike'])/100 for x in rows));i=min(range(len(ks)),key=lambda i:abs(ks[i]-spot));wanted=set(ks[max(0,i-n):i+n+1]);rows=[x for x in rows if float(x['strike'])/100 in wanted];ls=[]
        for start in range(0,len(rows),50):
            chunk=rows[start:start+50]; q={str(m['symbolToken']):m for m in quotes('NFO',[x['token'] for x in chunk])}
            for x in chunk:
                m=q.get(x['token'])
                if not m:continue
                dep=m.get('depth',{});ls.append(leg(float(x['strike'])/100,x['symbol'][-2:],x['token'],m.get('ltp'),m.get('opnInterest'),m.get('tradeVolume'),m.get('close'),bid=(dep.get('buy') or [{}])[0].get('price'),ask=(dep.get('sell') or [{}])[0].get('price')))
        return pack(symbol,spot,ex,ls,n)
    def history(self,d):
        tf={'1':'ONE_MINUTE','5':'FIVE_MINUTE','15':'FIFTEEN_MINUTE','60':'ONE_HOUR','D':'ONE_DAY'}[d['resolution']]
        return candles(self.req('/rest/secure/angelbroking/historical/v1/getCandleData',body={'exchange':'NFO','symboltoken':d['symbol'],'interval':tf,'fromdate':d['range_from']+' 09:15','todate':d['range_to']+' 15:30'})['data'])
BROKERS={'fyers':Fyers,'dhan':Dhan,'upstox':Upstox,'groww':Groww,'zerodha':Zerodha,'angel':Angel}
