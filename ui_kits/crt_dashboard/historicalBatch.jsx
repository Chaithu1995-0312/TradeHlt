// historicalBatch.jsx - Admin / Historical Run. Launches backtests through the existing
// POST /api/backtest_lab/run launcher, one job at a time, and lists backtest job history.
// Data ranges come from /api/backtest_lab/options; job history and log tails from /runs.

const HB_LOG_TAIL_BYTES = 65536;   // display bound for the log viewer
const HB_POLL_MS = 2000;
const HB_HISTORY_ROWS = 12;
const HB_TERMINAL = ["succeeded", "failed", "stopped"];
const HB_PRESETS = [
  { id: "1m", label: "Last month", days: 30 },
  { id: "3m", label: "Last 3 months", days: 91 },
  { id: "6m", label: "Last 6 months", days: 182 },
  { id: "all", label: "All data", days: null },
];

function hbDay(ts) { return ts ? String(ts).slice(0, 10) : ""; }
function hbAddDays(day, n) { const d = new Date(day + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
function hbSpanDays(a, b) { return Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 86400000) + 1; }
function hbDuration(start, end) {
  if (!start) return "";
  const s = Math.max(0, Math.round(((end ? Date.parse(end) : Date.now()) - Date.parse(start)) / 1000));
  return s < 60 ? `${s}s` : s < 3600 ? `${Math.floor(s / 60)}m ${s % 60}s` : `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
}
function hbWhen(ts) { return ts ? new Date(ts).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : ""; }
function hbTagClass(status) {
  if (status === "succeeded") return "tag ok";
  if (status === "failed" || status === "stopped" || status === "refused") return "tag sl";
  if (["running", "queued", "submitting", "starting"].includes(status)) return "tag normal";
  return "tag archived";
}
function hbPeriod(job) {
  const csv = String((job.args || {}).csv || "");
  const m = csv.match(/_W(\d{4}-\d{2}-\d{2})-to-(\d{4}-\d{2}-\d{2})/);
  return m ? `${m[1]} → ${m[2]}` : csv.split(/[\\/]/).pop() || "—";
}
function hbMb(bytes) { return bytes >= 1048576 ? `${(bytes / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`; }

// Coverage of the chosen period by one instrument's M15 data.
function hbCoverage(info, start, end) {
  if (!info || info.loading) return { level: "pending", text: "Checking data…" };
  if (info.error) return { level: "bad", text: info.error };
  const c = info.corpus;
  if (!c) return { level: "bad", text: "No M15 data file under data/mt5/ or data/" };
  if (c.error) return { level: "bad", text: `Data file refused: ${String(c.error).split(/\s\(|\.\s/)[0]}`, detail: c.error };
  const first = hbDay(c.first_utc), last = hbDay(c.last_utc);
  if (!start || !end) return { level: "info", text: `${first} → ${last}`, first, last };
  if (end < first || start > last) return { level: "bad", text: `No data in this period (data ${first} → ${last})`, first, last };
  if (start < first || end > last) return { level: "warn", text: `Partly covered: runs ${start < first ? first : start} → ${end > last ? last : end}`, first, last };
  return { level: "ok", text: `Covered (data ${first} → ${last})`, first, last };
}

function AdminPage({ instruments, selectedInstrument, refreshDashboard }) {
  const list = instruments || [];
  const [selected, setSelected] = React.useState(selectedInstrument ? [selectedInstrument] : []);
  const [filter, setFilter] = React.useState("");
  const [start, setStart] = React.useState(""), [end, setEnd] = React.useState("");
  const [preset, setPreset] = React.useState("");
  const [scorer, setScorer] = React.useState("calibrated");
  const [ranges, setRanges] = React.useState({});
  const [busy, setBusy] = React.useState(false);
  const [jobs, setJobs] = React.useState([]);
  const [error, setError] = React.useState(""), [notice, setNotice] = React.useState("");
  const [history, setHistory] = React.useState(null), [backendDown, setBackendDown] = React.useState(false);
  const [logView, setLogView] = React.useState(null);
  const alive = React.useRef(true), stop = React.useRef(false), logRef = React.useRef(null);
  React.useEffect(() => { alive.current = true; return () => { alive.current = false; stop.current = true; }; }, []);
  React.useEffect(() => { if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight; }, [logView && logView.text]);

  const loadHistory = React.useCallback(() => window.ApiClient.listJobs().then(d => {
    if (!alive.current) return;
    setBackendDown(false);
    setHistory((d.runs || []).filter(r => r.command_id === "backtest.v2")
      .sort((a, b) => String(b.started_at || "").localeCompare(String(a.started_at || ""))));
  }).catch(() => { if (alive.current) setBackendDown(true); }), []);
  React.useEffect(() => { loadHistory(); }, [loadHistory]);
  const historyRunning = (history || []).some(j => !HB_TERMINAL.includes(j.status));
  React.useEffect(() => {
    if (!historyRunning && !busy) return undefined;
    const id = setInterval(loadHistory, HB_POLL_MS);
    return () => clearInterval(id);
  }, [historyRunning, busy, loadHistory]);

  // Data range of every selected instrument (fetched once per instrument).
  React.useEffect(() => {
    selected.filter(inst => !ranges[inst]).forEach(inst => {
      setRanges(old => ({ ...old, [inst]: { loading: true } }));
      window.ApiClient.fetchBacktestLabOptions(inst)
        .then(d => { if (alive.current) setRanges(old => ({ ...old, [inst]: d })); })
        .catch(e => { if (alive.current) setRanges(old => ({ ...old, [inst]: { error: `Data range unavailable (${e.message})` } })); });
    });
  }, [selected.join("|")]);

  const coverage = selected.map(inst => ({ inst, ...hbCoverage(ranges[inst], start, end) }));
  const known = coverage.filter(c => c.first && c.last);
  const commonFirst = known.length === selected.length && known.length ? known.map(c => c.first).sort().pop() : "";
  const commonLast = known.length === selected.length && known.length ? known.map(c => c.last).sort()[0] : "";
  const strategy = (Object.values(ranges).find(r => r && r.active_version) || {}).active_version || "";
  const warnDays = (Object.values(ranges).find(r => r && r.long_period_warn_days) || {}).long_period_warn_days;
  const span = start && end && start <= end ? hbSpanDays(start, end) : null;

  function applyPreset(p) {
    if (!commonFirst || !commonLast || commonFirst > commonLast) return;
    const from = p.days == null ? commonFirst : hbAddDays(commonLast, 1 - p.days);
    setPreset(p.id); setEnd(commonLast); setStart(from < commonFirst ? commonFirst : from);
  }

  let blocker = "";
  if (backendDown) blocker = "Backend is not reachable.";
  else if (!selected.length) blocker = "Select at least one instrument.";
  else if (coverage.some(c => c.level === "pending")) blocker = "Checking data ranges…";
  else if (coverage.some(c => c.level === "bad")) blocker = `Unselect ${coverage.filter(c => c.level === "bad").map(c => c.inst).join(", ")}: no usable data for this period.`;
  else if (!start || !end) blocker = "Pick a start and end date, or a quick period.";
  else if (start > end) blocker = "Start date is after end date.";
  const canRun = !blocker && !busy;

  const update = (instrument, values) => { if (alive.current) setJobs(old => old.map(j => j.instrument === instrument ? { ...j, ...values } : j)); };
  async function launch() {
    if (!canRun) return;
    const queue = list.filter(x => selected.includes(x));
    const long = warnDays && span > warnDays ? `\n\nThis is a ${span}-day period: long runs write hundreds of MB of logs.` : "";
    if (!window.confirm(`Start ${queue.length} backtest${queue.length === 1 ? "" : "s"} (${queue.join(", ")}) from ${start} to ${end}?\n\nStrategy: ${strategy || "active config"} · scoring: ${scorer}. Jobs run one at a time and write results. Keep this page open until the last one is submitted.${long}`)) return;
    stop.current = false; setBusy(true); setError(""); setNotice("");
    setJobs(queue.map(instrument => ({ instrument, status: "waiting" })));
    let finished = 0;
    try {
      for (const instrument of queue) {
        if (stop.current) break;
        update(instrument, { status: "submitting" });
        let response;
        try { response = await window.ApiClient.launchBacktest({ instrument, start, end, model_set: scorer }); }
        catch (e) { setBackendDown(true); throw new Error(`${instrument}: backend not reachable (${e.message}).`); }
        if (!response.ok || !response.job) { update(instrument, { status: "refused", error: response.error }); throw new Error(`${instrument}: ${response.error || "submission was not accepted"}`); }
        let job = response.job; const id = job.run_id;
        update(instrument, { id, status: job.status, started_at: job.started_at });
        loadHistory();
        while (!HB_TERMINAL.includes(job.status) && !stop.current) {
          await new Promise(resolve => setTimeout(resolve, HB_POLL_MS)); if (stop.current) break;
          job = (await window.ApiClient.fetchJobStatus(id)).job;
          update(instrument, { status: job.status, error: job.error, started_at: job.started_at, ended_at: job.ended_at });
        }
        if (job.status === "succeeded") finished += 1;
        if (["failed", "stopped"].includes(job.status)) throw new Error(`${instrument}: ${job.error || job.status}. Open its log below; remaining submissions stopped.`);
      }
    } catch (e) { if (alive.current) setError(e.message); }
    finally {
      if (alive.current) {
        setBusy(false); setJobs(old => old.map(j => j.status === "waiting" ? { ...j, status: "not submitted" } : j));
        loadHistory();
        if (finished) { refreshDashboard && refreshDashboard(); setNotice(`${finished} backtest${finished === 1 ? "" : "s"} finished. Pick the new run from Saved run in the top bar (switch instrument there if needed).`); }
      }
    }
  }

  function openLog(id, title) {
    setLogView({ id, title, loading: true });
    window.ApiClient.fetchJobLogTail(id, HB_LOG_TAIL_BYTES)
      .then(d => {
        if (!alive.current) return;
        // A backend without tail support returns whole logs and no sizes: keep the tail here.
        const logs = d.logs || {}, key = logs.combined ? "combined" : "stderr", text = logs[key] || "";
        const size = (d.sizes || {})[key] ?? text.length;
        setLogView({ id, title, text: text.slice(-HB_LOG_TAIL_BYTES) || "(log is empty)", size });
      })
      .catch(e => { if (alive.current) setLogView({ id, title, text: `Could not read the log: ${e.message}`, size: 0 }); });
  }

  const visible = list.filter(x => x.toLowerCase().includes(filter.trim().toLowerCase()));
  const covColor = { ok: "var(--ok)", warn: "#facc15", bad: "var(--bad)", info: "var(--muted)", pending: "var(--muted)" };

  return <div>
    <div className="page-header"><div>
      <div className="page-title">Admin / Historical Run</div>
      <div className="page-sub">Backtest the active strategy{strategy ? <> <span className="mono">{strategy}</span></> : ""} on past data · one job at a time</div>
    </div></div>

    {backendDown && <div className="data-notice" role="alert" style={{ borderLeftColor: "var(--bad)" }}>
      The control-plane backend at localhost:8787 is not answering, so nothing can be launched. Start it from the repository root with <span className="mono">venv/Scripts/python.exe -m control_plane.server --host 127.0.0.1 --port 8787</span>, then <button className="btn outline" style={{ padding: "2px 10px" }} onClick={loadHistory}>Retry</button>
    </div>}

    <div className="row" style={{ gridTemplateColumns: "minmax(260px,1fr) 1.3fr", gap: 14, alignItems: "start" }}>
      <section className="card">
        <div className="card-title">Instruments<span className="right muted" style={{ textTransform: "none", letterSpacing: 0 }}>{selected.length} of {list.length} selected</span></div>
        <div className="toolbar-actions" style={{ marginBottom: 10 }}>
          <input className="input" aria-label="Filter instruments" placeholder="Filter…" value={filter} disabled={busy} onChange={e => setFilter(e.target.value)} style={{ flex: 1, minWidth: 120 }} />
          <button className="btn outline" disabled={busy || !visible.length} onClick={() => setSelected(old => Array.from(new Set([...old, ...visible])))}>Select shown</button>
          <button className="btn outline" disabled={busy || !selected.length} onClick={() => setSelected([])}>Clear</button>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(120px,1fr))", gap: 6, maxHeight: 300, overflowY: "auto" }}>
          {visible.map(inst => { const on = selected.includes(inst); return <label key={inst} className="mono" style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 8px", borderRadius: 6, border: "1px solid var(--line)", cursor: busy ? "default" : "pointer", fontSize: 12, background: on ? "rgba(34,211,238,0.08)" : "transparent", color: on ? "var(--text)" : "var(--muted-2)" }}>
            <input type="checkbox" disabled={busy} checked={on} onChange={() => setSelected(old => old.includes(inst) ? old.filter(x => x !== inst) : [...old, inst])} />{inst}
          </label>; })}
          {!visible.length && <span className="muted" style={{ fontSize: 12 }}>No instruments match “{filter}”.</span>}
        </div>
      </section>

      <section className="card">
        <div className="card-title">Period and scoring</div>
        <div className="detail-grid" style={{ alignItems: "center" }}>
          <label htmlFor="batch-from">From (UTC)</label><input id="batch-from" className="input" type="date" value={start} min={commonFirst || undefined} max={end || commonLast || undefined} disabled={busy} onChange={e => { setStart(e.target.value); setPreset(""); }} />
          <label htmlFor="batch-to">To (UTC, inclusive)</label><input id="batch-to" className="input" type="date" value={end} min={start || commonFirst || undefined} max={commonLast || undefined} disabled={busy} onChange={e => { setEnd(e.target.value); setPreset(""); }} />
          <label htmlFor="batch-scorer">Scoring</label><select id="batch-scorer" className="select" value={scorer} disabled={busy} onChange={e => setScorer(e.target.value)}><option value="calibrated">calibrated</option><option value="static">static</option></select>
        </div>
        <div className="toolbar-actions" style={{ marginTop: 10 }}>
          <span className="muted" style={{ fontSize: 11 }}>Quick periods</span>
          {HB_PRESETS.map(p => <button key={p.id} className={`btn ${preset === p.id ? "ghost" : "outline"}`} style={{ padding: "4px 10px", fontSize: 11 }} disabled={busy || !commonLast || commonFirst > commonLast} onClick={() => applyPreset(p)}>{p.label}</button>)}
          <span className="muted mono" style={{ fontSize: 11, marginLeft: "auto" }}>{span ? `${span} day${span === 1 ? "" : "s"}` : ""}</span>
        </div>
        {!!selected.length && <div style={{ marginTop: 12, fontSize: 12, lineHeight: 1.8 }}>
          {coverage.map(c => <div key={c.inst}><span className="mono" style={{ display: "inline-block", minWidth: 80 }}>{c.inst}</span><span style={{ color: covColor[c.level] }} title={c.detail || undefined}>{c.text}</span>
            {c.detail && <details style={{ marginLeft: 80 }}><summary className="muted" style={{ fontSize: 11, cursor: "pointer" }}>Full message</summary><div className="muted" style={{ fontSize: 11, whiteSpace: "pre-wrap" }}>{c.detail}</div></details>}</div>)}
          {commonFirst > commonLast && <div className="neg">The selected instruments have no common data period.</div>}
        </div>}
        {warnDays && span > warnDays && <p style={{ color: "#facc15", fontSize: 12 }}>{span}-day period: long runs write hundreds of MB of logs.</p>}
        <div className="toolbar-actions" style={{ marginTop: 14 }}>
          <button className="btn" disabled={!canRun} onClick={launch}>{busy ? "Batch running…" : `Start ${selected.length || ""} backtest${selected.length === 1 ? "" : "s"}`}</button>
          {busy && <button className="btn outline" onClick={() => { stop.current = true; }}>Stop later submissions</button>}
          {!busy && blocker && <span className="muted" style={{ fontSize: 12 }}>{blocker}</span>}
        </div>
        <p className="muted" style={{ fontSize: 11, marginBottom: 0 }}>Leaving this page stops later submissions; a job already started keeps running in the backend.</p>
      </section>
    </div>

    {error && <div className="data-notice" role="alert" style={{ borderLeftColor: "var(--bad)", marginTop: 14 }}>{error}</div>}
    {notice && <div className="data-notice" role="status" style={{ borderLeftColor: "var(--ok)", marginTop: 14 }}>{notice}</div>}

    {!!jobs.length && <section className="card table-scroll" style={{ marginTop: 14 }}>
      <div className="card-title">This batch</div>
      <table className="dt"><thead><tr><th>Instrument</th><th>Status</th><th>Elapsed</th><th>Job</th><th>Detail</th></tr></thead><tbody>
        {jobs.map(j => <tr key={j.instrument}>
          <td className="mono">{j.instrument}</td><td><span className={hbTagClass(j.status)}>{j.status}</span></td>
          <td className="mono">{hbDuration(j.started_at, j.ended_at)}</td>
          <td className="mono">{j.id ? j.id.slice(0, 8) : "—"}</td>
          <td>{j.error && <span className="neg" style={{ fontSize: 12 }}>{j.error} </span>}{j.id && <button className="btn outline" style={{ padding: "2px 10px" }} onClick={() => openLog(j.id, `${j.instrument} · ${j.id.slice(0, 8)}`)}>Log</button>}</td>
        </tr>)}
      </tbody></table>
    </section>}

    <section className="card table-scroll" style={{ marginTop: 14 }}>
      <div className="card-title">Recent backtest jobs<span className="right"><button className="btn outline" style={{ padding: "2px 10px" }} onClick={loadHistory}>Refresh</button></span></div>
      {history === null ? <p className="muted">{backendDown ? "Job history unavailable while the backend is down." : "Loading…"}</p>
        : !history.length ? <p className="muted">No backtest jobs recorded yet.</p>
        : <table className="dt"><thead><tr><th>Started</th><th>Instrument</th><th>Period</th><th>Scoring</th><th>Status</th><th>Duration</th><th></th></tr></thead><tbody>
          {history.slice(0, HB_HISTORY_ROWS).map(j => <tr key={j.run_id}>
            <td>{hbWhen(j.started_at)}</td><td className="mono">{(j.args || {}).instrument || "—"}</td><td className="mono">{hbPeriod(j)}</td>
            <td>{(j.args || {}).scorer || "—"}</td>
            <td><span className={hbTagClass(j.status)}>{j.status}</span>{j.status === "failed" && j.exit_code != null && <span className="muted" style={{ fontSize: 11 }}> exit {j.exit_code}</span>}</td>
            <td className="mono">{hbDuration(j.started_at, j.ended_at)}</td>
            <td><button className="btn outline" style={{ padding: "2px 10px" }} onClick={() => openLog(j.run_id, `${(j.args || {}).instrument || ""} · ${j.run_id.slice(0, 8)}`)}>Log</button></td>
          </tr>)}
        </tbody></table>}
      {history && history.length > HB_HISTORY_ROWS && <p className="muted" style={{ fontSize: 11 }}>Showing the newest {HB_HISTORY_ROWS} of {history.length}. <a href="http://localhost:8787/ui_kits/control_plane/" target="_blank" rel="noreferrer">Full job history ↗</a></p>}
    </section>

    {logView && <section className="card" style={{ marginTop: 14 }}>
      <div className="card-title">Log · <span className="mono" style={{ textTransform: "none" }}>{logView.title}</span>
        <span className="right toolbar-actions">
          <button className="btn outline" style={{ padding: "2px 10px" }} onClick={() => openLog(logView.id, logView.title)}>Reload</button>
          <button className="btn outline" style={{ padding: "2px 10px" }} onClick={() => setLogView(null)}>Close</button>
        </span></div>
      {logView.loading ? <p className="muted">Loading log…</p> : <>
        {logView.size > HB_LOG_TAIL_BYTES && <p className="muted" style={{ fontSize: 11 }}>Showing the last {hbMb(HB_LOG_TAIL_BYTES)} of {hbMb(logView.size)}.</p>}
        <pre ref={logRef} className="mono" style={{ maxHeight: 420, overflow: "auto", fontSize: 11, lineHeight: 1.5, whiteSpace: "pre-wrap", wordBreak: "break-word", background: "var(--panel-2)", padding: 12, borderRadius: 6, margin: 0 }}>{logView.text}</pre>
      </>}
    </section>}
  </div>;
}
window.AdminPage = AdminPage;
