import os, sys
sys.path.insert(0, 'src')
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'audit_math.py'), encoding='utf-8').read()
setup = src[:src.index('rows, spans = [], []')]
funcs = src[src.index('def boot_ci('):src.index("print('\\n== EXPECTANCY")]
kelly = src[src.index('def kelly(v):'):src.index('f=kelly(x)')]
regime = src[src.index("print('\\n== REGIMES')"):src.index('todo=[')]
ns = {'__file__': os.path.join(here, 'audit_math.py')}
exec(setup + funcs + kelly + regime, ns)
pd = ns['pd']
P = pd.read_csv(os.path.join(here, 'pool_tp2only.csv'), parse_dates=['entry_ts', 'exit_ts'])
for tf in ('D1', 'H4', 'H1', 'M15'):
    d = P[(P.arm == 'sl_first') & (P.tf == tf)]
    print('KELLY', tf, 'E', round(float(d.net.mean()), 4), 'fstar', round(ns['kelly'](d.net), 4), 'fstar_after_swap', round(ns['kelly'](d.net - d.swap_r), 4))
    for (a, b), g in ns['tag'](d, ns['MIN'][tf]).groupby(['trend', 'vol']):
        print('REGIME', tf, a, b, ns['fmt'](ns['stats'](g)))
