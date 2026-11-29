import sys, json, os, math, random
sys.path.insert(0, 'src')
from datetime import date, timedelta
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats as st
from research.study import stack_pooled as sp
from features.market_calendar import calendar_for_instrument
from execution.primitives.costs import xau_measured_cost_model

OUT = Path(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(20261125)
cal = calendar_for_instrument('XAUUSD'); cm = xau_measured_cost_model()
fz = json.load(open('results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json'))
cutoff = sp.train_cutoff(date.fromisoformat(fz['holdout_window']['start']))
eng_files = [Path(r['dir'])/'entry_walk'/'engines.json' for r in fz['train_runs']]
forward = sp.forward_candles(eng_files, 'XAUUSD', cutoff)
ONE_DAY = {'W1':1,'D1':1,'H4':6,'H1':24,'M15':96}
MIN = {'W1':10080,'D1':1440,'H4':240,'H1':60,'M15':15}

def naive(t):
    t = pd.Timestamp(t)
    return t.tz_convert(None) if t.tzinfo is not None else t
def wall_day(ts): return cal.wall(ts.to_pydatetime()).date()
def nights(a, b):
    d, end, n = wall_day(a), wall_day(b), 0.0
    while d < end:
        if d.weekday() < 5: n += 3.0 if d.weekday() == 2 else 1.0
        d += timedelta(days=1)
    return n

rows, spans = [], []
for wi, r in enumerate(fz['train_runs']):
    d0, d1 = date.fromisoformat(r['start']), date.fromisoformat(r['end'])
    loaded = sp.load_window_rows(eng_files[wi], d0, d1, 'XAUUSD', forward=forward)
    for tf,(rr,bars) in loaded.items():
        for x in rr:
            if x['geometry']!='structural' or x['horizon']!=ONE_DAY[tf]: continue
            e = x['entry_row']; xi = min(e+int(x['duration']), len(bars)-1)
            rows.append(dict(window=wi, tf=tf, arm=x['arm'], kind=x['entry_kind'], direction=x['direction'],
                entry_ts=naive(bars[e].timestamp), exit_ts=naive(bars[xi].timestamp),
                gross=x['y_gross'], cost=x['cost_r'], net=x['y_net'], risk=abs(x['entry']-x['sl'])))
    spans.append((d0,d1))
    print('loaded window', wi, flush=True)
P = pd.DataFrame(rows).drop_duplicates(['window','tf','arm','entry_ts','direction']).reset_index(drop=True)
P['nights'] = [nights(a,b) for a,b in zip(P.entry_ts,P.exit_ts)]
from config_layer.production_config import get_prod_section
_b = get_prod_section('instrument_specs')['XAUUSD']['round_trip_cost']
sw = {'long':abs(_b['swap_long_per_night']),'short':abs(_b['swap_short_per_night'])}
print('research cost model swap:', cm.swap_long_per_night, cm.swap_short_per_night, 'config swap:', sw)
P['swap_r'] = P.nights*P.direction.map(sw)/P.risk
P['day'] = P.entry_ts.dt.date.astype(str)
P.to_csv(OUT/'pool_all_tf.csv', index=False)

def boot_ci(df, col, B=10000):
    g = df.groupby(['window','day'])[col].agg(['sum','count']).to_numpy(float)
    G = len(g)
    if G < 2: return (float('nan'),)*2
    idx = rng.integers(0, G, (B, G))
    m = g[idx,0].sum(1)/g[idx,1].sum(1)
    return tuple(float(v) for v in np.quantile(m,[.025,.975]))
def stats(df, col='net'):
    x = df[col].to_numpy(float); n=len(x)
    if n==0: return {'n':0}
    w = x[x>0]; l = x[x<=0]
    lo,hi = boot_ci(df,col)
    byw = df.groupby('window')[col].mean()
    return {'n':n,'win':len(w)/n,'avg_w':float(w.mean()) if len(w) else 0.0,'avg_l':float(-l.mean()) if len(l) else 0.0,
            'E':float(x.mean()),'lo':lo,'hi':hi,'sd':float(x.std(ddof=1)) if n>1 else float('nan'),'pos_windows':f"{(byw>0).sum()}/{len(byw)}"}
def fmt(s): return ' '.join(f'{k}={v:.4f}' if isinstance(v,float) else f'{k}={v}' for k,v in s.items())
def one_at_a_time(df):
    keep, free = [], None
    for i,o,c in zip(df.index, df.entry_ts, df.exit_ts):
        if free is None or o >= free: keep.append(i); free = c
    return df.loc[keep]

print('\n== EXPECTANCY pool rows, 1-day horizon, structural')
for arm in ('close_only','sl_first'):
    for tf in ONE_DAY:
        d = P[(P.arm==arm)&(P.tf==tf)]
        print(arm, tf, fmt(stats(d)))
        if not len(d): continue
        print('   gross %.4f cost %.4f swap_missing %.4f overnight %.3f net_with_swap %.4f' % (
            d.gross.mean(), d.cost.mean(), d.swap_r.mean(), (d.nights>0).mean(), (d.net-d.swap_r).mean()))
        seq = one_at_a_time(d.sort_values('entry_ts'))
        print('   one-at-a-time', fmt(stats(seq)))
        s = d.net[d.gross<=-0.999]
        print('   full_stop_share %.3f avg_full_stop_netR %.3f worst %.2f share_below_-1.5R %.3f' % (
            len(s)/len(d), s.mean() if len(s) else float('nan'), d.net.min(), (d.net<-1.5).mean()))

L = pd.read_csv(OUT/'ledger_trades.csv')
L['entry_ts'] = [naive(t) for t in L.opened_at]
L['net'] = L.pnl_rr_net; L['day']=L.entry_ts.dt.date.astype(str); L['usd']=L.pnl_inr_pre_tax/84
print('\n== ENGINE LEDGER', fmt(stats(L)), 'sumR', round(L.net.sum(),3), 'sumUSD', round(L.usd.sum(),1))
x=L.net.to_numpy(); n=len(x); se=x.std(ddof=1)/math.sqrt(n); q=st.t.ppf(.975,n-1)
print('t-interval', round(x.mean()-q*se,4), round(x.mean()+q*se,4), 'p', round(float(st.ttest_1samp(x,0).pvalue),4))
print('E without best 2', round(float(np.sort(x)[:-2].mean()),4), 'without best 4', round(float(np.sort(x)[:-4].mean()),4))
print('USD per trade min/max', round(L.usd.min(),1), round(L.usd.max(),1))

FX_DAYS = []
for d0,d1 in spans:
    d=d0
    while d<=d1:
        if d.weekday()<5: FX_DAYS.append(str(d))
        d+=timedelta(days=1)
def day_lists(df):
    m = {}
    for day,u in zip(df.sort_values('entry_ts').day, df.sort_values('entry_ts').usd): m.setdefault(day, []).append(float(u))
    return [m.get(d, []) for d in FX_DAYS]
def mc(days, gated, target=480.0, runs=10000, horizon=260, block=5, seed=7):
    rnd = random.Random(seed); N=len(days)
    out = dict(PASS=0,DAILY_BREACH=0,MAX_BREACH=0,FROZEN=0,TIMEOUT=0); tdays=[]
    for _ in range(runs):
        eq=0.0; traded=0; res='TIMEOUT'; t=0
        while t<horizon and res=='TIMEOUT':
            s=rnd.randrange(N)
            for j in range(block):
                if t>=horizon or res!='TIMEOUT': break
                day=days[(s+j)%N]; t+=1; dn=0.0; did=False
                for p in day:
                    if gated:
                        if eq-90 < -600+90: res='FROZEN'; break
                        if dn-90 < -270: break
                    if not did: did=True; traded+=1
                    dn+=p; eq+=p
                    if dn<=-300: res='DAILY_BREACH'; break
                    if eq<-600: res='MAX_BREACH'; break
                    if eq>=target and traded>=5: res='PASS'; break
        out[res]+=1
        if res=='PASS': tdays.append(t)
    sh={k:round(v/runs,4) for k,v in out.items()}
    sh['median_days_to_pass']=float(np.median(tdays)) if tdays else None
    return sh
print('\n== MONTE CARLO account D phase 1 (10000 runs, 5-weekday blocks, 260-weekday cap); FX days', len(FX_DAYS))
sets={'engine_ledger':L}
for arm in ('close_only','sl_first'):
    for tf in ONE_DAY:
        d=P[(P.arm==arm)&(P.tf==tf)]
        if len(d):
            z=one_at_a_time(d.sort_values('entry_ts')); sets[f'pool_{arm}_{tf}']=z.assign(usd=z.net*90)
for name,df in sets.items():
    days=day_lists(df)
    for gated in (True,False):
        print(name, 'gated' if gated else 'raw', 'trades', len(df), mc(days,gated), flush=True)
    print(name, 'phase2 gated', mc(days,True,target=300.0))
print('ledger gated, 520 weekdays', mc(day_lists(L),True,horizon=520))

print('\n== KELLY (fraction of capital per 1R)')
def kelly(v):
    v=np.asarray(v,float)
    if v.mean()<=0 or v.min()>=0: return 0.0
    hi=0.999/(-v.min()); f=np.linspace(0,hi,4001)
    g=np.array([np.mean(np.log1p(k*v)) for k in f]); return float(f[g.argmax()])
f=kelly(x); bs=np.array([kelly(rng.choice(x,len(x))) for _ in range(2000)])
print('ledger fstar', round(f,4), 'boot 2.5/50/97.5', np.quantile(bs,[.025,.5,.975]).round(4).tolist(), 'share_zero', float((bs==0).mean()))
for arm in ('close_only','sl_first'):
    for tf in ONE_DAY:
        d=P[(P.arm==arm)&(P.tf==tf)]
        if len(d): print(arm,tf,'E',round(float(d.net.mean()),4),'fstar',round(kelly(d.net),4))

print('\n== REGIMES')
m15 = forward['M15']
c=pd.Series([b.close for b in m15]); h=pd.Series([b.high for b in m15]); l=pd.Series([b.low for b in m15])
ts=pd.Series([naive(b.timestamp) for b in m15])
er=c.diff(96).abs()/c.diff().abs().rolling(96).sum()
pc=c.shift(1); tr=pd.concat([h-l,(h-pc).abs(),(l-pc).abs()],axis=1).max(axis=1)
atr=tr.rolling(14).mean()/c; rel=atr/atr.rolling(960,min_periods=480).median()
cut=float(er.median())
ok=(er.notna()&rel.notna()).to_numpy()
trend=np.where(er>=cut,'trend','range'); vol=np.where(rel>1,'highvol','lowvol')
avail=(ts+pd.Timedelta(minutes=15)).to_numpy('datetime64[ns]')
def tag(df, mins):
    dec=(df.entry_ts+pd.Timedelta(minutes=mins)).to_numpy('datetime64[ns]')
    pos=np.searchsorted(avail,dec,'right')-1; i=np.clip(pos,0,None)
    z=df.reset_index(drop=True).assign(trend=trend[i],vol=vol[i])
    return z[ok[i]&(pos>=0)]
print('ER median cut', round(cut,4))
todo=[('ledger',L,15)]+[(f'{a} {tf}',P[(P.arm==a)&(P.tf==tf)],MIN[tf]) for a in ('close_only','sl_first') for tf in ONE_DAY]
for name,df,mins in todo:
    if not len(df): continue
    for (a,b),g in tag(df,mins).groupby(['trend','vol']):
        print(name,a,b,fmt(stats(g)))
