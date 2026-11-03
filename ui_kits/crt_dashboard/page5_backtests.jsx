// Page 5 — Backtests / Backtest Lab
// Every number comes from ONE backtest run (top-bar run selector), optionally
// filtered to a Period, via /api/backtest_lab (src/control_plane/backtest_lab_api.py).
// "Run Backtest" cuts the Period out of the instrument's corpus and starts a
// backtest_v2 job (POST /api/backtest_lab/run), then selects the new run.

const BL_MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const BL_TABS = ["Overview","Trades","Stats","Walk Forward","Monte Carlo","Regime Analysis","Parameters"];

function blNum(v, d = 2, suffix = "") {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return (+v).toFixed(d) + suffix;
}
function blSigned(v, d = 2, suffix = "") {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return (v > 0 ? "+" : "") + (+v).toFixed(d) + suffix;
}
function blTone(v) { return v == null ? "num" : v > 0 ? "pos" : v < 0 ? "neg" : "num"; }
function blTs(s) { return s ? s.slice(0, 16).replace("T", " ") : "—"; }

function BlNote({ children, tone }) {
  const c = tone === "warn" ? "#facc15" : tone === "err" ? "#ef4444" : "var(--text-muted)";
  return <div style={{ fontSize: 11, color: c, margin: "6px 0 10px" }}>{children}</div>;
}

function BlGroupTable({ rows, keyLabel }) {
  if (!rows || !rows.length) return <BlNote>No trades in this period.</BlNote>;
  return (
    <table className="dt">
      <thead><tr><th>{keyLabel}</th><th>Trades</th><th>Win rate</th><th>Profit factor</th><th>Sum R</th><th>Avg R</th></tr></thead>
      <tbody>
        {rows.map(r => (
          <tr key={r.key}>
            <td><span className="tag normal" style={{ fontSize: 11 }}>{r.key}</span></td>
            <td className="mono">{r.trades}</td>
            <td className="mono">{blNum(r.win_rate_pct, 1, "%")}</td>
            <td className="mono">{blNum(r.profit_factor, 2)}</td>
            <td className={`mono ${blTone(r.sum_r)}`}>{blSigned(r.sum_r)}</td>
            <td className={`mono ${blTone(r.avg_r)}`}>{blSigned(r.avg_r)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BlKv({ rows }) {
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
      <tbody>
        {rows.map(([k, v]) => (
          <tr key={k} style={{ borderBottom: "1px solid #1d2f42" }}>
            <td style={{ padding: "6px 8px", color: "var(--text-muted)" }}>{k}</td>
            <td style={{ padding: "6px 8px", textAlign: "right", fontFamily: "monospace", color: "var(--text-primary)", wordBreak: "break-all" }}>{v}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BlMonthly({ rows }) {
  if (!rows || !rows.length) return <BlNote>No trades in this period.</BlNote>;
  const maxAbs = Math.max(...rows.flatMap(r => r.cells.filter(c => c != null).map(Math.abs)), 0.0001);
  const bg = (v) => {
    if (v == null) return "transparent";
    const a = (0.18 + Math.min(1, Math.abs(v) / maxAbs) * 0.65).toFixed(2);
    return v >= 0 ? `rgba(34,197,94,${a})` : `rgba(239,68,68,${a})`;
  };
  return (
    <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: 2, fontSize: 10, tableLayout: "fixed" }}>
      <thead><tr><th style={{ width: 34 }}></th>{BL_MONTHS.map(m => <th key={m} style={{ color: "var(--text-muted)", fontWeight: 400 }}>{m}</th>)}</tr></thead>
      <tbody>
        {rows.map(r => (
          <tr key={r.year}>
            <td style={{ color: "var(--text-muted)" }}>{r.year}</td>
            {r.cells.map((c, i) => (
              <td key={i} title={c == null ? "no trades" : `${r.year}-${BL_MONTHS[i]}: ${blSigned(c)}R`}
                  style={{ background: bg(c), border: c == null ? "1px solid #1d2f42" : "none", borderRadius: 2,
                           textAlign: "center", padding: "6px 0", color: "var(--text-primary)", fontWeight: 600 }}>
                {c == null ? "" : blSigned(c, 1)}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BlFunnel({ funnel }) {
  const entries = Object.entries((funnel && funnel.state_distribution) || {});
  if (!entries.length) return <BlNote>This run recorded no state distribution.</BlNote>;
  const max = Math.max(...entries.map(e => e[1]), 1);
  return (
    <div>
      {entries.map(([k, v]) => (
        <div key={k} style={{ display: "grid", gridTemplateColumns: "120px 1fr 70px", alignItems: "center", gap: 8, fontSize: 11, margin: "4px 0" }}>
          <span style={{ color: "var(--text-muted)" }}>{k}</span>
          <div style={{ background: "#13223a", borderRadius: 2, height: 10 }}>
            <div style={{ width: `${Math.max(1, v / max * 100)}%`, background: "var(--action-primary)", height: 10, borderRadius: 2 }} />
          </div>
          <span className="mono" style={{ textAlign: "right" }}>{v.toLocaleString()}</span>
        </div>
      ))}
      <BlNote>Bars spent in each CRT state · {funnel.scope}</BlNote>
    </div>
  );
}

function BacktestsPage({ activeSub, selectedInstrument, runs, selectedRun, setSelectedRun, refreshRuns }) {
  const [activeSubTab, setActiveSubTab] = React.useState("Overview");
  React.useEffect(() => { setActiveSubTab(({WalkForward:"Walk Forward",MonteCarlo:"Monte Carlo",StressTests:"Stats",BacktestTrades:"Trades",BacktestStats:"Stats",RegimeAnalysis:"Regime Analysis",Parameters:"Parameters"})[activeSub] || "Overview"); }, [activeSub]);
  const [options, setOptions]   = React.useState(null);
  const [data, setData]         = React.useState(null);
  const [loading, setLoading]   = React.useState(false);
  const [error, setError]       = React.useState(null);
  const [period, setPeriod]     = React.useState({ start: "", end: "" });
  const [modelSet, setModelSet] = React.useState("calibrated");
  const [mode, setMode]         = React.useState("Standard");
  const [job, setJob]           = React.useState(null);   // {id, status, slice, warnings, error, knownRuns}

  // Options (strategies / model sets / corpus range) per instrument.
  React.useEffect(() => {
    if (!selectedInstrument) return;
    setOptions(null);
    window.ApiClient.fetchBacktestLabOptions(selectedInstrument)
      .then(setOptions).catch(e => setError(String(e)));
  }, [selectedInstrument]);

  // A new run resets the Period to that run's own range.
  React.useEffect(() => { setPeriod({ start: "", end: "" }); }, [selectedInstrument, selectedRun]);

  // Run payload for (instrument, run, period).
  React.useEffect(() => {
    if (!selectedInstrument || !selectedRun) { setData(null); return; }
    setLoading(true); setError(null);
    window.ApiClient.fetchBacktestLab(selectedInstrument, selectedRun, period.start, period.end)
      .then(d => {
        setData(d);
        if (!d.ok) setError(d.error || "failed to load run");
        if (d.ok && d.run && d.run.model_set) setModelSet(d.run.model_set);
      })
      .catch(e => { setData(null); setError(String(e)); })
      .finally(() => setLoading(false));
  }, [selectedInstrument, selectedRun, period.start, period.end]);

  // Poll a launched job until it ends, then pick up the run it wrote.
  React.useEffect(() => {
    if (!job || !job.id || !["queued", "running"].includes(job.status)) return;
    const t = setInterval(() => {
      window.ApiClient.fetchJob(job.id).then(d => {
        const st = (d.run || {}).status;
        if (!st || st === job.status) return;
        if (st === "succeeded") {
          refreshRuns().then(list => {
            const fresh = list.find(r => !job.knownRuns.includes(r.run_id));
            setJob(j => ({ ...j, status: st, newRun: fresh ? fresh.run_id : null }));
            if (fresh) setSelectedRun(fresh.run_id);
          });
        } else {
          setJob(j => ({ ...j, status: st, error: st === "failed" ? `exit ${(d.run || {}).exit_code}; see ${((d.run || {}).log_paths || {}).combined || "job log"}` : j.error }));
        }
      }).catch(() => {});
    }, 5000);
    return () => clearInterval(t);
  }, [job && job.id, job && job.status]);

  const run       = (data && data.ok && data.run) || {};
  const k         = (data && data.ok && data.kpis) || {};
  const sk        = data && data.summary_kpis;
  const strategies = (options && options.strategies) || [];
  const strategy  = run.config_version || (options && options.active_version) || "";
  const launchable = !!(options && strategy === options.active_version);
  const pStart    = period.start || (data && data.period && data.period.start) || "";
  const pEnd      = period.end   || (data && data.period && data.period.end)   || "";

  function onStrategy(cv) {
    // Strategy = config version: jump to that config's newest run.
    const r = (runs || []).find(x => x.metrics && x.metrics.config_version === cv);
    if (r) setSelectedRun(r.run_id);
    else setError(`no ${selectedInstrument} run recorded for ${cv} yet — use Run Backtest to create one`);
  }

  function onMode(m) {
    setMode(m);
    if (m === "Walk Forward") setActiveSubTab("Walk Forward");
  }

  function onRun() {
    if (!launchable || !pStart || !pEnd) return;
    const days = Math.round((new Date(pEnd) - new Date(pStart)) / 86400000) + 1;
    const warnDays = (options && options.long_period_warn_days) || 183;
    const msg = `Start a backtest?\n\nInstrument: ${selectedInstrument}\nStrategy: ${strategy}\n` +
      `Model Set: ${modelSet}\nPeriod: ${pStart} → ${pEnd} (${days} days)\n` +
      (days > warnDays ? `\nWarning: long periods write hundreds of MB of logs.\n` : "") +
      `\nThe period is cut from ${(options && options.corpus && options.corpus.path) || "the corpus"} (plus warmup bars).`;
    if (!window.confirm(msg)) return;
    const knownRuns = (runs || []).map(r => r.run_id);
    setJob({ status: "submitting", knownRuns });
    window.ApiClient.launchBacktest({ instrument: selectedInstrument, start: pStart, end: pEnd, model_set: modelSet, strategy })
      .then(d => {
        if (!d.ok) { setJob({ status: "refused", error: d.error, knownRuns }); return; }
        setJob({ id: d.job.run_id, status: d.job.status, slice: d.slice, warnings: d.warnings, knownRuns });
      })
      .catch(e => setJob({ status: "failed", error: String(e), knownRuns }));
  }

  const eqVals = data && data.ok ? [0, ...data.equity.map(e => e.cum_r)] : [];
  const ddVals = data && data.ok ? [0, ...data.equity.map(e => e.dd_r)] : [];
  const eqLabels = data && data.ok && data.equity.length
    ? [pStart.slice(0, 7), data.equity[data.equity.length - 1].ts.slice(0, 7)] : [];
  const trades = (data && data.ok && data.trades) || [];
  const st = (data && data.ok && data.stats) || {};
  const bd = (data && data.ok && data.breakdowns) || {};
  const wf = (data && data.ok && data.walk_forward) || { rows: [] };
  const mc = (data && data.ok && data.monte_carlo) || {};
  const prm = (data && data.ok && data.parameters) || {};
  const busy = job && ["submitting", "queued", "running"].includes(job.status);

  const labelStyle = { fontSize: 11, display: "block", marginBottom: 4 };

  return (
    <div>
      <div className="page-header">
        <div>
          <div className="page-title">Backtests / Backtest Lab</div>
          <div className="page-sub">
            Strategy Backtesting · Walk Forward · Robustness · Regime Analysis
            {selectedInstrument && <span style={{ marginLeft: 8, color: "var(--accent)" }}>· {selectedInstrument}</span>}
            {data && data.ok && <span className="mono" style={{ marginLeft: 8, color: "var(--text-muted)" }}>· {data.run_id}</span>}
          </div>
        </div>
      </div>

      {/* ── Controls row ─────────────────────────────────────────────────── */}
      <div className="row" style={{ gridTemplateColumns: "1.3fr 0.9fr 1.6fr 0.9fr 0.8fr", marginBottom: 4 }}>
        <div>
          <label className="muted" style={labelStyle}>Strategy</label>
          <select className="select" value={strategy} onChange={e => onStrategy(e.target.value)}>
            {strategies.length === 0 && <option value="">—</option>}
            {strategies.map(s => (
              <option key={s.config_version} value={s.config_version}>
                {s.config_version} · {s.n_runs} run{s.n_runs === 1 ? "" : "s"}{s.launchable ? " · active" : " · view only"}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="muted" style={labelStyle}>Model Set</label>
          <select className="select" value={modelSet} onChange={e => setModelSet(e.target.value)}>
            {((options && options.model_sets) || ["calibrated", "static"]).map(m => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div>
          <label className="muted" style={labelStyle}>Period</label>
          <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <input className="input" type="date" value={pStart} onChange={e => setPeriod(p => ({ ...p, start: e.target.value }))} />
            <span className="muted">→</span>
            <input className="input" type="date" value={pEnd} onChange={e => setPeriod(p => ({ ...p, end: e.target.value }))} />
          </div>
        </div>
        <div>
          <label className="muted" style={labelStyle}>Mode</label>
          <select className="select" value={mode} onChange={e => onMode(e.target.value)}>
            <option>Standard</option><option>Walk Forward</option>
          </select>
        </div>
        <div style={{ display: "flex", alignItems: "flex-end" }}>
          <button className="btn warning" style={{ width: "100%", padding: "8px 12px", opacity: launchable && !busy ? 1 : 0.5 }}
                  disabled={!launchable || busy || !pStart || !pEnd}
                  title={launchable ? "Cut this period from the corpus and run backtest_v2"
                                    : `Only the active config (${options && options.active_version}) can be backtested`}
                  onClick={onRun}>
            {busy ? "Running…" : "Run Backtest"}
          </button>
        </div>
      </div>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginBottom: 8 }}>
        <BlNote>
          Model Set of this run: <span className="mono">{run.model_set || "not recorded"}</span>
          {" · "}run range <span className="mono">{run.walked_range ? run.walked_range.join(" → ") : "—"}</span>
          {run.walked_range_source && <span> ({run.walked_range_source})</span>}
          {data && data.ok && data.period.filtered && <span> · showing {k.n_trades} of {data.period.trades_in_run} trades</span>}
        </BlNote>
        {job && (
          <BlNote tone={job.status === "failed" || job.status === "refused" ? "err" : "warn"}>
            Backtest job: <b>{job.status}</b>
            {job.slice && <span> · {job.slice.rows.toLocaleString()} bars ({job.slice.first_utc} → {job.slice.last_utc})</span>}
            {job.newRun && <span> · new run selected</span>}
            {job.error && <span> · {job.error}</span>}
            {(job.warnings || []).map(w => <span key={w}> · {w}</span>)}
          </BlNote>
        )}
      </div>

      {!selectedRun && <BlNote tone="warn">Select a run in the top bar to load its results.</BlNote>}
      {error && <BlNote tone="err">{error}</BlNote>}
      {loading && <BlNote>Loading…</BlNote>}
      {data && data.ok && data.small_sample && (
        <BlNote tone="warn">Only {k.n_trades} trade{k.n_trades === 1 ? "" : "s"} — every ratio below is a small-sample number, not evidence of an edge.</BlNote>
      )}

      {/* ── KPI strip ────────────────────────────────────────────────────── */}
      <div className="kpis" style={{ gridTemplateColumns: "repeat(6, 1fr)" }}>
        <Kpi label="Total PnL (R)" tone={blTone(k.total_r)} value={blSigned(k.total_r)} sub={`${k.n_trades ?? "—"} trades · E ${blSigned(k.expectancy_r)}R`} />
        <Kpi label="CAGR" tone={blTone(k.cagr_pct)} value={blSigned(k.cagr_pct, 2, "%")}
             sub={sk && sk.annualized_return_pct != null ? `summary ${blSigned(sk.annualized_return_pct, 2, "%")}` : "account capital"} />
        <Kpi label="Win Rate" tone="num" value={blNum(k.win_rate_pct, 1, "%")} />
        <Kpi label="Profit Factor" tone="num" value={blNum(k.profit_factor, 2)} />
        <Kpi label="Max DD (R)" tone="neg" value={k.max_dd_r ? "-" + blNum(k.max_dd_r) : blNum(k.max_dd_r)} />
        <Kpi label="Sharpe" tone="num" value={blNum(k.sharpe_per_trade, 2)} sub="per trade (mean R / sd R)" />
      </div>

      {/* ── Sub-tab bar ──────────────────────────────────────────────────── */}
      <div className="tabs" style={{ marginBottom: 12 }}>
        {BL_TABS.map(t => (
          <span key={t} className={`tab${activeSubTab === t ? " active" : ""}`} onClick={() => setActiveSubTab(t)} style={{ cursor: "pointer" }}>{t}</span>
        ))}
      </div>

      {data && data.ok && activeSubTab === "Overview" && (
        <div>
          <div className="row" style={{ gridTemplateColumns: "1fr 1fr 1.4fr" }}>
            <div className="card">
              <div className="card-title">Equity Curve (R)</div>
              {data.equity.length
                ? <LineChart values={eqVals} height={170} xLabels={eqLabels} color="#facc15" areaFill="#facc15" />
                : <BlNote>No trades in this period.</BlNote>}
              <BlNote>cumulative net R, one point per trade</BlNote>
            </div>
            <div className="card">
              <div className="card-title">Drawdown (R)</div>
              {data.equity.length
                ? <DrawdownChart values={ddVals} height={170} color="#ef4444" />
                : <BlNote>No trades in this period.</BlNote>}
              <BlNote>distance below the running peak</BlNote>
            </div>
            <div className="card">
              <div className="card-title">Monthly Returns (R)</div>
              <BlMonthly rows={data.monthly} />
            </div>
          </div>
          <div className="row" style={{ gridTemplateColumns: "1fr 1fr", marginTop: 12 }}>
            <div className="card">
              <div className="card-title">CRT State Funnel</div>
              <BlFunnel funnel={data.funnel} />
            </div>
            <div className="card">
              <div className="card-title">Run</div>
              <BlKv rows={[
                ["Config version", run.config_version || "—"],
                ["Candles walked", run.total_candles != null ? run.total_candles.toLocaleString() : "—"],
                ["Setups / approved / rejected", `${run.total_setups ?? "—"} / ${run.approved_trades ?? "—"} / ${run.rejected_trades ?? "—"}`],
                ["Rejection reasons", Object.keys(data.funnel.rejection_reasons || {}).length
                  ? Object.entries(data.funnel.rejection_reasons).map(([r, n]) => `${r}: ${n}`).join(", ") : "none"],
                ["Config dump", run.config_dump || "not recorded"],
              ]} />
            </div>
          </div>
        </div>
      )}

      {data && data.ok && activeSubTab === "Trades" && (
        <div className="card" style={{ overflowX: "auto" }}>
          <table className="dt">
            <thead>
              <tr><th>#</th><th>Opened</th><th>Closed</th><th>Dir</th><th>Entry</th><th>Exit</th><th>SL</th><th>TP1</th><th>TP2</th>
                  <th>PnL (R)</th><th>Exit reason</th><th>Session</th><th>Regime</th><th>Bars</th></tr>
            </thead>
            <tbody>
              {trades.length === 0 ? (
                <tr><td colSpan={14} style={{ textAlign: "center", color: "var(--text-muted)", padding: 16 }}>No trades in this period</td></tr>
              ) : trades.map((t, i) => (
                <tr key={t.trade_id || i}>
                  <td className="muted">{i + 1}</td>
                  <td className="mono">{blTs(t.opened_at)}</td>
                  <td className="mono">{blTs(t.closed_at)}</td>
                  <td className={t.direction === "LONG" ? "mono pos" : "mono neg"}>{t.direction || "—"}</td>
                  <td className="mono">{blNum(t.entry_fill)}</td>
                  <td className="mono">{blNum(t.exit_fill)}</td>
                  <td className="mono">{blNum(t.sl)}</td>
                  <td className="mono">{blNum(t.tp1)}</td>
                  <td className="mono">{blNum(t.tp2)}</td>
                  <td className={`mono ${blTone(t.r)}`}>{blSigned(t.r)}</td>
                  <td className="muted" style={{ fontSize: 11 }}>{t.exit_reason || "—"}</td>
                  <td className="muted">{t.session}</td>
                  <td className="muted">{t.regime}</td>
                  <td className="mono">{t.duration ?? "—"}</td>
                </tr>
              ))}
            </tbody>
            {trades.length > 0 && (
              <tfoot>
                <tr style={{ borderTop: "2px solid #23364e" }}>
                  <td colSpan={9} style={{ padding: "6px 8px", color: "var(--text-muted)", fontSize: 11 }}>
                    {trades.length} trades · {trades.filter(t => t.r > 0).length}W / {trades.filter(t => t.r <= 0).length}L
                  </td>
                  <td className={`mono ${blTone(k.total_r)}`} style={{ fontWeight: 700 }}>{blSigned(k.total_r)}</td>
                  <td colSpan={4}></td>
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      )}

      {data && data.ok && activeSubTab === "Stats" && (
        <div className="row" style={{ gridTemplateColumns: "1fr 1fr" }}>
          <div className="card">
            <div className="card-title">Performance Breakdown</div>
            <BlKv rows={[
              ["Total trades", k.n_trades],
              ["Win rate", blNum(k.win_rate_pct, 1, "%")],
              ["Expectancy (R)", blSigned(k.expectancy_r)],
              ["Avg win (R)", blSigned(st.avg_win_r)],
              ["Avg loss (R)", blSigned(st.avg_loss_r)],
              ["Max consecutive wins", st.max_win_streak],
              ["Max consecutive losses", st.max_loss_streak],
              ["Stop exits", st.stop_exits],
              ["Avg duration (bars)", blNum(st.avg_duration_bars, 1)],
              ...(sk ? [["Summary check (total R / PF / DD)", `${blSigned(sk.total_r)} / ${blNum(sk.profit_factor)} / ${blNum(sk.max_dd_r)}`]] : []),
            ]} />
          </div>
          <div className="card">
            <div className="card-title">By Session</div>
            <BlGroupTable rows={bd.session} keyLabel="Session" />
            <div className="card-title" style={{ marginTop: 14 }}>By Direction</div>
            <BlGroupTable rows={bd.direction} keyLabel="Direction" />
            <div className="card-title" style={{ marginTop: 14 }}>By Exit Reason</div>
            <BlGroupTable rows={bd.exit_reason} keyLabel="Exit" />
          </div>
        </div>
      )}

      {data && data.ok && activeSubTab === "Walk Forward" && (
        <div className="row" style={{ gridTemplateColumns: "1.2fr 1fr" }}>
          <div className="card">
            <div className="card-title">Performance per {wf.unit}</div>
            <BlNote>{wf.note}</BlNote>
            <table className="dt">
              <thead><tr><th>Window</th><th>Trades</th><th>Win rate</th><th>PF</th><th>PnL (R)</th><th>Cum R</th></tr></thead>
              <tbody>
                {wf.rows.map(r => (
                  <tr key={r.window}>
                    <td className="mono">{r.window}</td>
                    <td className="mono">{r.trades}</td>
                    <td className="mono">{blNum(r.win_rate_pct, 1, "%")}</td>
                    <td className="mono">{blNum(r.profit_factor)}</td>
                    <td className={`mono ${blTone(r.sum_r)}`}>{blSigned(r.sum_r)}</td>
                    <td className={`mono ${blTone(r.cum_r_end)}`}>{blSigned(r.cum_r_end)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card">
            <div className="card-title">PnL per {wf.unit} (R)</div>
            <VerticalBars items={wf.rows.filter(r => r.trades > 0).map(r => ({
              value: r.sum_r, label: r.window.slice(-5), color: r.sum_r >= 0 ? "#22c55e" : "#ef4444",
            }))} height={220} />
            <BlNote>{wf.rows.filter(r => r.trades > 0).length} of {wf.rows.length} windows have trades</BlNote>
          </div>
        </div>
      )}

      {data && data.ok && activeSubTab === "Monte Carlo" && (
        <div className="row" style={{ gridTemplateColumns: "1fr 1fr" }}>
          <div className="card">
            <div className="card-title">Bootstrap of trade R ({mc.paths} paths)</div>
            <BlNote tone={mc.insufficient ? "warn" : null}>
              {mc.n_trades} trades resampled with replacement, seed {mc.seed}
              {mc.insufficient && " · fewer than 30 trades: the spread mostly reflects the tiny sample"}
            </BlNote>
            <table className="dt">
              <thead><tr><th>Percentile</th><th>Final PnL (R)</th><th>Max DD (R)</th></tr></thead>
              <tbody>
                {(mc.final_r || []).map((p, i) => (
                  <tr key={p.pct}>
                    <td className="muted">{p.pct}</td>
                    <td className={`mono ${blTone(p.value)}`} style={{ fontWeight: p.pct === "50th" ? 700 : 400 }}>{blSigned(p.value)}</td>
                    <td className="mono neg">-{blNum((mc.max_dd_r[i] || {}).value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <BlNote>Each row is one tail: the 5th row pairs the 5th-percentile final PnL with the 95th-percentile (worst) drawdown.</BlNote>
            <BlNote>P(final PnL &lt; 0) ={blNum(mc.p_final_below_zero != null ? mc.p_final_below_zero * 100 : null, 1, "%")}</BlNote>
          </div>
          <div className="card">
            <div className="card-title">Final PnL percentiles (R)</div>
            <VerticalBars items={(mc.final_r || []).map(p => ({ value: p.value, label: p.pct, color: p.value >= 0 ? "#22c55e" : "#ef4444" }))} height={220} />
          </div>
        </div>
      )}

      {data && data.ok && activeSubTab === "Regime Analysis" && (
        <div className="row" style={{ gridTemplateColumns: "1.2fr 1fr", gap: 14 }}>
          <div className="card">
            <div className="card-title">Performance by Volatility Regime</div>
            <BlGroupTable rows={bd.regime} keyLabel="Regime" />
            <BlNote>regime = the trade's volatility_regime tercile at entry (LOW / NORMAL / HIGH)</BlNote>
          </div>
          <div className="card">
            <div className="card-title">Sum R by Regime</div>
            <VerticalBars items={(bd.regime || []).map(r => ({ value: r.sum_r, label: r.key, color: r.sum_r >= 0 ? "#22c55e" : "#ef4444" }))} height={200} />
          </div>
        </div>
      )}

      {data && data.ok && activeSubTab === "Parameters" && (
        <div className="row" style={{ gridTemplateColumns: "1fr 1fr" }}>
          <div className="card">
            <div className="card-title">Backtest Configuration</div>
            <BlNote>source: {prm.source || "not recorded"}</BlNote>
            <BlKv rows={[
              ["Instrument", selectedInstrument],
              ["Strategy (config version)", run.config_version || "—"],
              ["Model Set (scorer)", run.model_set || "not recorded"],
              ["Run range", run.walked_range ? run.walked_range.join(" → ") : "—"],
              ...Object.entries(prm.backtest || {}).filter(([, v]) => typeof v !== "object").map(([kk, v]) => [kk, String(v)]),
            ]} />
          </div>
          <div className="card">
            <div className="card-title">CLI overrides</div>
            {Object.keys(prm.overrides || {}).length
              ? <BlKv rows={Object.entries(prm.overrides).map(([kk, v]) => [kk, String(v)])} />
              : <BlNote>none recorded</BlNote>}
            <details style={{ marginTop: 12 }}>
              <summary className="muted" style={{ cursor: "pointer", fontSize: 12 }}>CRT engine ({Object.keys(prm.crt_engine || {}).length} keys)</summary>
              <BlKv rows={Object.entries(prm.crt_engine || {}).map(([kk, v]) => [kk, typeof v === "object" ? JSON.stringify(v) : String(v)])} />
            </details>
          </div>
        </div>
      )}
    </div>
  );
}
window.BacktestsPage = BacktestsPage;
