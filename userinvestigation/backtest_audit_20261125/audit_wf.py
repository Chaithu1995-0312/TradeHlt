import sys, json, os, glob, math, itertools
sys.path.insert(0, 'src')
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats as st
from research.study import fm_roles, stack_search as ss
from research.state_entry.evaluate import N_MIN

OUT = Path(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(20261125)
roles = fm_roles.require_approved(fm_roles.load())
stacks = {s['pair']: s for s in roles['stacks']}

s = json.load(open('results/studies/stack_search/20261124T192320Z-4224ae/search_summary.json'))
found = {}
for d in sorted(glob.glob('results/studies/stack_search/*/frames_report.json')):
    rep = json.load(open(d, encoding='utf-8'))
    found[f"{rep['window']['start']}..{rep['window']['end']}"] = Path(d).parent
keys = sorted(s['train_windows'])
windows = []
for k in keys:
    d = found[k]; rep = json.load(open(d/'frames_report.json', encoding='utf-8'))
    windows.append({n: pd.read_parquet(d/f'{n}.parquet') for n in rep['files']})
    print('frames', k, d.name, flush=True)

CORRECT_EXIT = 'correct' in sys.argv
if CORRECT_EXIT:   # same FM frames; outcomes re-walked in memory with TP2 only (no partial, no trail) and a resting stop
    import dataclasses
    from datetime import date
    from research.study import stack_pooled as sp, stack_walk
    from research.state_entry import walk as wk
    from execution.primitives.costs import xau_measured_cost_model
    _g = stack_walk.geometry
    stack_walk.geometry = lambda: dataclasses.replace(_g(), partial_fraction=0.0)
    wk.PRIMARY_ARM = wk.ARM_SL_FIRST
    fz = json.load(open('results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json'))
    cutoff = sp.train_cutoff(date.fromisoformat(fz['holdout_window']['start']))
    eng = [Path(r['dir'])/'entry_walk'/'engines.json' for r in fz['train_runs']]
    forward = sp.forward_candles(eng, 'XAUUSD', cutoff)
    byk = {f"{r['start']}..{r['end']}": (i, r) for i, r in enumerate(fz['train_runs'])}
    for wi, k in enumerate(keys):
        i, r = byk[k]; d0, d1 = date.fromisoformat(r['start']), date.fromisoformat(r['end'])
        loaded = sp.load_window_rows(eng[i], d0, d1, 'XAUUSD', forward=forward)
        for T, h in ss.HORIZON.items():
            rows, bars = loaded[T]
            eb, _ = ss.every_bar_outcomes(bars, d0, d1, stack_walk.geometry(), xau_measured_cost_model(), h)
            windows[wi][f'every_bar_{T}'] = eb
            windows[wi][f'crt_{T}'] = ss.walk_rows_frame([x for x in rows if x['arm'] == 'sl_first' and x['horizon'] == h and x['geometry'] == ss.CRT_GEOMETRY], bars)
        print('re-walked', k, flush=True)
SUFFIX = '_correct' if CORRECT_EXIT else ''

def mask_for(uni, wins, T, r, track):
    def layer(tf, fm): return ss._layer(uni, wins, T, tf, fm)
    cfm, ctf, lab = r['ckey']; ufm, utf = r['ukey']
    c = layer(ctf, cfm); u = layer(utf, ufm)
    m = (c == uni['codes'][(ctf, cfm)].labels.index(lab)) & np.isin(u, uni['codes'][(utf, ufm)].active) & uni['trig'][T]['bars']['valid'].to_numpy()
    if track == 'B':
        tfm, ttf = r['tkey']; m = m & np.isin(layer(ttf, tfm), uni['codes'][(ttf, tfm)].active)
    return m

def entries(uni, wins, r, track):
    T = stacks[r['pair']]['trigger']; m = mask_for(uni, wins, T, r, track); d = r['direction']
    B = uni['trig'][T]['bars']
    if track == 'B':
        e = pd.DataFrame({'entry_ts': B['entry_ts'][m], 'exit_ts': B[f'exit_{d}'][m], 'y_net': B[f'y_{d}'][m], 'x': B[f'x_{d}'][m], 'window': B['window'][m]})
    else:
        C = uni['trig'][T]['crt']; cd = C[(C['direction'] == d) & m[C['bar'].to_numpy(int)]]
        e = cd[['entry_ts', 'exit_ts', 'y_net', 'x', 'window']]
    return ss.one_at_a_time(e.sort_values('entry_ts').reset_index(drop=True))

# ---------- A. expanding walk-forward: select on windows 0..k-1, trade window k ----------
TOPK = 20
oos_rows, trades = [], []
for k in range(3, 7):
    tr = windows[:k]; te = [windows[k]]
    uni = ss.build_universe(tr, roles)
    cands = {'A': [], 'B': []}; tested = {'A': 0, 'B': 0}
    for pair, stk in stacks.items():
        opts = ss.stack_options(uni, tr, stk)
        g = ss.grid(uni, tr, stk, N_MIN, opts)
        for track in ('A', 'B'):
            for d in ('long', 'short'):
                a = g[track][d]
                tested[track] += int(np.isfinite(a['p']).sum())
                ok = np.isfinite(a['p']) & (a['mean'] > 0) & a['wpass']
                flat = np.flatnonzero(ok.ravel())
                if not len(flat): continue
                pv = a['p'].ravel()[flat]
                for j in flat[np.argsort(pv, kind='stable')[:200]]:
                    ci, ui, ti = np.unravel_index(j, a['p'].shape)
                    cands[track].append(dict(pair=pair, direction=d, p=float(a['p'].ravel()[j]), is_mean_x=float(a['mean'].ravel()[j]),
                        ckey=opts['context'][ci][0], ukey=opts['setup'][ui][0], tkey=opts['trigger'][ti][0] if track == 'B' else None))
        del g
    unit = ss.build_universe(te, roles); unit['codes'] = uni['codes']; unit.pop('_cache', None)
    for track in ('A', 'B'):
        pick = sorted(cands[track], key=lambda r: r['p'])[:TOPK]
        for rank, r in enumerate(pick):
            ei = entries(uni, tr, r, track); eo = entries(unit, te, r, track)
            oos_rows.append(dict(fold=k, track=track, rank=rank, tested=tested[track], p_is=r['p'],
                is_n=len(ei), is_net=ei.y_net.mean(), is_x=ei.x.mean(), oos_n=len(eo),
                oos_net=eo.y_net.mean() if len(eo) else np.nan, oos_x=eo.x.mean() if len(eo) else np.nan,
                label=f"{r['pair']} {r['direction']} {r['ckey']} {r['ukey']} {r['tkey']}"))
            trades.append(eo.assign(fold=k, track=track, rank=rank))
        print('fold', k, track, 'tested', tested[track], 'picked', len(pick), flush=True)
W = pd.DataFrame(oos_rows); W.to_csv(OUT/f'wf_selected{SUFFIX}.csv', index=False)
T = pd.concat(trades, ignore_index=True); T.to_csv(OUT/f'wf_trades{SUFFIX}.csv', index=False)

def boot(df, col, B=10000):
    day = pd.to_datetime(df.entry_ts).dt.date.astype(str)
    g = df.assign(day=day).groupby(['fold', 'day'])[col].agg(['sum', 'count']).to_numpy(float)
    idx = rng.integers(0, len(g), (B, len(g))); m = g[idx, 0].sum(1)/g[idx, 1].sum(1)
    return [round(float(v), 4) for v in np.quantile(m, [.025, .975])]
print('\n== WALK-FORWARD')
for track in ('A', 'B'):
    for k_ in (1, TOPK):
        sub = W[(W.track == track) & (W['rank'] < k_)]; t = T[(T.track == track) & (T['rank'] < k_)]
        if not len(sub): print(track, k_, 'nothing selected'); continue
        isn = np.average(sub.is_net, weights=sub.is_n); isx = np.average(sub.is_x, weights=sub.is_n)
        # a portfolio of the selected rules; the same bar counted once per direction
        u = t.drop_duplicates(['fold', 'entry_ts', 'y_net'])
        if not len(u): print(track, k_, 'no OOS trades'); continue
        print(f'track {track} top{k_}: rules {len(sub)} IS net {isn:.4f} IS excess {isx:.4f} | OOS unique trades {len(u)} net {u.y_net.mean():.4f} CI {boot(u,"y_net")} excess {u.x.mean():.4f} CI {boot(u,"x")} | rules with OOS net>0: {(sub.oos_net>0).sum()}/{sub.oos_net.notna().sum()}')
        print('   by fold net', u.groupby('fold').y_net.agg(['count', 'mean']).round(4).to_dict('index'))

# ---------- B. PBO (CSCV on 7 window blocks) over a random sample of track-B candidates ----------
uni = ss.build_universe(windows, roles)
M = 6000
sample = []
optc = {p: ss.stack_options(uni, windows, s_) for p, s_ in stacks.items()}
sizes = np.array([len(o['context'])*len(o['setup'])*len(o['trigger'])*2 for o in optc.values()], float)
names = list(optc)
mat_n, mat_s, mat_q, mat_x, mat_xq, sr_all = [], [], [], [], [], []
tries = 0
while len(sample) < M and tries < 200000:
    tries += 1
    pair = names[rng.choice(len(names), p=sizes/sizes.sum())]; o = optc[pair]; Tt = stacks[pair]['trigger']
    ci, ui, ti = (int(rng.integers(len(o[k]))) for k in ('context', 'setup', 'trigger'))
    d = ('long', 'short')[int(rng.integers(2))]
    B = uni['trig'][Tt]['bars']
    m = o['context'][ci][1] & o['setup'][ui][1] & o['trigger'][ti][1] & B['valid'].to_numpy()
    if m.sum() < 35: continue
    win = B['window'].to_numpy()[m]; cnt = np.bincount(win, minlength=7)
    if (cnt >= 5).sum() < 7: continue
    y = B[f'y_{d}'].to_numpy(float)[m]; x = B[f'x_{d}'].to_numpy(float)[m]
    sample.append((pair, d, ci, ui, ti))
    mat_n.append(cnt); mat_s.append(np.bincount(win, y, 7)); mat_q.append(np.bincount(win, y*y, 7))
    mat_x.append(np.bincount(win, x, 7)); mat_xq.append(np.bincount(win, x*x, 7))
    if len(sample) % 4 == 0:
        e = ss.one_at_a_time(pd.DataFrame({'entry_ts': B['entry_ts'][m], 'exit_ts': B[f'exit_{d}'][m], 'y_net': y}).reset_index(drop=True))
        if len(e) >= 30: sr_all.append(e.y_net.mean()/e.y_net.std(ddof=1))
N, S, Q, X, XQ = map(np.array, (mat_n, mat_s, mat_q, mat_x, mat_xq))
print('\n== PBO sample size', len(sample), 'tries', tries)
def tstat(sel, s_, q_):
    n = N[:, sel].sum(1); a = s_[:, sel].sum(1); b = q_[:, sel].sum(1)
    mean = a/n; var = np.maximum((b - n*mean*mean)/(n-1), 1e-12)
    return mean/np.sqrt(var/n), mean
for label, s_, q_ in (('net', S, Q), ('excess', X, XQ)):
    logits, is_best, oos_best, oos_netv = [], [], [], []
    for r_ in (3, 4):
        for comb in itertools.combinations(range(7), r_):
            ins = list(comb); out = [i for i in range(7) if i not in comb]
            ti_, mi = tstat(ins, s_, q_); to_, mo = tstat(out, s_, q_)
            b = int(np.argmax(ti_))
            w = (np.sum(to_ < to_[b]) + 0.5)/len(to_)
            logits.append(math.log(w/(1-w))); is_best.append(mi[b]); oos_best.append(mo[b])
            oos_netv.append(S[b, out].sum()/N[b, out].sum())
    logits = np.array(logits)
    print(f'{label}: splits {len(logits)} PBO {np.mean(logits<=0):.3f} | IS-best mean {np.mean(is_best):.4f} -> OOS mean {np.mean(oos_best):.4f} | OOS net of that pick {np.mean(oos_netv):.4f}, share splits OOS net>0 {np.mean(np.array(oos_netv)>0):.3f} | median candidate net {np.median(S.sum(1)/N.sum(1)):.4f}')

# ---------- C. Deflated Sharpe on the best full-grid pass ----------
if CORRECT_EXIT: raise SystemExit(0)
conf = pd.read_csv('results/studies/stack_search/20261124T192320Z-4224ae/confirm_one_at_a_time.csv')
passed = conf[(conf.passes) & (conf.track == 'B')]
best = []
for r in passed.itertuples():
    e = ss.one_at_a_time(ss.candidate_entries(uni, windows, stacks[r.pair], 'B', int(r.ci), int(r.ui), int(r.ti), r.direction, optc[r.pair]))
    y = e.y_net.to_numpy(float)
    best.append((y.mean()/y.std(ddof=1), r.pair, r.direction, r.context, r.setup, r.trigger, len(y), y))
best.sort(key=lambda b: -b[0])
sr, pair, d, c, u, t, n, y = best[0]
skew = float(st.skew(y)); kurt = float(st.kurtosis(y, fisher=False))
V = float(np.var(sr_all, ddof=1)); g = 0.5772156649
ntrials = s['tracks']['A']['tested'] + s['tracks']['B']['tested']
print('\n== DSR  passed track B', len(passed), '| positive net one-at-a-time', sum(b[0] > 0 for b in best))
print('best:', pair, d, c, u, t, 'n', n, 'meanR', round(float(y.mean()), 4), 'sd', round(float(y.std(ddof=1)), 4), 'SR/trade', round(float(sr), 4), 'skew', round(skew, 3), 'kurt', round(kurt, 3))
print('V[SR] across', len(sr_all), 'random candidates', round(V, 5), 'mean SR', round(float(np.mean(sr_all)), 4))
for N_ in (1, 100, 10000, ntrials):
    sr0 = 0.0 if N_ == 1 else math.sqrt(V)*((1-g)*st.norm.ppf(1-1/N_) + g*st.norm.ppf(1-1/(N_*math.e)))
    z = (sr-sr0)*math.sqrt(n-1)/math.sqrt(1 - skew*sr + (kurt-1)/4*sr*sr)
    print(f'N={N_} SR0={sr0:.4f} z={z:.3f} DSR={st.norm.cdf(z):.4f}')
bb = [b for b in best[:10]]
for b in bb[:5]:
    print('  top', b[1], b[2], b[3], b[4], b[5], 'n', b[6], 'meanR', round(float(b[7].mean()), 3))
