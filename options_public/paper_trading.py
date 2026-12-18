"""A local, persistent virtual ledger. No broker order execution."""
import datetime as dt
import json
import math
import os
import sqlite3
import time
import uuid
from pathlib import Path

from .universe import IST, catalogue

MODES = ('simulation', 'live')
SYMBOLS = {x['symbol'] for group in catalogue().values() for x in group}
DEFAULT_CAPITAL = 100000

def ledger_path():
    project_data = os.environ.get('OMP_DATA_DIR')
    if project_data:
        directory = Path(project_data)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        return directory/'paper_trades.sqlite3'
    root = Path(os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_STATE_HOME') or Path.home()/'.local'/'state')
    directory = root/'OneMarketPlanner'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory/'paper_trades.sqlite3'

def money(value):
    return round(float(value), 2)

def number(value, low, high, label):
    if isinstance(value, bool):
        raise ValueError('Invalid '+label)
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError('Invalid '+label)
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError('Invalid '+label)
    return value

def units(value):
    v = number(value, 1, 100000, 'quantity')
    if v != int(v):
        raise ValueError('Quantity must be a whole number of units')
    return int(v)

def stamp():
    return dt.datetime.now(IST).isoformat(timespec='seconds')

def snapshot(data, leg):
    return {'received_at':data.get('received_at'),'spot':data.get('spot'),
            'atm':data.get('atm'),'pcr':data.get('pcr'),'pain':data.get('pain'),
            **{k:leg.get(k) for k in ('ltp','bid','ask','oi','change','change_pct','premium_pct','volume','buildup','iv')}}

def contract_quotes(data):
    return {leg['symbol']:(r['strike'],side,leg) for r in data.get('rows',[])
            for side in ('CE','PE') if (leg:=r.get(side)) and leg.get('symbol')}

def fresh(data, mode, max_age=60):
    if mode=='simulation':
        return True
    try:
        received = dt.datetime.fromisoformat(data['received_at'])
        now = dt.datetime.now(IST)
        age = (now-received).total_seconds()
        # Expiry times from brokers may be midnight, not the contract close.
        expiry = dt.datetime.fromtimestamp(int(data['expiry']),IST).date()
        return 0<=age<=max_age and now.weekday()<5 and dt.time(9,15)<=now.time()<dt.time(15,30) and expiry>=now.date() and data.get('session_window',False)
    except (KeyError,TypeError,ValueError,OverflowError):
        return False

class PaperBook:
    def __init__(self,path=None):
        self.path = str(path or ledger_path())
        self.db = sqlite3.connect(self.path, timeout=10, check_same_thread=False)
        if os.name=='posix' and self.path!=':memory:':
            try:os.chmod(self.path,0o600)
            except OSError:pass
        self.db.execute('CREATE TABLE IF NOT EXISTS accounts(mode TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        self.db.commit()

    def close(self):
        self.db.close()

    def _new(self):
        now=time.time()
        return {'capital':DEFAULT_CAPITAL,'cash':DEFAULT_CAPITAL,'fee':20,'slippage':5,
                'positions':[],'trades':[],'equity':[],'seen':[],
                'sim_date':dt.datetime.now(IST).date().isoformat(),'sim_time':1800,
                'sim_last':now,'sim_id':uuid.uuid4().hex}

    def _load(self, mode):
        if mode not in MODES:raise ValueError('Invalid account mode')
        row=self.db.execute('SELECT payload FROM accounts WHERE mode=?',(mode,)).fetchone()
        return json.loads(row[0]) if row else self._new()

    def _save(self,mode,a):
        self.db.execute('INSERT INTO accounts(mode,payload) VALUES(?,?) ON CONFLICT(mode) DO UPDATE SET payload=excluded.payload',(mode,json.dumps(a,allow_nan=False)))

    def view(self,mode):
        with self.db:
            a=self._load(mode)
            self._save(mode,a)
        return self.summary(a)

    @staticmethod
    def summary(a):
        realized=money(sum(t['pnl'] for t in a['trades']))
        locked=money(sum(p['reserved'] for p in a['positions']))
        unrealized=money(sum(((p['mark']-p['entry'])*p['quantity']*(1 if p['direction']=='buy' else -1))-p['entry_fee'] for p in a['positions']))
        equity=money(a['cash']+locked+unrealized+sum(p['entry_fee'] for p in a['positions']))
        return {**{k:v for k,v in a.items() if k not in ('seen','sim_id','sim_last')},
                'realized':realized,'unrealized':unrealized,'reserved':locked,'total_equity':equity,
                'wins':sum(t['pnl']>0 for t in a['trades']),'losses':sum(t['pnl']<0 for t in a['trades'])}

    def simulation_context(self):
        # Clock advances only while the paper page is active. Reopening it
        # preserves the same synthetic contracts, session seed and prices.
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            a=self._load('simulation')
            now=time.time()
            a['sim_time']=min(86400,a['sim_time']+max(0,min(5,now-a['sim_last'])))
            a['sim_last']=now
            self._save('simulation',a)
        return {'sim_time':[str(int(a['sim_time']))],'sim_session':[a['sim_id']],'sim_anchor':[a['sim_date']]}

    @staticmethod
    def fill(leg, action, bps):
        key='ask' if action=='buy' else 'bid'
        value=leg.get(key)
        try:price=number(value,.01,10000000,'quote')
        except ValueError:price=number(leg.get('ltp'),.01,10000000,'LTP')
        return max(.01,money(price*(1+(1 if action=='buy' else -1)*bps/10000)))

    def _exit(self,a,p,qty,leg,data,reason,manual_price=None):
        qty=units(qty)
        if qty>p['quantity']:raise ValueError('Quantity exceeds open position')
        action='sell' if p['direction']=='buy' else 'buy'
        px=self.fill(leg,action,a['slippage']) if manual_price is None else manual_price
        frac=qty/p['quantity']
        reserve=money(p['reserved']*frac)
        entry_fee=money(p['entry_fee']*frac)
        exit_fee=a['fee']
        gross=money((px-p['entry'])*qty*(1 if p['direction']=='buy' else -1))
        pnl=money(gross-entry_fee-exit_fee)
        t={'id':uuid.uuid4().hex,'position_id':p['id'],'contract':p['contract'],'symbol':p['symbol'],
           'expiry':p['expiry'],'strike':p['strike'],'side':p['side'],'direction':p['direction'],
           'quantity':qty,'entry':p['entry'],'exit':px,'opened_at':p['opened_at'],'closed_at':stamp(),
           'pnl':pnl,'gross':gross,'fees':money(entry_fee+exit_fee),'reason':reason,
           'note':p['note'],'entry_context':p['entry_context'],'exit_context':snapshot(data,leg)}
        a['trades'].append(t)
        a['cash']=money(a['cash']+reserve+gross-exit_fee)
        p['quantity']-=qty
        p['reserved']=money(p['reserved']-reserve)
        p['entry_fee']=money(p['entry_fee']-entry_fee)
        if not p['quantity']:a['positions'].remove(p)
        return t

    def _mark(self,a,data,mode,execute):
        q=contract_quotes(data)
        for p in list(a['positions']):
            if p['symbol']!=data.get('symbol') or p['expiry']!=data.get('expiry'):continue
            match=q.get(p['contract'])
            if not match:continue
            leg=match[2]
            try:p['mark']=number(leg.get('ltp'),.01,10000000,'LTP')
            except ValueError:continue
            p['marked_at']=stamp()
            p['mark_source']=data.get('received_at')
            if execute:
                mark=p['mark']
                buy=p['direction']=='buy'
                stop=p.get('stop');target=p.get('target')
                reason='Stop loss' if stop and (mark<=stop if buy else mark>=stop) else 'Target' if target and (mark>=target if buy else mark<=target) else ''
                if reason:self._exit(a,p,p['quantity'],leg,data,reason)

    def apply(self,mode,body,data=None,can_execute=False):
        if not isinstance(body,dict):raise ValueError('Invalid request')
        action=body.get('action')
        rid=body.get('request_id','')
        if not isinstance(rid,str) or len(rid)>80:raise ValueError('Invalid request id')
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            a=self._load(mode)
            if rid and rid in a['seen']:return self.summary(a)
            if action=='configure':
                cap=money(number(body.get('capital'),1000,100000000,'capital'))
                fee=money(number(body.get('fee'),0,10000,'fee'))
                slip=number(body.get('slippage'),0,1000,'slippage')
                if (a['positions'] or a['trades']) and cap!=a['capital']:raise ValueError('Starting capital is locked after the first trade; fees and slippage remain editable')
                if not a['positions'] and not a['trades']:
                    if cap!=a['capital']:a['equity']=[]
                    a['capital']=a['cash']=cap
                a['fee']=fee;a['slippage']=slip
            elif action=='new_session':
                if mode!='simulation' or a['positions']:raise ValueError('Close all simulated positions before starting a new session')
                a.update(sim_date=dt.datetime.now(IST).date().isoformat(),sim_time=1800,sim_last=time.time(),sim_id=uuid.uuid4().hex)
            elif action=='note':
                t=next((t for t in a['trades'] if t['id']==body.get('id')),None)
                if not t:raise ValueError('Trade not found')
                t['note']=str(body.get('note',''))[:2000]
            elif action=='settle':
                if mode!='live':raise ValueError('Manual expiry settlement is for expired live-data positions only')
                p=next((p for p in a['positions'] if p['id']==body.get('id')),None)
                if not p:raise ValueError('Position not found')
                exp=dt.datetime.fromtimestamp(int(p['expiry']),IST).date()
                now=dt.datetime.now(IST)
                if exp>now.date() or (exp==now.date() and now.time()<dt.time(15,30)):raise ValueError('Contract expiry has not passed')
                px=money(number(body.get('settlement_price'),0,10000000,'settlement premium'))
                note=str(body.get('note','')).strip()[:2000]
                if not note:raise ValueError('Enter the source or reason for the manual settlement premium')
                t=self._exit(a,p,p['quantity'],{'ltp':px},{'received_at':stamp()},'Manual expiry settlement',px)
                t['exit_context']['source']='User-entered final settlement premium'
                t['exit_context']['settlement_note']=note
            elif action in ('open','exit','mark'):
                if not isinstance(data,dict):raise ValueError('Market quote unavailable')
                if data.get('symbol') not in SYMBOLS:raise ValueError('Invalid instrument')
                if action!='mark' and not can_execute:raise ValueError('Fresh market-session quote required for execution')
                if action=='mark':
                    if can_execute:self._mark(a,data,mode,True)
                elif action=='open':
                    if mode=='simulation' and a['sim_time']>=86400:raise ValueError('Simulation ended; close open positions and start a new simulation session')
                    match=contract_quotes(data).get(body.get('contract'))
                    if not match:raise ValueError('Contract not in current chain')
                    strike,side,leg=match
                    direction=body.get('direction')
                    if direction not in ('buy','sell'):raise ValueError('Invalid trade direction')
                    qty=units(body.get('quantity'))
                    if len(a['positions'])>=100:raise ValueError('Maximum 100 open positions')
                    if len(a['trades'])>=20000:raise ValueError('Journal capacity reached; export and archive before starting a new account')
                    px=self.fill(leg,direction,a['slippage'])
                    stop=number(body.get('stop') or 0,0,10000000,'stop loss') or None
                    target=number(body.get('target') or 0,0,10000000,'target') or None
                    if stop and (stop>=px if direction=='buy' else stop<=px):raise ValueError('Stop loss must be on the loss side of the estimated fill')
                    if target and (target<=px if direction=='buy' else target>=px):raise ValueError('Target must be on the profit side of the estimated fill')
                    # Short collateral is a configurable policy approximation, not broker margin.
                    reserve=money(px*qty if direction=='buy' else (number(data.get('spot'),.01,10000000,'spot')*.20+px)*qty)
                    if reserve+a['fee']>a['cash']:raise ValueError('Insufficient virtual capital for premium / collateral and fee')
                    a['cash']=money(a['cash']-reserve-a['fee'])
                    a['positions'].append({'id':uuid.uuid4().hex,'contract':leg['symbol'],'symbol':data['symbol'],'expiry':data['expiry'],
                        'strike':strike,'side':side,'direction':direction,'quantity':qty,'entry':px,'reserved':reserve,
                        'entry_fee':a['fee'],'mark':number(leg.get('ltp'),.01,10000000,'LTP'),'marked_at':stamp(),
                        'mark_source':data.get('received_at'),'stop':stop,'target':target,'opened_at':stamp(),
                        'note':str(body.get('note',''))[:2000],'entry_context':snapshot(data,leg)})
                else:
                    p=next((p for p in a['positions'] if p['id']==body.get('id')),None)
                    if not p or (p['symbol'],p['expiry'])!=(data.get('symbol'),data.get('expiry')):raise ValueError('Position or matching chain not found')
                    match=contract_quotes(data).get(p['contract'])
                    if not match:raise ValueError('This contract is outside the refreshed chain')
                    self._exit(a,p,body.get('quantity',p['quantity']),match[2],data,'Manual exit')
            else:raise ValueError('Invalid paper action')
            if action in ('open','exit','mark','settle'):
                now=time.time()
                if action!='mark' or not a['equity'] or now-a['equity'][-1]['ts']>=30:
                    a['equity'].append({'ts':now,'value':self.summary(a)['total_equity']})
                    a['equity']=a['equity'][-5000:]
            if rid:a['seen']=(a['seen']+[rid])[-500:]
            self._save(mode,a)
        return self.summary(a)
