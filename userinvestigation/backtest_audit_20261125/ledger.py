import json,glob,os,pandas as pd
fz=json.load(open('results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json'))
rows=[]
for r in fz['train_runs']:
    for p in glob.glob(f"{r['dir']}/*/engine/*/*trades*.csv"):
        d=pd.read_csv(p); d['tf']=os.path.normpath(p).split(os.sep)[4]; d['window']=r['start']; rows.append(d)
d=pd.concat(rows,ignore_index=True); print(len(d)); print(d.columns.tolist())
want=[c for c in ['tf','opened_at','closed_at','direction','exit_reason','entry_price_raw','sl_price','pnl_rr_raw','pnl_rr_net','pnl_inr_pre_tax','sl_refloored','mae_rr','nights_held','carry_status','position_size','tie_break','cost_basis'] if c in d.columns]
print(d[want].to_string())
d.to_csv(os.path.join(os.path.dirname(__file__),'ledger_trades.csv'),index=False)
s=json.load(open('results/studies/stack_search/20261124T192320Z-4224ae/search_summary.json'))
for t,v in s['tracks'].items(): print(t,v)
print(s.get('payout'))
