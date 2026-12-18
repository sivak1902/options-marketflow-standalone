"""Local synthetic market data for the shared dashboard. No broker access."""
import datetime as dt
import math
import random
import hashlib
from .oi_analytics import normalise, buildup
from .universe import catalogue, IST
from .oi_history import WINDOWS

def seed(*args):
    return int.from_bytes(hashlib.sha256(repr(args).encode()).digest()[:8], 'big')

def response(path, q):
    get=lambda k,d='':q.get(k,[d])[0]
    if path=='/api/usage':
        return {'broker':'simulation','market_session':True,'refresh':1,'used':[0,0,0],'limits':[0,0,0],'socket_cap':0}
    if path=='/__one/oi/catalogue':return catalogue()
    if path=='/__one/options-flow/ticks':return {'events':[],'active':[],'ready':False}
    symbol=get('symbol')
    cat=catalogue()
    if symbol not in {x['symbol'] for x in cat['indices']+cat['fno_stocks']}:raise ValueError('Invalid simulated instrument')
    n=int(get('strikes','10'))
    if not 1<=n<=50:raise ValueError('Invalid strikes')
    t=max(0,min(86400,int(get('sim_time','0'))))
    scenario=get('scenario','mixed')
    if scenario not in ('mixed','bull','bear','volatile'):raise ValueError('Invalid scenario')
    session=get('sim_session','demo')[:80]
    epoch=dt.datetime.now(IST).replace(hour=9,minute=15,second=0,microsecond=0)
    if get('sim_anchor'):
        anchor=dt.date.fromisoformat(get('sim_anchor'))
        epoch=dt.datetime.combine(anchor,dt.time(9,15),IST)
    exp=epoch+dt.timedelta(days=7)
    exp2=exp+dt.timedelta(days=7)
    expiries=[{'expiry':str(int(d.timestamp())),'date':d.strftime('%d-%m-%Y')} for d in (exp,exp2)]
    expiry=get('expiry') or expiries[0]['expiry']
    if expiry not in {x['expiry'] for x in expiries}:raise ValueError('Invalid simulated expiry')
    rng=random.Random(seed(symbol))
    base,step=(25900,50) if 'NIFTY50' in symbol else (59000,100) if 'NIFTYBANK' in symbol else (rng.randrange(20,400)*10,10)
    center=round(base/step)*step
    drift={'mixed':0,'bull':.22,'bear':-.22,'volatile':0}[scenario]
    amp=2.5 if scenario=='volatile' else 1
    def spot(k):
        return base+step*(amp*(.48*math.sin(k/48)+.27*math.sin(k/9))+drift*min(k/60,12))
    def leg(strike,side,k):
        r=random.Random(seed(session,symbol,expiry,strike,side))
        sign=1 if side=='CE' else -1
        timevalue=step*(1.8 if expiry==expiries[0]['expiry'] else 2.6)*math.exp(-abs(strike-base)/(step*4))
        initial=max(.5,sign*(base-strike))+timevalue
        price=round(max(.5,max(0,sign*(spot(k)-strike))+timevalue*(1+.13*amp*math.sin(k/23+r.random()*6))+step*.025*math.sin(k/2+r.random()*6)),2)
        previous=r.randint(100,900)*1000
        oi=max(1000,int(previous*(1+.22*math.sin(k/90+r.random()*6)+.06*math.sin(k/8+r.random()*6))))
        rate=r.randint(350,1900)
        phase=r.randint(0,59)
        volume=rate*(k+600)+120000*((k+phase)//150)
        key=f'SIM:{symbol}:{expiry}:{strike}:{side}'
        return {'symbol':key,'strike_price':strike,'option_type':side,'ltp':price,'ltpch':price-initial,'ltpchp':100*(price-initial)/initial,'oi':oi,'prev_oi':previous,'volume':volume,'bid':max(.01,price-.05),'ask':price+.05,'greeks':{'iv':17+amp*math.sin(k/30),'delta':sign/(1+math.exp(min(50,-sign*(spot(k)-strike)/step))),'gamma':.002,'theta':-timevalue/7,'vega':step*.3}}
    def chain(k):
        s=spot(k)
        atm=round(s/step)*step
        rows=[leg(strike,side,k) for strike in range(max(step,atm-n*step),atm+n*step+1,step) for side in ('CE','PE')]
        aggregate={side:sum(leg(strike,side,k)['oi'] for strike in range(max(step,center-50*step),center+51*step,step)) for side in ('CE','PE')}
        raw={'s':'ok','data':{'expiryData':expiries,'callOi':aggregate['CE'],'putOi':aggregate['PE'],'optionsChain':[{'symbol':symbol,'ltp':s,'ltpchp':100*(s-base)/base,'fp':s+step*.2,'fpchp':100*(s-base)/base}]+rows}}
        now=epoch+dt.timedelta(seconds=k)
        data=normalise(raw,symbol,expiry,now)
        f=1000000+int(50000*math.sin(k/80))
        for row in data['rows']:
            for side in ('CE','PE'):
                current=row[side]
                previous=leg(int(row['strike']),side,max(0,k-5))['ltp']
                current['sim_side']='buy' if current['ltp']>previous else 'sell' if current['ltp']<previous else 'unknown'
        data.update(session_window=True,future={'state':'Recent','contract':'SIM-FUT:'+symbol,'oi':f,'oi_delta':f-1000000,'buildup':buildup(s-base,f-1000000),'fetched_at':now.timestamp()})
        return data
    if path.endswith('/chain'):return chain(t)
    if path.endswith('/contract-chart'):
        contract=get('contract')
        parts=contract.rsplit(':',2)
        if len(parts)!=3 or parts[0]!=f'SIM:{symbol}:{expiry}' or parts[2] not in ('CE','PE'):raise ValueError('Invalid simulated contract')
        strike=int(parts[1]);side=parts[2]
        if strike<=0 or abs(strike-center)>step*70:raise ValueError('Invalid strike')
        res=get('resolution','5')
        interval={'1':60,'5':300,'15':900,'60':3600,'D':86400}.get(res)
        if not interval:raise ValueError('Invalid timeframe')
        candles=[]
        for i in range(80, -1,-1):
            k=t-i*interval
            a=leg(strike,side,max(0,k))['ltp'] if k>=0 else max(.5,leg(strike,side,0)['ltp']*(1+.15*math.sin(k/731)))
            b=leg(strike,side,max(0,k+interval))['ltp'] if k>=0 else max(.5,leg(strike,side,0)['ltp']*(1+.15*math.sin((k+interval)/731)))
            if not i:b=leg(strike,side,t)['ltp']
            candles.append([epoch.timestamp()+k,a,max(a,b)*1.015,min(a,b)*.985,b,1000+seed(contract,k)%20000])
        return {'contract':contract,'resolution':res,'candles':candles}
    if path.endswith('/replay'):
        window=get('window','1d')
        if window not in WINDOWS:raise ValueError('Invalid window')
        begin=max(0,t-(WINDOWS[window] or 86400))
        times=list(range(begin,t,max(5,math.ceil((t-begin)/16))))+[t]
        old=None;frames=[]
        for k in times:
            d=chain(k)
            if old is None:old=d
            oldrows={r['strike']:r for r in old['rows']}
            def delta(a,b):return [a-b,100*(a-b)/b] if b else [None,None]
            f={'ts':epoch.timestamp()+k,'spot':d['spot'],'ce':d['call_oi'],'pe':d['put_oi'],'ce_delta':delta(d['call_oi'],old['call_oi']),'pe_delta':delta(d['put_oi'],old['put_oi']),'future':d['future'],'rows':[]}
            for r in d['rows']:
                rr={'strike':r['strike']}
                for s in ('CE','PE'):
                    a=r[s];b=oldrows.get(r['strike'],{}).get(s)
                    rr[s]=delta(a['oi'],b['oi']) if b else [None,None]
                    for key in ('oi','ltp','premium_pct','change_pct','symbol'):rr[s+'_'+key]=a[key]
                    rr[s+'_base']=b['oi'] if b else None
                f['rows'].append(rr)
            frames.append(f)
        return {'frames':frames,'baseline':frames[0]['ts'],'baseline_spot':old['spot'],'reason':'Simulated observations','observations':len(frames),'latest':frames[-1]['ts'],'window':window}
    raise ValueError('Invalid simulation endpoint')
