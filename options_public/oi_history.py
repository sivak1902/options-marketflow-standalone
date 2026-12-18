"""Local observed OI only. No network calls; contract identity is required for comparisons."""
import sqlite3, json, datetime as dt, threading, math
from .universe import IST
WINDOWS={'1m':60,'5m':300,'10m':600,'15m':900,'30m':1800,'1h':3600,'2h':7200,'3h':10800,'4h':14400,'1d':None,'full':None}
RETENTION=30*86400
class History:
    def __init__(self,path):
        self.lock=threading.RLock(); self.db=sqlite3.connect(str(path),check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('CREATE TABLE IF NOT EXISTS oi_frames(symbol TEXT, expiry TEXT, strikes INTEGER, ts REAL, payload TEXT, PRIMARY KEY(symbol,expiry,strikes,ts))'); self.db.commit()
    def record(self,d,strikes,now):
        if not d['session_window'] or not d['expiry']:return
        ts=now.timestamp(); key=(d['symbol'],d['expiry'],strikes)
        rows=[]
        for r in d['rows']:
            row={'strike':r['strike']}
            for side in ('CE','PE'):
                l=r[side]; row[side]={'symbol':l['symbol'],'oi':l['oi'],'ltp':l.get('ltp'),'premium_pct':l.get('premium_pct'),'change_pct':l.get('change_pct')} if l and l['symbol'] else None
            rows.append(row)
        f={'ts':ts,'spot':d['spot'],'ce':d['call_oi'] if d['pcr_basis']=='Broker aggregate' else None,'pe':d['put_oi'] if d['pcr_basis']=='Broker aggregate' else None,'rows':rows}
        future=d.get('future') or {}
        if future.get('state')=='Recent' and future.get('contract') and all(isinstance(future.get(k),(int,float)) and math.isfinite(future[k]) for k in ('oi','fetched_at')) and 0<=ts-future['fetched_at']<=300:
            f['future']={k:future[k] for k in ('contract','oi','fetched_at')}
        with self.lock,self.db:
            last=self.db.execute('SELECT MAX(ts) FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=?',key).fetchone()[0]
            if last is None or ts-last>=5:
                self.db.execute('INSERT OR IGNORE INTO oi_frames VALUES(?,?,?,?,?)',(*key,ts,json.dumps(f,allow_nan=False)))
                self.db.execute('DELETE FROM oi_frames WHERE ts<?',(ts-RETENTION,))
    def read(self,symbol,expiry,strikes,window,now):
        if window not in WINDOWS:raise ValueError('Invalid OI window')
        key=(symbol,expiry,strikes); until=now.timestamp(); cutoff=until-RETENTION
        with self.lock:
            latest=self.db.execute('SELECT ts,payload FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT 1',(*key,cutoff,until)).fetchone()
            if latest is None:return {'frames':[],'baseline':None,'reason':'No recorded observations for this instrument, expiry and strike setting.'}
            end=latest[0]; local=dt.datetime.fromtimestamp(end,IST); start=local.replace(hour=9,minute=15,second=0,microsecond=0).timestamp()
            if window=='full':
                base=self.db.execute('SELECT ts,payload FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts>=? AND ts<=? ORDER BY ts LIMIT 1',(*key,cutoff,end)).fetchone()
            elif window=='1d':
                base=self.db.execute('SELECT ts,payload FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts BETWEEN ? AND ? ORDER BY ts LIMIT 1',(*key,start,min(start+300,end))).fetchone()
            else:
                target=end-WINDOWS[window]; tolerance=min(300,max(30,WINDOWS[window]*.1))
                base=self.db.execute('SELECT ts,payload FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT 1',(*key,max(start,target-tolerance),target)).fetchone()
            reason=None if base else ('No observation near the session open.' if window=='1d' else 'Insufficient recorded coverage for this interval.')
            begin=base[0] if base else (max(start,end-(WINDOWS[window] or 86400)))
            # Select <= 120 representative actual observations, always retaining endpoints.
            count=self.db.execute('SELECT COUNT(*) FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts BETWEEN ? AND ?',(*key,begin,end)).fetchone()[0]
            stride=max(1,math.ceil(max(0,count-1)/119))
            records=self.db.execute('SELECT payload FROM (SELECT payload,ROW_NUMBER() OVER(ORDER BY ts) AS n FROM oi_frames WHERE symbol=? AND expiry=? AND strikes=? AND ts BETWEEN ? AND ?) WHERE (n-1)%?=0 OR n=? ORDER BY n',(*key,begin,end,stride,count)).fetchall()
        baseline=json.loads(base[1]) if base else None
        def delta(cur,old):
            if cur is None or old is None:return [None,None]
            return [cur-old,100*(cur-old)/old if old>0 else None]
        oldrows={r['strike']:r for r in baseline['rows']} if baseline else {}
        frames=[]
        for (payload,) in records:
            f=json.loads(payload); out={'ts':f['ts'],'spot':f['spot'],'ce':f['ce'],'pe':f['pe'],'ce_delta':delta(f['ce'],baseline['ce'] if baseline else None),'pe_delta':delta(f['pe'],baseline['pe'] if baseline else None),'rows':[],'future':f.get('future')}
            for r in f['rows']:
                rr={'strike':r['strike']}
                for s in ('CE','PE'):
                    a=r[s];b=oldrows.get(r['strike'],{}).get(s); rr[s]=delta(a['oi'],b['oi']) if a and b and a['symbol']==b['symbol'] else [None,None]
                    rr[s+'_oi']=a['oi'] if a else None
                    rr[s+'_premium_pct']=a.get('premium_pct') if a else None
                    rr[s+'_ltp']=a.get('ltp') if a else None
                    rr[s+'_change_pct']=a.get('change_pct') if a else None
                    rr[s+'_symbol']=a['symbol'] if a else None
                    rr[s+'_base']=b['oi'] if a and b and a['oi'] is not None and a['symbol']==b['symbol'] else None
                out['rows'].append(rr)
            frames.append(out)
        return {'frames':frames,'baseline':baseline['ts'] if baseline else None,'baseline_spot':baseline['spot'] if baseline else None,'reason':reason,'observations':count,'latest':end,'window':window}
