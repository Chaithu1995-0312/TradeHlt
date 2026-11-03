import json,sys
from collections import Counter
from pathlib import Path
order=[("RANGE","SWEEP"),("SWEEP","DISPLACEMENT"),("DISPLACEMENT","EXPANSION"),("EXPANSION","RETEST"),("RETEST","EXECUTION")]
for d in sys.argv[1:]:
    f=next(Path(d).rglob("*events.jsonl"))
    t=Counter(); r=Counter(); k=Counter()
    for l in open(f,encoding="utf-8"):
        e=json.loads(l); k[e["event"]]+=1
        if e["event"]=="STATE_TRANSITION": t[(e["state_from"],e["state_to"])]+=1
        if e["event"]=="RESET" and e["state_from"] in ("SWEEP","DISPLACEMENT","EXPANSION","RETEST"):
            r[(e["state_from"], e["reason"].split(":")[0].split("(")[0].split(" @")[0].strip()[:28])]+=1
    print(Path(d).name, " -> ".join(str(t[x]) for x in order), "| opened",k["TRADE_OPENED"], "filt_rej",k["FILTER_REJECTED"])
    print("    resets:", dict(r.most_common(8)))
    other={x:n for x,n in t.items() if x not in order}
    if other: print("    other transitions:", other)
