"""Recorded-feature experiment compiler and deterministic descriptive evaluators.

Uses existing recorded feature values, never derives price indicators, trades or
strategy decisions. Operator reviews availability and time convention.
"""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import csv
import io
import math
from pathlib import Path
import re

from .evidence import digest, parse
from .tools import short_text

DESIGNS = ("rank_correlation", "median_contrast")
SPEC = {"feature": "reviewed column from inspect_features", "design": "rank_correlation/median_contrast",
        "control": "direction/session/day_of_week or null", "prediction": "positive/negative",
        "reason": "hypothesized mechanism", "confounder": "alternative explanation",
        "evidence_ids": ["retrieved evidence ID"], "validation_question": "future independent validation question"}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}")
# Prevent outcome and booking columns from being registered as predictors. This
# denylist is complementary to, not a replacement for, the reviewer attestation.
DENY = re.compile(r"pnl|profit|loss|return|exit|clos|outcome|target_hit|stop_hit|duration|carry|tax|capital|rejection|future|favorable|adverse|mfe|mae|label",re.I)


def raw_rows(raw, source):
    text=raw.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text,newline=""),strict=True)) if source["kind"]=="explicit_discovery_csv" else parse(text)["trades"]


def time_value(raw):
    if not isinstance(raw,str) or not raw.strip():
        return None
    try:
        t=datetime.fromisoformat(raw.replace("Z","+00:00"))
    except ValueError:
        raise ValueError("Invalid opened_at timestamp in reviewed source") from None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


class Features:
    def __init__(self, source_path, sample, manifest_path):
        self.sample=sample
        self.manifest_path=Path(manifest_path)
        raw=self.manifest_path.read_bytes()
        m=parse(raw)
        if not isinstance(m,dict) or set(m)!={"version","source_sha256","clock","features"} or type(m["version"]) is not int or m["version"]!=1 or m["source_sha256"]!=sample.source["sha256"] or m["clock"]!="UTC":
            raise ValueError("Feature manifest must bind the reviewed source SHA-256 and UTC clock")
        if not isinstance(m["features"],list) or not 1<=len(m["features"])<=32:
            raise ValueError("Review 1–32 recorded feature columns")
        self.sha=digest(raw)
        self.spec={}
        for item in m["features"]:
            if not isinstance(item,dict) or set(item)!={"column","available_at","source_note"}:
                raise ValueError("Malformed recorded feature declaration")
            name=item["column"]
            if not isinstance(name,str) or not NAME.fullmatch(name) or DENY.search(name) or name in self.spec or name in ("trade_id","instrument","opened_at","direction","session","day_of_week"):
                raise ValueError("Outcome, identity or unsupported feature column")
            if item["available_at"] not in ("pre_entry","decision_time"):
                raise ValueError("Feature must be operator-reviewed as available by decision time")
            short_text(item["source_note"],500)
            self.spec[name]=item
        raw=Path(source_path).read_bytes()
        if digest(raw)!=sample.source["sha256"]:
            raise ValueError("Feature source bytes changed")
        rows=raw_rows(raw,sample.source)
        identities={r[0]:(r[1],r[2]) for r in sample.rows}
        self.values={name:[] for name in self.spec}
        for row in rows:
            labels,y=identities[row["trade_id"]]
            nested=row.get("features",{})
            if not isinstance(nested,dict):nested={}
            for name,values in self.values.items():
                if name in nested and name in row and str(nested[name])!=str(row[name]):
                    raise ValueError("Conflicting nested and flat feature values")
                x=row.get(name,nested.get(name))
                if x is None or x=="":
                    continue
                try:
                    v=Decimal(str(x))
                    if isinstance(x,bool) or not v.is_finite() or abs(v.as_tuple().exponent)>500 or abs(v)>Decimal("1e12"):
                        raise ValueError("Nonfinite or out-of-range recorded feature")
                    values.append((Fraction(v),Fraction(y),labels,time_value(row.get("opened_at"))))
                except (InvalidOperation,ValueError):
                    raise ValueError(f"Invalid recorded numeric value in {name}") from None
        self.catalog={name:{**self.spec[name],"rows":len(values),"missing":len(rows)-len(values),
                            "distinct":len(set(x[0] for x in values)),
                            "clock_rows":sum(x[3] is not None for x in values)}
                      for name,values in self.values.items()}

    def verify(self):
        if digest(self.manifest_path.read_bytes())!=self.sha:
            raise ValueError("Reviewed feature manifest changed")


def is_feature(h):
    return isinstance(h,dict) and "design" in h


def experiment_identity(h):
    return ("recorded_feature",h["feature"],h["design"],h["control"])


def validate(args, features, seen, known):
    if features is None or not isinstance(args,dict) or set(args)!=set(SPEC):
        raise ValueError("Reviewed features and exact experiment schema required")
    name=args["feature"]
    if not isinstance(name,str) or name not in features.catalog or features.catalog[name]["distinct"]<2:
        raise ValueError("Choose a reviewed, nonconstant recorded feature")
    if args["design"] not in DESIGNS or args["prediction"] not in ("positive","negative"):
        raise ValueError("Unsupported experiment design or sign")
    c=args["control"]
    if c is not None and (not isinstance(c,str) or c not in features.sample.groups):
        raise ValueError("Choose an observed categorical control or null")
    ids=args["evidence_ids"]
    if not isinstance(ids,list) or len(ids)>5 or any(not isinstance(x,str) or x not in known for x in ids) or len(ids)!=len(set(ids)):
        raise ValueError("Cite only retrieved evidence IDs")
    for k in ("reason","confounder","validation_question"):
        short_text(args[k])
    if experiment_identity(args) in seen:
        raise ValueError("Feature experiment already attempted")
    return args


def ranks(vals):
    order=sorted(range(len(vals)),key=vals.__getitem__)
    output=[0]*len(vals);i=0
    while i<len(order):
        j=i+1
        while j<len(order) and vals[order[j]]==vals[order[i]]:
            j+=1
        for k in range(i,j):output[order[k]]=Fraction(i+j+1,2)
        i=j
    return output


def rank_corr(rows,minimum):
    n=len(rows)
    if n<max(3,minimum):
        return {"n":n,"effect":None,"status":"insufficient_sample"}
    a,b=ranks([r[0] for r in rows]),ranks([r[1] for r in rows])
    center=Fraction(n+1,2)
    aa=sum((x-center)**2 for x in a)
    bb=sum((x-center)**2 for x in b)
    if not aa or not bb:
        return {"n":n,"effect":None,"status":"constant_rank"}
    effect=float(sum((x-center)*(y-center) for x,y in zip(a,b)))/math.sqrt(float(aa*bb))
    return {"n":n,"effect":max(-1.,min(1.,effect)),"status":"measured"}


def median_contrast(rows,minimum,cut):
    high=[y for x,y,*_ in rows if x>cut]
    low=[y for x,y,*_ in rows if x<=cut]
    if min(len(high),len(low))<minimum:
        return {"n":len(rows),"high_n":len(high),"low_n":len(low),"effect":None,"status":"insufficient_sample"}
    return {"n":len(rows),"high_n":len(high),"low_n":len(low),
            "effect":float(sum(high)/len(high)-sum(low)/len(low)),"status":"measured"}


def evaluate(features,h,minimum):
    rows=features.values[h["feature"]]
    values=sorted(r[0] for r in rows)
    cut=(values[(len(values)-1)//2]+values[len(values)//2])/2
    fun=(lambda r:rank_corr(r,minimum)) if h["design"]=="rank_correlation" else (lambda r:median_contrast(r,minimum,cut))
    control=h["control"]
    def group_measure(part):
        overall=fun(part)
        if control is None:
            return {"effect":overall["effect"],"overall":overall,"controls":[]}
        groups=[{"label":k,**fun([r for r in part if r[2][control]==k])} for k in sorted(features.sample.groups[control])]
        valid=[r["effect"] for r in groups if r["effect"] is not None]
        return {"effect":sum(valid)/len(valid) if valid else None,"overall":overall,"controls":groups,
                "included_controls":len(valid),"total_controls":len(groups)}
    primary=group_measure(rows)
    timed=[r for r in rows if r[3] is not None]
    clocks=sorted(set(r[3] for r in timed))
    periods=[]
    if len(clocks)>=2:
        boundary=clocks[len(clocks)//2]
        for label,part in [("earlier",[r for r in timed if r[3]<boundary]),("later",[r for r in timed if r[3]>=boundary])]:
            periods.append({"period":label,"n":len(part),"effect":group_measure(part)["effect"]})
    effect=primary["effect"]
    observed=None if effect is None else "positive" if effect>0 else "negative" if effect<0 else "zero"
    return {"design":h["design"],"feature":h["feature"],"effect_unit":"rank_coefficient" if h["design"]=="rank_correlation" else "net_R",
            "median_cut":None if h["design"]=="rank_correlation" else float(cut),
            "feature_rows":len(rows),"missing":len(features.sample.rows)-len(rows),
            "primary":primary,"chronological_descriptions":periods,"clock_missing":len(rows)-len(timed),
            "observed":observed,"outcome":"insufficient_sample" if effect is None else "direction_matched" if observed==h["prediction"] else "direction_not_matched",
            "scope":"Descriptive associations on reviewed discovery only; time halves reuse discovered data, no statistical significance, causal inference, new backtest or validated edge."}
