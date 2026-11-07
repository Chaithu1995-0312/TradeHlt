"""Results page for the research route (EPIC-87 / STORY-87.6 and STORY-87.9).

Reads the `evidence.jsonl` written beside every route report and renders ONE self-contained HTML page: one row per
executed cell (a trial), with its trades, net R, the matched controls, the Account refusals and the risk figures.
Information only: it states no economic claim and proposes no rule, sizing or config (CLAUDE.md 6.5).

Rules:
- one row per execution, never a merge of executions: an exploration run and a holdout shot of the same cell stay
  separate rows, each tagged with its validation mode and report status;
- an INCOMPLETE_* report is shown as such, never as a clean result;
- a figure the evidence does not hold is shown as "-" (it is null in the rows), never as 0.

Run: python -m research.route_results_page --out HtmlArtifacts/epic87_results.html
"""
from __future__ import annotations

import argparse
import html
import json
from datetime import datetime, timezone
from pathlib import Path

from .route_evidence import EVIDENCE_NAME, read_evidence, risk_summary

DEFAULT_ROOT = Path("results") / "research_execution"


def collect(root) -> dict:
    """execution_id -> evidence rows, for every execution folder under `root` that has an evidence file."""
    found = {}
    for path in sorted(Path(root).glob(f"*/{EVIDENCE_NAME}")):
        rows = read_evidence(path)
        if rows:
            found[rows[0]["execution_id"]] = rows
    return found


def _num(value, digits=3, signed=True):
    if value is None:
        return "-"
    return f"{value:+.{digits}f}" if signed else f"{value:.{digits}f}"


def cell_summary(rows: list) -> dict:
    """One execution's figures, joined from its evidence rows (risk_summary + the trades' net R)."""
    (group,) = risk_summary(rows)["groups"]          # one execution is one trial, hence one group
    trades = [r for r in rows if r["kind"] == "trade"]
    net = [r["pnl_rr_net"] for r in trades if r["pnl_rr_net"] is not None]
    trial = rows[0]["trial"]
    stamps = [r["bar_time"]["decision_bar"]["bar_open_utc"] for r in trades]
    return {**group, "execution_id": rows[0]["execution_id"], "validation": trial.get("validation"),
            "report_status": trial["report_status"], "clock_id": trial.get("clock_id"),
            "mean_net_r": (sum(net) / len(net)) if net else None,
            "first_decision_bar_utc": min(stamps, default=None), "last_decision_bar_utc": max(stamps, default=None)}


def _controls_cells(controls) -> list:
    if not controls or controls.get("status") != "COMPLETED":
        reason = (controls or {}).get("reason") or (controls or {}).get("status") or "no controls"
        return ["-", "-", "-", html.escape(str(reason))]
    random = controls.get("random_entry") or {}
    every = controls.get("every_bar_same_side") or {}
    strategy = controls.get("strategy") or {}
    return [_num(random.get("strategy_percentile"), 0, signed=False), _num(every.get("mean_r")),
            _num(strategy.get("mean_net_minus_passive_r")), ""]


def render(executions: dict, *, generated_at: str | None = None) -> str:
    cells = sorted((cell_summary(rows) for rows in executions.values()),
                   key=lambda c: (c["validation"] or "", c["timeframe"], c["strategy_id"], c["direction"], c["execution_id"]))
    stamp = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    body = []
    for c in cells:
        controls = _controls_cells(c["controls"])
        flag = "" if c["report_status"] == "COMPLETED" else f' <span class="bad">{html.escape(c["report_status"])}</span>'
        body.append(
            "<tr>"
            f'<td class="mono">{html.escape(c["strategy_id"])} {html.escape(c["direction"])}</td>'
            f'<td>{html.escape(c["timeframe"])}</td><td>{html.escape(str(c["validation"]))}{flag}</td>'
            f'<td class="num">{c["trades"]}</td><td class="num">{_num(c["mean_net_r"])}</td>'
            f'<td class="num">{controls[0]}</td><td class="num">{controls[1]}</td><td class="num">{controls[2]}</td>'
            f'<td class="num">{c["refusals"]}</td><td>{html.escape(json.dumps(c["refusals_by_reason"], sort_keys=True)) if c["refusals_by_reason"] else "-"}</td>'
            f'<td class="num">{c["days_stopped_by_daily_cap"]}</td><td class="num">{c["days_booked_over_cap"]}</td>'
            f'<td class="num">{_num(c["max_daily_loss_pct_booked"], 2, signed=False)}</td><td class="num">{c["longest_losing_streak"]}</td>'
            f'<td class="num">{c["stops_widened_by_risk_floor"]}</td><td class="num">{c["rows_with_missing_fields"]}</td>'
            f'<td class="mono small">{html.escape(c["first_decision_bar_utc"] or "-")}<br>{html.escape(c["last_decision_bar_utc"] or "-")}</td>'
            f'<td class="mono small">{html.escape(c["execution_id"][:12])}<br>{html.escape(str(c["clock_id"]))}</td>'
            f'<td class="small">{controls[3]}</td></tr>')
    completed = sum(c["report_status"] == "COMPLETED" for c in cells)
    traded = sum(c["trades"] > 0 for c in cells)
    head = ("<thead><tr><th>Cell</th><th>TF</th><th>Validation</th><th>Trades</th><th>Mean net R</th>"
            "<th>Random-entry pctile</th><th>Every-bar mean R</th><th>Net minus same-entry passive R</th>"
            "<th>Refusals</th><th>By reason</th><th>Days stopped by cap</th><th>Days over cap</th>"
            "<th>Max daily loss %</th><th>Longest losing streak</th><th>Stops widened</th><th>Rows with missing</th>"
            "<th>First / last decision bar (UTC)</th><th>Execution / clock</th><th>Controls note</th></tr></thead>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EPIC-87 results by cell</title>
<style>
:root {{ --bg:#f4f5f2; --panel:#fff; --ink:#1d2320; --muted:#5d6762; --line:#d9ddd7; --bad:#b3261e; color-scheme: light dark; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#131815; --panel:#1b221e; --ink:#e6ebe7; --muted:#9aa59f; --line:#2f3a34; --bad:#f08a82; }} }}
body {{ margin:0; background:var(--bg); color:var(--ink); font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; }}
.wrap {{ max-width:1500px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:22px; margin:0 0 4px; }} .note {{ color:var(--muted); max-width:90ch; }}
.scroll {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:6px; }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }}
th,td {{ padding:6px 8px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; white-space:nowrap; }}
th {{ position:sticky; top:0; background:var(--panel); color:var(--muted); font-weight:600; }}
.num {{ text-align:right; font-variant-numeric:tabular-nums; }} .mono {{ font-family:ui-monospace,Consolas,monospace; }}
.small {{ font-size:12px; color:var(--muted); }} .bad {{ color:var(--bad); font-weight:600; }}
</style></head><body><div class="wrap">
<h1>EPIC-87 results by cell</h1>
<p class="note">Generated {html.escape(stamp)} from the evidence file beside each research-route report. {len(cells)} executions
({completed} COMPLETED, {len(cells) - completed} not), {traded} with at least one trade. One row is one execution; an exploration run and a
holdout shot of the same cell are separate rows. Information only: no economic claim, no sizing or config proposal. A cell needs at
least 30 train trades to advance, and a positive mean over fewer is not evidence. "-" means the evidence does not hold the figure (it is
null in the rows, never a zero). Controls: the strategy's percentile among 100 random-entry draws, the every-bar same-side mean R, and
the strategy's net R minus the passive R of the same entries.</p>
<div class="scroll"><table>{head}<tbody>
{chr(10).join(body)}
</tbody></table></div>
</div></body></html>
"""


def write_page(out, root=DEFAULT_ROOT) -> Path:
    """Write the page; refuses to overwrite a path that is not an earlier results page."""
    out = Path(out)
    if out.exists() and "<title>EPIC-87 results by cell</title>" not in out.read_text(encoding="utf-8", errors="replace"):
        raise ValueError(f"{out} exists and is not a results page; refusing to overwrite")
    out.write_text(render(collect(root)), encoding="utf-8", newline="\n")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    print(write_page(args.out, args.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
