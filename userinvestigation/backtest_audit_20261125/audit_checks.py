import os, math, json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats as st
OUT = Path(os.path.dirname(os.path.abspath(__file__)))

# DSR with the sampling variance a null Sharpe really has at this sample size (V = 1/(n-1))
sr, n, skew, kurt, g = 0.7777, 41, -1.137, 2.759, 0.5772156649
for N in (100, 10000, 1248266):
    sr0 = math.sqrt(1/(n-1))*((1-g)*st.norm.ppf(1-1/N) + g*st.norm.ppf(1-1/(N*math.e)))
    z = (sr-sr0)*math.sqrt(n-1)/math.sqrt(1 - skew*sr + (kurt-1)/4*sr*sr)
    print(f'DSR null-variance N={N} SR0={sr0:.4f} DSR={st.norm.cdf(z):.4f}')

c = pd.read_csv('results/studies/stack_search/20261124T192320Z-4224ae/top_by_p.csv')
b = c[c.track == 'B'].nsmallest(200, 'p')
print('track B 200 smallest p: p==0 rows', int((b.p == 0).sum()), '| days<=3', int((b.days <= 3).sum()), '| days<=10', int((b.days <= 10).sum()), '| median days', b.days.median(), '| median n', b.n.median())

# Monte Carlo of the walk-forward out-of-sample portfolios (one trade at a time)
src = (OUT/'audit_math.py').read_text(encoding='utf-8')
mc_src = src[src.index('def mc('):src.index("print('\\n== MONTE CARLO")]
ns = {}; exec('import random\nimport numpy as np\n' + mc_src, ns)
fz = json.load(open('results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json'))
from datetime import date, timedelta
for suffix in ('', '_correct'):
    T = pd.read_csv(OUT/f'wf_trades{suffix}.csv', parse_dates=['entry_ts', 'exit_ts'])
    days = []
    for r in fz['train_runs'][3:7]:
        d, d1 = date.fromisoformat(r['start']), date.fromisoformat(r['end'])
        while d <= d1:
            if d.weekday() < 5: days.append(str(d))
            d += timedelta(days=1)
    for track in ('A', 'B'):
        u = T[(T.track == track)].drop_duplicates(['fold', 'entry_ts', 'y_net']).sort_values('entry_ts')
        keep, free = [], None
        for i, o, cl in zip(u.index, u.entry_ts, u.exit_ts):
            if free is None or o >= free: keep.append(i); free = cl
        u = u.loc[keep]
        m = {}
        for o, y in zip(u.entry_ts, u.y_net): m.setdefault(str(o.date()), []).append(float(y)*90)
        dl = [m.get(d, []) for d in days]
        x = u.y_net.to_numpy()
        w, l = x[x > 0], x[x <= 0]
        grp = u.assign(day=u.entry_ts.dt.date.astype(str)).groupby('day').y_net.agg(['sum', 'count']).to_numpy(float)
        rg = np.random.default_rng(1); idx = rg.integers(0, len(grp), (10000, len(grp)))
        bm = grp[idx, 0].sum(1)/grp[idx, 1].sum(1)
        print(f'wf{suffix or "_as_studied"} track {track} one-at-a-time n={len(u)} win={len(w)/len(x):.3f} avgW={w.mean():.3f} avgL={-l.mean():.3f} E={x.mean():.4f} CI=[{np.quantile(bm,.025):.3f},{np.quantile(bm,.975):.3f}]')
        for gated in (True, False):
            print('    ', 'gated' if gated else 'raw', ns['mc'](dl, gated))
