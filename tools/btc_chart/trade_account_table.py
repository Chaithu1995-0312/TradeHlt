"""Export saved hypothetical trades with the declared account allocation plan."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"results/research/accumulation_long_equation_check_20261020"
PAGE=ROOT/"docs/artifacts/2026-10-20_equation-trade-account-table.html"
CONTRACT_SHA="334d7d5a7eb75a0ac53addc08538344f592ed284c65e17352c32f24065abee37"
sys.path.insert(0,str(ROOT/"src"))
from core.position_sizing import NetTargetPolicy


def ranges():
    spec=importlib.util.spec_from_file_location("recorded_ranges",ROOT/"tools/btc_chart/extract_ranges.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def account_plan(profile):
    capital=profile["capital_management"]
    policy=NetTargetPolicy.from_capital_management(capital,consumer="research.trade_account_table")
    if policy is None:
        raise ValueError("Saved account policy is not enabled")
    if capital["currency"]!="INR":
        raise ValueError("Expected the saved INR account plan")
    result={}
    for key in ("A","B"):
        item=capital["accounts"][key]
        amount=float(item["total_capital_inr"])
        result[key]=dict(label=item["label"],capital_inr=amount,
            allocation_fraction=policy.per_trade_investment_fraction,
            planned_investment_inr=amount*policy.per_trade_investment_fraction)
    # The base B allocation must agree with the explicit saved fixed-investment amount.
    if result["B"]["planned_investment_inr"]!=float(capital["per_trade_investment_inr"]):
        raise ValueError("Fraction-derived allocation differs from explicit base investment")
    return result



def add_return_illustration(rows, plan, capital):
    risk_fraction=Decimal(str(capital["max_sl_fraction_of_trade"]))
    if not 0 < risk_fraction < 1:
        raise ValueError("Invalid saved margin-risk fraction")
    budgets={}
    for key,account in plan.items():
        margin=Decimal(str(account["planned_investment_inr"]))
        budget=margin*risk_fraction
        if budget != Decimal(str(account["capital_inr"]))*Decimal(str(capital["max_risk_per_trade_pct"])):
            raise ValueError("Saved margin and capital risk limits disagree")
        budgets[key]=budget
    if budgets["B"]!=Decimal(str(capital["max_risk_per_trade_inr"])):
        raise ValueError("Saved base account absolute risk limit disagrees")
    for row in rows:
        distance=Decimal(str(row["saved_price_risk_distance"]))
        entry=Decimal(str(row["entry_usdt"]))
        if distance<=0 or entry<=0:
            raise ValueError("Invalid saved price basis")
        row["illustrative_required_leverage_x"]=float(risk_fraction*entry/distance)
        for key,account in plan.items():
            profit=Decimal(str(row["gross_r"]))*budgets[key]
            row[f"{key}_illustrative_risk_at_sl_inr"]=float(budgets[key])
            row[f"{key}_illustrative_gross_pnl_inr"]=float(profit)
            row[f"{key}_illustrative_margin_plus_pnl_inr"]=float(Decimal(str(account["planned_investment_inr"]))+profit)
    totals={}
    for key,account in plan.items():
        pnl=[Decimal(str(r[f"{key}_illustrative_gross_pnl_inr"])) for r in rows]
        profit=sum(pnl,Decimal(0))
        starting=Decimal(str(account["capital_inr"]))
        totals[key]=dict(starting_capital_inr=float(starting),
            fixed_margin_per_trade_inr=account["planned_investment_inr"],
            fixed_sl_risk_inr=float(budgets[key]),
            gross_winning_pnl_inr=float(sum((v for v in pnl if v>0),Decimal(0))),
            gross_losing_pnl_inr=float(sum((v for v in pnl if v<0),Decimal(0))),
            total_gross_pnl_inr=float(profit),
            illustrative_ending_capital_inr=float(starting+profit),
            simple_return_on_starting_capital_pct=float(100*profit/starting))
    leverage=[r["illustrative_required_leverage_x"] for r in rows]
    return dict(id="MARGIN_FULL_SL_RISK_FIXED_001",
        allocation_use="Margin; user clarified in this conversation",
        risk_basis="Use full saved maximum SL budget on every selected trade",
        max_sl_fraction_of_margin=float(risk_fraction),
        compounding=False, fees_deducted=False, tax_deducted=False,
        financing_deducted=False, fx_changes_modeled=False,
        rounding_or_lot_grid_applied=False, liquidation_modeled=False,
        broker_leverage_verified=False, actual_position_size_known=False,
        required_leverage_min_x=min(leverage),required_leverage_max_x=max(leverage),
        totals=totals)


def export():
    h=ranges()
    data,provenance=h.read_inputs()
    profile_path=Path(provenance["profile"])
    profile_bytes=profile_path.read_bytes()
    if hashlib.sha256(profile_bytes).hexdigest()!=provenance["profile_sha256"]:
        raise ValueError("Saved profile changed")
    profile=json.loads(profile_bytes)
    plan=account_plan(profile)
    if hashlib.sha256((OUT/"contract.json").read_bytes()).hexdigest()!=CONTRACT_SHA:
        raise ValueError("Frozen equation changed")
    with (OUT/"selections.csv").open(encoding="utf-8",newline="") as stream:
        audit=list(csv.DictReader(stream))
    def chosen(segment):
        return [r for r in audit if r["segment"]==segment and r["policy"]=="equation"
            and r["mode"]=="one_at_a_time" and r["accepted"]=="True"]
    selected=chosen("full_explored_period")
    later={r["number"] for r in chosen("later_explored_segment")}
    if len(selected)!=23 or len({r["number"] for r in selected})!=23:
        raise ValueError("Unexpected selected cohort")
    by_id={r["number"]:r for r in data["hypothetical"]["rows"]}
    candle_by_time={r["timestamp"]:r for r in data["bars"]}
    outcomes={"TP1_TP2":"Win: TP2","TP1_BE_STOP":"Win: TP1 then runner stop","STOPPED":"Loss: initial SL"}
    result=[]
    last_ending_pos=-1
    for item in selected:
        row=by_id[item["number"]]
        candle=candle_by_time[row["timestamp"]]
        if candle["close"]!=row["entry"]:
            raise ValueError("Hypothetical entry differs from its recorded candle close")
        if item["timestamp"]!=row["timestamp"] or float(item["saved_gross_r"])!=row["gross_r"]:
            raise ValueError("Selection audit differs from saved label")
        pos=int(item["pos"])
        if pos<=last_ending_pos:
            raise ValueError("Selected labels overlap")
        last_ending_pos=pos+row["duration"]
        close=datetime.fromisoformat(row["timestamp"].rstrip("Z"))+timedelta(hours=4)
        if close.isoformat()+"Z"!=row["known_at"]:
            raise ValueError("Entry close clock mismatch")
        result.append(dict(id=row["number"],later_segment=row["number"] in later,
            entry_candle_utc=row["timestamp"],entry_close_utc=row["known_at"],
            candle_open_usdt=candle["open"],candle_close_usdt=candle["close"],
            entry_usdt=row["entry"],initial_sl_usdt=row["sl"],tp1_usdt=row["tp1"],tp2_usdt=row["tp2"],
            saved_price_risk_distance=float(row["raw"]["risk_distance"]),
            outcome=outcomes[row["outcome"]],saved_outcome=row["outcome"],gross_r=row["gross_r"],
            account_A_planned_investment_inr=plan["A"]["planned_investment_inr"],
            account_B_planned_investment_inr=plan["B"]["planned_investment_inr"]))
    counts=dict(Counter(r["saved_outcome"] for r in result))
    cash_model=add_return_illustration(result,plan,profile["capital_management"])
    report=dict(status="DECLARED_MARGIN_AND_FIXED_RISK_RETURN_ILLUSTRATION",economic_claims_allowed=False,
        account_plan=plan,return_illustration=cash_model,actual_broker_balance_verified=False,
        source_profile=provenance["profile"],source_profile_sha256=provenance["profile_sha256"],
        provenance={**provenance, "contract_sha256":CONTRACT_SHA,
            "selection_audit_sha256":hashlib.sha256((OUT/"selections.csv").read_bytes()).hexdigest(),
            "sizing_authority_sha256":hashlib.sha256((ROOT/"src/core/position_sizing.py").read_bytes()).hexdigest(),
            "exporter_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        selected=23,later_selected=len(later),outcomes=counts,rows=result,
        broker_position_size=None,required_margin=None,money_pnl=None,costs=None,
        sizing_limitations=["Planned investment = declared 10% fraction of each saved account capital",
            "Account B allocation matches saved explicit per_trade_investment_inr",
            "User clarified allocation as margin; full maximum SL risk is an explicit illustration, not measured execution",
            "Saved profile has no BTCUSD/BTCUSDT instrument specification or measured BTC costs",
            "Existing CapitalCurve uses risk_pct_per_trade; no claim that it implements fixed-investment sizing for these labels",
            "USDT prices are not substituted for a broker CFD. Cash illustration uses saved R; leverage is diagnostic, not a verified broker limit. Costs/tax/financing/FX and lot-grid effects remain unmodeled",
            "All outcomes remain frozen gross barrier hypotheses; not executed trades"])
    return report


def render(report):
    h=ranges()
    accounts=[dict(account=k,**v) for k,v in report["account_plan"].items()]
    display=[]
    for r in report["rows"]:
        row=dict(r)
        for key in ("candle_open_usdt","candle_close_usdt","entry_usdt","initial_sl_usdt","tp1_usdt","tp2_usdt"):
            row[key]=f"{r[key]:,.2f}"
        display.append(row)
    totals=[dict(account=key,**t) for key,t in report["return_illustration"]["totals"].items()]
    total_table=h.html_table(totals,[('account','Account'),('starting_capital_inr','Starting INR'),
        ('fixed_margin_per_trade_inr','Margin per trade INR'),('fixed_sl_risk_inr','SL risk per trade INR'),
        ('gross_winning_pnl_inr','Winning P/L INR'),('gross_losing_pnl_inr','Losing P/L INR'),
        ('total_gross_pnl_inr','Total gross P/L INR'),('illustrative_ending_capital_inr','Illustrative ending INR'),
        ('simple_return_on_starting_capital_pct','Gross return %')])
    return f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Equation trades - margin, SL risk and illustrative returns</title><style>body{{font:14px system-ui;background:white;color:#111;max-width:1550px;padding:25px 15px;margin:auto}}h1{{font-size:23px}}h2{{font-size:18px}}p{{line-height:1.6}}.scroll{{overflow:auto;max-height:75vh;border:1px solid #ddd}}table{{border-collapse:collapse;width:100%;font:12px monospace}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #ddd;white-space:nowrap}}th{{position:sticky;top:0;background:#111;color:white}}pre{{white-space:pre-wrap;font:11px monospace;overflow-wrap:anywhere}}</style></head><body>
<h1>23 equation-selected hypothetical longs: outcomes, margin and gross returns</h1>
<p>Saved equation ACCUMULATION-FVG-WICK-001. Account settings recovered from the sealed study profile. Allocations below are your saved plan, not a verified current broker balance or a historical fill.</p>
{h.html_table(accounts,[('account','Account'),('label','Saved label'),('capital_inr','Capital INR'),('allocation_fraction','Allocation fraction'),('planned_investment_inr','Planned margin INR per example')])}
<p><b>Account A: INR 100,000 margin and INR 30,000 target risk at SL. Account B: INR 10,000 margin and INR 3,000 target risk at SL.</b> This illustration uses the full saved 30%-of-margin loss budget on every trade, fixed from starting capital; no compounding. It does not establish an actual broker-approved position for these hypothetical rows.</p>
<h2>Total illustrative gross return</h2>{total_table}
<p>Total gross P/L includes the seven losing trades. It excludes fees, financing, tax, slippage, lot rounding and FX changes. Ending capital means starting capital plus this illustrative P/L; it does not sum repeatedly recycled margin.</p>
<p>To consume the full SL budget at the recorded price distances, implied leverage ranges from {report['return_illustration']['required_leverage_min_x']:.2f}x to {report['return_illustration']['required_leverage_max_x']:.2f}x. The broker's limits and liquidation constraints are unverified. A leverage cap or lot grid would change the risk and money results.</p>
<p><a href="../../results/research/accumulation_long_equation_check_20261020/investment_table.csv">Download complete table CSV</a> · <a href="../../results/research/accumulation_long_equation_check_20261020/investment_report.json">Report JSON</a> · <a href="2026-10-20_accumulation-long-equation-check.html">Frozen equation check</a></p>
<p>Prices are USDT; planned investment is INR. Entry candle UTC is the H4 opening time; Entry close UTC is its closing/activation time. Candle open and Candle close are recorded prices in USDT; the hypothetical entry equals the closing price. Later segment = true marks the 11 later examples. Initial SL is before runner adjustment. TP2 win = +1.50R; TP1 then runner stop = +0.75R; initial SL = -1R. Gross only.</p>
{h.html_table(display,[('id','H#'),('later_segment','Later'),('entry_candle_utc','Entry candle UTC'),('entry_close_utc','Entry close UTC'),('candle_open_usdt','Candle open USDT'),('candle_close_usdt','Candle close USDT'),('entry_usdt','Entry USDT'),('initial_sl_usdt','Initial SL USDT'),('tp1_usdt','TP1 USDT'),('tp2_usdt','TP2 USDT'),('outcome','Outcome'),('gross_r','Gross R'),('account_A_planned_investment_inr','A: margin INR'),('A_illustrative_gross_pnl_inr','A: gross P/L INR'),('account_B_planned_investment_inr','B: margin INR'),('B_illustrative_risk_at_sl_inr','B: SL risk INR'),('B_illustrative_gross_pnl_inr','B: gross P/L INR'),('B_illustrative_margin_plus_pnl_inr','B: margin + P/L INR'),('illustrative_required_leverage_x','Required leverage x')])}
<h2>What the money columns mean</h2><p>The user clarified margin with leverage and SL risk. The illustration sets risk = 30% of that margin and gross P/L = saved gross R times that risk budget. Actual broker position size, required margin and realized monetary P/L remain uncomputed: BTC contract size, lot grid, allowed leverage and costs are undeclared in this profile. The 23 outcomes and gross R are unchanged.</p>
<details><summary>Provenance and sizing limits</summary><pre>{h.escape(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))}</pre></details>
</body></html>"""


def main():
    report=export()
    (OUT/"investment_report.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    with (OUT/"investment_table.csv").open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(report["rows"][0]))
        writer.writeheader()
        writer.writerows(report["rows"])
    PAGE.write_text(render(report),encoding="utf-8")
    print(json.dumps(dict(accounts=report["account_plan"],selected=report["selected"],
        outcomes=report["outcomes"],cash_illustration=report["return_illustration"],html=str(PAGE)),indent=2))


if __name__=="__main__":
    main()
