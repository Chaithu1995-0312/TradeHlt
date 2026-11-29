"""Where do CRT setups die in the kernel (BacktestRunner) runs?

Reads the kernel's own XAUUSD_events.jsonl for the 7 train windows x 5 timeframes listed in
train_freeze.json (holdout not touched). Each setup starts at a transition into SWEEP and ends at
the first terminal event. Research only; no orders.
"""
import collections, glob, json, os, re, sys

FREEZE = 'results/studies/stack_pooled_claims/MC-STATEENTRY-STACK-XAUUSD-V2/train_freeze.json'
TFS = ['W1', 'D1', 'H4', 'H1', 'M15']
ORDER = ['SWEEP', 'DISPLACEMENT', 'EXPANSION', 'RETEST', 'EXECUTION']
TERMINAL = {'RESET', 'SWEEP_EXPIRED', 'CONFIRMATION_FAILED', 'FILTER_REJECTED',
            'TRADE_BUILD_REJECTED', 'TRADE_ADMISSION_REJECTED', 'TRADE_OPENED'}


def norm(ev):
    r = ev.get('reason') or ''
    if ev['event'] == 'TRADE_ADMISSION_REJECTED':
        return 'admission: ' + (ev.get('metadata', {}).get('admission_reason') or r)
    if ev['event'] == 'TRADE_BUILD_REJECTED':
        return 'build: ' + (ev.get('metadata', {}).get('build_reason') or r)
    if ev['event'] == 'TRADE_OPENED':
        return 'TRADE_OPENED'
    r = re.sub(r'XAUUSD-HTFCAL-[0-9T:\-]+', '<htf>', r)
    r = re.sub(r'\(.*', '', r)
    r = re.sub(r'[-+]?\d+(\.\d+)?', '#', r)
    return f"{ev['event'].lower()}: {r.strip()}"


def main():
    fz = json.load(open(FREEZE))
    out = {}
    for tf in TFS:
        reached = collections.Counter(); ends = collections.Counter(); by_stage = collections.Counter()
        sweeps = 0
        for run in fz['train_runs']:
            for f in glob.glob(f"{run['dir']}/{tf}/engine/run_*/XAUUSD_events.jsonl"):
                cur = None
                for line in open(f):
                    e = json.loads(line)
                    if e['event'] == 'STATE_TRANSITION':
                        to = e.get('state_to')
                        if to == 'SWEEP' and e.get('state_from') == 'RANGE':
                            if cur is not None:   # previous setup ended without a terminal event
                                ends['(replaced by new sweep)'] += 1; by_stage[(cur, '(replaced)')] += 1
                            cur = 'SWEEP'; sweeps += 1; reached['SWEEP'] += 1
                        elif cur is not None and to in ORDER and ORDER.index(to) > ORDER.index(cur):
                            cur = to; reached[to] += 1
                        continue
                    if cur is not None and e['event'] in TERMINAL:
                        k = norm(e)
                        ends[k] += 1; by_stage[(cur, k)] += 1
                        if e['event'] == 'TRADE_OPENED':
                            reached['OPENED'] += 1
                        cur = None
        out[tf] = {'sweeps': sweeps, 'reached': dict(reached), 'ends': ends.most_common(),
                   'by_stage': sorted(([s, k, n] for (s, k), n in by_stage.items()), key=lambda x: -x[2])}
        print(f'\n== {tf}: setups {sweeps}  reached {dict(reached)}')
        for k, n in ends.most_common(12):
            print(f'   {n:5d}  {n / max(sweeps, 1):6.1%}  {k}')
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'kernel_funnel.json'), 'w'), indent=1)


if __name__ == '__main__':
    sys.exit(main())
