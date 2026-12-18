import json,secrets,threading,re,datetime as dt
from html import escape
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,parse_qs
from .brokers import BROKERS
from .api_policy import PROFILES, DEFAULT, GUIDES, Budget, BudgetError
from .universe import catalogue,IST
from .oi_analytics import Workspace,normalise
from .options_flow import document
from .theme_ui import decorate
lock=threading.RLock()
active=None
broker_name=None
hub=None
csrf=secrets.token_urlsafe(32)
def home():
    nav='''<header class="om-topbar"><strong>◈ OPTIONS MARKETFLOW</strong><nav aria-label="Main navigation"><span class="om-broker-status">''' + escape(broker_name or 'Not connected') + '''</span><a aria-current="page" href="/">Dashboard</a><a href="/paper">Paper Trading</a><a href="/demo">Live simulation</a><a href="/settings">Settings</a><a href="/documentation">Documentation</a><!--THEME_BUTTON--></nav></header>'''
    return decorate(document('',nav))
def demo_page():
    nav='''<header class="om-topbar"><strong>◈ OPTIONS MARKETFLOW</strong><nav aria-label="Main navigation"><span class="om-broker-status">Simulated market</span><a href="/">Dashboard</a><a href="/paper">Paper Trading</a><a href="/demo" aria-current="page">Live simulation</a><a href="/settings">Settings</a><a href="/documentation">Documentation</a><!--THEME_BUTTON--></nav></header>'''
    return decorate(document('',nav,demo=True))
def settings():
    from .settings_ui import render
    return decorate(render(csrf))

def paper_page():
    from .paper_ui import render
    nav='<header class="om-topbar"><strong>◈ OPTIONS MARKETFLOW</strong><nav aria-label="Main navigation"><a href="/">Dashboard</a><a href="/paper" aria-current="page">Paper Trading</a><a href="/demo">Live simulation</a><a href="/settings">Settings</a><a href="/documentation">Documentation</a><!--THEME_BUTTON--></nav></header>'
    return decorate(render(nav,csrf))

def chain_data(symbol,expiry,strikes):
    """Shared broker cache and budget for dashboard and paper trading."""
    import time
    if not active:raise ValueError('Connect a broker in settings first')
    key=('chain',symbol,expiry,strikes)
    cache=active.engine.response_cache;now=time.monotonic()
    hit=cache.get(key)
    if hit and now-hit[0]<active.engine.budget.status()['refresh']:return hit[1]
    data=active.chain(symbol,expiry,strikes)
    cache[key]=(time.monotonic(),data)
    if data.get('expiry'):cache[('chain',symbol,data['expiry'],strikes)]=cache[key]
    while len(cache)>128:cache.pop(next(iter(cache)))
    return data

def paper_request(body, shared_chain=None, shared_refresh=15):
    from .paper_trading import PaperBook, fresh, ledger_path
    if not isinstance(body,dict):raise ValueError('Invalid paper request')
    mode=body.get('mode','simulation')
    if mode not in ('live','simulation'):raise ValueError('Invalid paper mode')
    action=body.get('action')
    book=PaperBook() if shared_chain else PaperBook(ledger_path().with_name("paper_trades_alternate.sqlite3"))
    try:
        if action=='view':return {'account':book.view(mode)}
        if action in ('configure','note','new_session','settle'):
            return {'account':book.apply(mode,body)}
        if action not in ('quote','open','exit'):raise ValueError('Invalid paper action')
        symbol=body.get('symbol','');expiry=body.get('expiry','')
        from .paper_trading import SYMBOLS
        if symbol not in SYMBOLS or not isinstance(expiry,str) or (expiry and not re.fullmatch(r'\d{9,11}',expiry)):raise ValueError('Invalid instrument or expiry')
        if mode=='simulation':
            from .options_demo import response
            q=book.simulation_context()
            q.update(symbol=[symbol],expiry=[expiry],strikes=['25'])
            data=response('/__one/oi/chain',q)
            refresh=2
        else:
            data=shared_chain(symbol,expiry,25) if shared_chain else chain_data(symbol,expiry,25)
            refresh=shared_refresh if shared_chain else active.engine.budget.status()['refresh']
        allowed=fresh(data,mode,max(60,refresh*2))
        act={**body,'action':'mark'} if action=='quote' else body
        account=book.apply(mode,act,data,allowed)
        return {'account':account,'chain':data,'executable':allowed,'refresh':refresh}
    finally:book.close()

class ConnectionRejected(ValueError):pass

def connect(d):
    global active,broker_name,hub
    if not isinstance(d,dict):return 400,{'error':'Invalid settings'}
    if d.get('disconnect'):
        if hub:hub.close();hub=None
        if active:active.recorded.db.close();active.engine.budget.db.close()
        active=None;broker_name=None;return 200,{'ok':True}
    name=d.get('broker');c=d.get('config')
    if not isinstance(name,str) or name not in BROKERS or not isinstance(c,dict) or not c.get('token'):return 400,{'error':'Required credentials missing'}
    from .settings_ui import FIELDS
    missing=[label for key,label,required in FIELDS[name] if required and (not isinstance(c.get(key),str) or not c[key].strip())]
    if missing:return 400,{'error':'Missing fields: '+', '.join(missing)}
    if not isinstance(c.get('token'),str):return 400,{'error':'Invalid access token'}
    if c.get('profile') and (not isinstance(c['profile'],str) or c['profile'] not in PROFILES[name]):return 400,{'error':'Invalid subscription profile'}
    for key in ('token','app_id','api_key','client_id'):
        if isinstance(c.get(key),str):c[key]=c[key].strip()
    if not c['token']:return 400,{'error':'Access token is empty'}
    if name=='fyers':c['token']=c['token'].removeprefix(c['app_id']+':')
    if not c['token']:return 400,{'error':'Access token is empty'}
    engine=None
    try:
        engine=BROKERS[name](c)
        engine.budget=Budget(name,c.get("profile") or DEFAULT[name])
        raw=engine.call('optionchain',{'data':{'symbol':'NSE:NIFTY50-INDEX','timestamp':'','strikecount':5}})
        if isinstance(raw,dict) and raw.get('s')!='ok' and name=='fyers':
            code=raw.get('code');code=code if isinstance(code,int) else None
            if code in (-429,429):raise ConnectionRejected('FYERS request limit reached. Wait and retry.')
            if code in (-8,-15,-16,-17,401,403):raise ConnectionRejected('FYERS authorization rejected. Verify App ID and regenerate token.')
            raise ConnectionRejected('FYERS option chain rejected (code '+str(code)+'). Check market-data entitlement and token.')
        normalise(raw,'NSE:NIFTY50-INDEX','',dt.datetime.now(IST))
        if active:active.recorded.db.close();active.engine.budget.db.close()
        if hub:hub.close();hub=None
        history_path=Path(__file__).resolve().parent.parent/'data'/'oi_observations.sqlite3';history_path.parent.mkdir(parents=True,exist_ok=True);active=Workspace(engine,{},history_path=str(history_path));broker_name=name
        if name=='fyers':
            from .central_socket import SocketHub
            hub=SocketHub(c['app_id'],c['token'],engine.budget.limits[4]+1)
        return 200,{'ok':True}
    except Exception as exc:
        if engine and engine.budget and (not active or active.engine is not engine):engine.budget.db.close()
        if isinstance(exc,ModuleNotFoundError):return 400,{'error':'Broker SDK missing. Run python -m pip install -r requirements.txt'}
        if isinstance(exc,ConnectionRejected):return 400,{'error':str(exc)}
        if isinstance(exc,BudgetError):return 429,{'error':'Local API budget reached; wait for reset'}
        return 400,{'error':'Connection test failed; verify credentials, subscription and broker settings'}
class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(30)
        super().setup()
    def log_message(self,*args):pass
    def reply(self,status,data):
        is_json=not isinstance(data,str)
        nonce=secrets.token_urlsafe(24)
        if not is_json:data=re.sub(r'<script(?=[\s>])',lambda _: '<script nonce="'+nonce+'"',data)
        payload=(json.dumps(data,allow_nan=False) if is_json else data).encode()
        self.send_response(status);self.send_header('Content-Type','application/json' if is_json else 'text/html; charset=utf-8')
        for k,v in {'Permissions-Policy':'camera=(), microphone=(), geolocation=(), payment=()','X-Robots-Tag':'noindex, nofollow','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin','Content-Security-Policy':f"default-src 'self'; script-src 'self' 'nonce-{nonce}'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}.items():self.send_header(k,v)
        self.send_header('Content-Length',str(len(payload)));self.end_headers()
        try:self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):pass
    def valid(self):
        host=self.headers.get('Host','')
        return (len(self.headers.get_all('Host',[]))==1 and len(self.headers.get_all('Origin',[]))<=1 and host in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}') and self.headers.get('Sec-Fetch-Site') not in ('cross-site','same-site') and self.headers.get('Origin') in (None,'http://'+host))
    def do_POST(self):
        if not self.valid() or not secrets.compare_digest(self.headers.get('X-Local-Token','').encode(),csrf.encode()) or self.headers.get('Origin') not in (None,'http://'+self.headers.get('Host','')):return self.reply(403,{'error':'Forbidden'})
        if self.path not in ('/connect','/api/paper'):return self.reply(404,{'error':'Not found'})
        try:
            if self.headers.get_content_type()!='application/json':return self.reply(415,{'error':'Expected JSON'})
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise ValueError()
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=16384:raise ValueError()
            d=json.loads(self.rfile.read(n))
            with lock:
                if self.path=='/api/paper':status,out=200,paper_request(d)
                else:status,out=connect(d)
            self.reply(status,out)
        except BudgetError:self.reply(429,{'error':'Local API budget reached; wait for reset'})
        except ValueError as exc:
            self.reply(400,{'error':str(exc)[:200] if self.path=='/api/paper' else 'Invalid request'})
        except (TypeError,RecursionError,TimeoutError):self.reply(400,{'error':'Invalid request'})
        except Exception:self.reply(503,{'error':'Local data unavailable; check broker connection or paper ledger'})
    def do_GET(self):
        if not self.valid():return self.reply(403,{'error':'Forbidden'})
        try:
            if len(self.path)>32768:raise ValueError()
            path=urlsplit(self.path);p=path.path;q=parse_qs(path.query,max_num_fields=32)
        except ValueError:return self.reply(400,{'error':'Invalid query'})
        if p=='/':return self.reply(200,home())
        if p=='/settings':return self.reply(200,settings())
        if p=='/paper':return self.reply(200,paper_page())
        if p=='/documentation':return self.reply(200,decorate(Path(__file__).with_name('documentation.html').read_text(encoding='utf-8')))
        if p in ('/demo','/__one/options-flow/demo'):
            return self.reply(200,demo_page())
        if p.startswith('/simulation/'):
            from .options_demo import response
            try:return self.reply(200,response(p[len('/simulation'):],q))
            except (ValueError,TypeError,OverflowError):return self.reply(400,{'error':'Invalid simulation request'})
        if p=='/api/usage':
            with lock:
                now=dt.datetime.now(IST);market=now.weekday()<5 and dt.time(9,15)<=now.time()<dt.time(15,30)
                data=active.engine.budget.status() if active else {'refresh':30,'broker':None}
                return self.reply(200,{**data,'market_session':market})
        if p=='/__one/oi/catalogue':return self.reply(200,catalogue())
        if p=='/__one/options-flow/ticks':
            with lock:
                symbols=q.get('symbols',[''])[0].split(',')[:120]
                if hub and active:
                    return self.reply(200,hub.poll('options',q.get('session',[''])[0][:128],[s for s in symbols if s in active.contracts]))
                return self.reply(200,{'events':[],'active':[],'ready':False})
        if p not in ('/__one/oi/chain','/__one/oi/replay','/__one/oi/contract-chart'):return self.reply(404,{'error':'Not found'})
        with lock:
            if not active:return self.reply(503,{'error':'Connect a broker in settings first'})
            g=lambda k,d='':q.get(k,[d])[0]
            try:
                s,e,n=g('symbol'),g('expiry'),int(g('strikes','10'))
                if p.endswith('/chain'):
                    return self.reply(200,chain_data(s,e,n)) 
                elif p.endswith('/replay'):return self.reply(200,active.replay(s,e,n,g('window','1d')))
                else:
                    key=('chart',g('contract'),s,e,g('resolution','5'));ttl=60;func=lambda:active.contract_chart(g('contract'),s,e,g('resolution','5'))
                import time
                cache=active.engine.response_cache;now=time.monotonic();hit=cache.get(key)
                if hit and now-hit[0]<ttl:out=hit[1]
                else:
                    out=func();cache[key]=(time.monotonic(),out)
                    if key[0]=='chain' and out.get('expiry'):cache[('chain',s,out['expiry'],n)]=cache[key]
                    if len(cache)>128:cache.pop(next(iter(cache)))
                self.reply(200,out)
            except BudgetError:self.reply(429,{'error':'Local API budget reached; wait for reset'})
            except Exception:self.reply(503,{'error':'Broker data unavailable or invalid selection; check connection and API limits'})
if __name__=='__main__':
    print('Options MarketFlow: http://127.0.0.1:5010',flush=True)
    ThreadingHTTPServer(('127.0.0.1',5010),Handler).serve_forever()
