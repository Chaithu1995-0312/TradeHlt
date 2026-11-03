// Inspector — rich per-run tracking: summary card, args, resolved CLI, status timeline,
// monitored fields with sparkline column, stdout/stderr, artifacts.

const { useState: useStateI, useEffect: useEffectI } = React;

function fmtDuration(seconds) {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
  if (h > 0) return `${h}h ${m}m ${sec}s`;
  if (m > 0) return `${m}m ${sec}s`;
  return `${sec}s`;
}
function fmtTs(ts) {
  if (!ts) return "—";
  return ts.replace("T", " ").replace(/\..*/, "") + " UTC";
}
function fmtTsShort(ts) {
  if (!ts) return "—";
  return ts.replace("T", " ").replace(/\..*/, "").slice(11) /* HH:MM:SS */;
}

function useLiveSeconds(active, startedAt) {
  const [now, setNow] = useStateI(Date.now());
  useEffectI(() => {
    if (!active) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [active]);
  if (!startedAt) return 0;
  return Math.max(0, (now - new Date(startedAt).getTime()) / 1000);
}

function CopyBtn({ text }) {
  const [copied, setCopied] = useStateI(false);
  return (
    <span
      onClick={async (e) => {
        e.stopPropagation();
        try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1200); }
        catch (_) { /* noop */ }
      }}
      style={{ cursor: "pointer", fontSize: 11, color: copied ? "#22c55e" : "var(--text-muted)", marginLeft: 6, fontFamily: "ui-monospace,Menlo,monospace", userSelect: "none" }}
      title="Copy"
    >{copied ? "copied" : "copy"}</span>
  );
}

function MetricCell({ label, value, mono, tone }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 2, minWidth: 0 }}>
      <span style={{ fontSize: 10, color: "var(--text-muted)", letterSpacing: ".08em", textTransform: "uppercase" }}>{label}</span>
      <span style={{ fontSize: 12, color: tone || "var(--text-primary)", fontFamily: mono ? "ui-monospace,Menlo,monospace" : "inherit", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{value}</span>
    </div>
  );
}

function RunSummary({ run }) {
  const startedAt = run.started_at;
  const endedAt = run.ended_at;
  const isActive = run.status === "running" || run.status === "queued";
  const liveSec = useLiveSeconds(isActive, startedAt);
  const duration = endedAt && startedAt
    ? (new Date(endedAt).getTime() - new Date(startedAt).getTime()) / 1000
    : (startedAt ? liveSec : 0);
  const exitTone = run.exit_code === 0 ? "#22c55e" : run.exit_code != null ? "#ef4444" : "var(--text-muted)";
  return (
    <div style={{ background: "var(--surface-card)", border: "1px solid #23364e", borderRadius: 10, padding: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, minWidth: 0 }}>
          <StatusPill status={run.status} />
          <span style={{ fontSize: 13, fontWeight: 600, color: "var(--text-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{run.command_id}</span>
        </div>
        <div style={{ display: "flex", alignItems: "center" }}>
          <span style={{ fontSize: 11, color: "var(--text-muted)", fontFamily: "ui-monospace,Menlo,monospace" }}>{run.run_id.slice(0, 12)}</span>
          <CopyBtn text={run.run_id} />
        </div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12, paddingTop: 8, borderTop: "1px solid #23364e" }}>
        <MetricCell label="Duration" value={fmtDuration(duration)} mono tone={isActive ? "#f59e0b" : "var(--action-primary)"} />
        <MetricCell label="Exit" value={run.exit_code ?? "—"} mono tone={exitTone} />
        <MetricCell label="Started" value={fmtTs(startedAt)} mono />
        <MetricCell label="Ended" value={fmtTs(endedAt)} mono />
      </div>
    </div>
  );
}

function ArgsBlock({ args }) {
  const entries = Object.entries(args || {}).filter(([, v]) => v !== null && v !== undefined && v !== "");
  if (entries.length === 0) {
    return <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No arguments.</div>;
  }
  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <tbody>
        {entries.map(([k, v]) => (
          <tr key={k}>
            <td style={{ padding: "4px 8px 4px 0", fontSize: 12, color: "var(--text-muted)", verticalAlign: "top", width: "30%", fontFamily: "ui-monospace,Menlo,monospace" }}>{k}</td>
            <td style={{ padding: "4px 0", fontSize: 12, color: "var(--text-primary)", fontFamily: "ui-monospace,Menlo,monospace", wordBreak: "break-all" }}>
              {Array.isArray(v) ? v.join(", ") : (typeof v === "boolean" ? String(v) : String(v))}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function TimelineBlock({ events, status }) {
  if (!events || events.length === 0) {
    return <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No events yet.</div>;
  }
  const eventColor = (ev) => {
    if (ev === "failed") return "#ef4444";
    if (ev === "stopped") return "#ef4444";
    if (ev === "succeeded") return "#22c55e";
    if (ev === "started") return "#f59e0b";
    if (ev === "created") return "var(--text-muted)";
    return "var(--action-primary)";
  };
  return (
    <div style={{ position: "relative", paddingLeft: 14 }}>
      {/* spine */}
      <div style={{ position: "absolute", left: 4, top: 6, bottom: 6, width: 1, background: "var(--border-subtle)" }} />
      {events.map((e, i) => (
        <div key={i} style={{ position: "relative", paddingBottom: i === events.length - 1 ? 0 : 10 }}>
          <span style={{ position: "absolute", left: -14, top: 4, width: 8, height: 8, borderRadius: "50%", background: eventColor(e.event), boxShadow: "0 0 0 2px #122033" }} />
          <div style={{ fontSize: 12, color: "var(--text-primary)" }}>
            <span style={{ color: eventColor(e.event), fontWeight: 600 }}>{e.event}</span>
            <span style={{ color: "var(--text-muted)", fontFamily: "ui-monospace,Menlo,monospace", marginLeft: 8 }}>{fmtTsShort(e.ts)}</span>
          </div>
          {e.note && <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>{e.note}</div>}
        </div>
      ))}
      {(status === "running" || status === "queued") && (
        <div style={{ position: "relative" }}>
          <span style={{ position: "absolute", left: -14, top: 4, width: 8, height: 8, borderRadius: "50%", background: "#f59e0b", animation: "tlpulse 1.4s ease-in-out infinite" }} />
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 0 }}>…in progress</div>
        </div>
      )}
      <style>{`@keyframes tlpulse { 0%,100% { opacity: 1 } 50% { opacity: .35 } }`}</style>
    </div>
  );
}

function MonitoredFieldsTable({ fields, history }) {
  if (!fields || fields.length === 0) {
    return <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No tracked fields configured for this command.</div>;
  }
  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr>
          <th style={th}>Field</th>
          <th style={th}>Value</th>
          <th style={{ ...th, width: 90, textAlign: "right" }}>Trend</th>
        </tr>
      </thead>
      <tbody>
        {fields.map((f, i) => {
          const series = history?.[f.label];
          return (
            <tr key={i}>
              <td style={td}>{f.label}</td>
              <td style={{ ...td, fontFamily: "ui-monospace,Menlo,monospace", color: "var(--action-primary)" }}>{fmtMonitorValue(f)}</td>
              <td style={{ ...td, textAlign: "right" }}>{series && series.length >= 2 ? <Sparkline points={series} /> : <span style={{ color: "var(--text-muted)", fontSize: 11 }}>—</span>}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

const th = { borderBottom: "1px solid #23364e", padding: "6px 4px", fontSize: 12, textAlign: "left", color: "var(--text-muted)" };
const td = { borderBottom: "1px solid #23364e", padding: "6px 4px", fontSize: 12 };

function SectionTitle({ children, right }) {
  return (
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", margin: "14px 0 6px" }}>
      <h3 style={{ fontSize: 13, margin: 0, fontWeight: 600, color: "var(--text-primary)" }}>{children}</h3>
      {right}
    </div>
  );
}

function InspectorPanel({ run, artifacts, monitors, onReport, onContext, commands }) {
  const [synth, setSynth] = useStateI("idle"); // "idle"|"loading"|"done"|"error"

  const onSynthesize = () => {
    if (!run || synth === "loading") return;
    setSynth("loading");
    fetch("/api/agent/synthesize", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_id: run.run_id }),
    })
      .then(r => r.json())
      .then(j => setSynth(j.ok ? "done" : "error"))
      .catch(() => setSynth("error"))
      .finally(() => setTimeout(() => setSynth("idle"), 3000));
  };

  if (!run) {
    return (
      <Panel title="Closure Inspector" id="inspectorPanel">
        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No run selected. Click a row in Run History, or open <span style={{ fontFamily: "ui-monospace,Menlo,monospace" }}>?run=&#123;run_id&#125;</span>.</div>
      </Panel>
    );
  }
  return (
    <Panel title="Closure Inspector" id="inspectorPanel">
      <RunSummary run={run} />
      <div style={{ display: "flex", gap: 8, margin: "10px 0 4px" }}>
        <Button onClick={() => onReport && onReport(run.run_id)}>📋 Report</Button>
        <Button onClick={() => onContext && onContext(run.run_id)} style={{ background: "#1a2e4a", border: "1px solid #0ea5a3", color: "var(--action-primary)" }}>🧠 Context</Button>
        <Button
          onClick={onSynthesize}
          disabled={synth === "loading"}
          style={{
            background: synth === "done" ? "#1a3a2a" : synth === "error" ? "#3a1a1a" : "var(--surface-card)",
            border: `1px solid ${synth === "done" ? "#7ee787" : synth === "error" ? "#ff7b72" : "#7b3f00"}`,
            color: synth === "done" ? "#7ee787" : synth === "error" ? "#ff7b72" : "#d29922",
            opacity: synth === "loading" ? 0.6 : 1,
          }}>
          {synth === "loading" ? "..." : synth === "done" ? "[+] Synthesized" : synth === "error" ? "[!] Failed" : "Synthesize"}
        </Button>
      </div>


      <SectionTitle>Closure</SectionTitle>
      <div style={{ background: "var(--surface-card)", border: "1px solid #23364e", borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 12 }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center", marginBottom: 8 }}>
          <span style={{ color: "var(--text-muted)" }}>run_id</span>
          <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--text-primary)", wordBreak: "break-all" }}>{run.run_id}</span>
          <CopyBtn text={run.run_id} />
          <span style={{ color: "var(--text-muted)" }}>short</span>
          <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--action-primary)" }}>{(run.run_id || "").slice(0, 8)}</span>
          <CopyBtn text={(run.run_id || "").slice(0, 8)} />
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 8 }}>
          <span style={{ color: "var(--text-muted)" }}>deep link</span>
          <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--text-primary)", wordBreak: "break-all", fontSize: 11 }}>
            {typeof window !== "undefined" ? `${window.location.pathname}?run=${run.run_id}` : `?run=${run.run_id}`}
          </span>
          <CopyBtn text={typeof window !== "undefined" ? `${window.location.origin}${window.location.pathname}?run=${run.run_id}` : `?run=${run.run_id}`} />
        </div>
        {(() => {
          const cmd = (commands || []).find(c => c.id === run.command_id);
          const script = cmd && (cmd.script || cmd.path || "");
          return script ? (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
              <span style={{ color: "var(--text-muted)" }}>code</span>
              <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--action-primary)", wordBreak: "break-all" }}>{script}</span>
              <CopyBtn text={script} />
              <span style={{ color: "var(--text-muted)", fontSize: 11 }}>({cmd.mode || "python-file"})</span>
            </div>
          ) : (
            <div style={{ color: "var(--text-muted)", fontSize: 11 }}>No command registry script for <span style={{ fontFamily: "ui-monospace,Menlo,monospace" }}>{run.command_id}</span>.</div>
          );
        })()}
        {run.log_paths && run.log_paths.state && (
          <div style={{ marginTop: 8, display: "flex", gap: 8, alignItems: "center" }}>
            <span style={{ color: "var(--text-muted)" }}>state</span>
            <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--text-primary)", wordBreak: "break-all", fontSize: 11 }}>{run.log_paths.state}</span>
            <CopyBtn text={run.log_paths.state} />
          </div>
        )}
      </div>

      <SectionTitle right={<CopyBtn text={run.cmdline || ""} />}>Resolved Command</SectionTitle>
      <Pre>{run.cmdline || "—"}</Pre>

      <SectionTitle>Arguments</SectionTitle>
      <ArgsBlock args={run.args} />

      <SectionTitle right={<span style={{ fontSize: 11, color: "var(--text-muted)" }}>{(run.timeline || []).length} event{(run.timeline || []).length === 1 ? "" : "s"}</span>}>Timeline</SectionTitle>
      <TimelineBlock events={run.timeline} status={run.status} />

      <SectionTitle>Monitored Fields</SectionTitle>
      <MonitoredFieldsTable fields={monitors?.fields} history={run.field_history} />

      {run.log_paths && Object.keys(run.log_paths).length > 0 && (
        <React.Fragment>
          <SectionTitle>Log Files</SectionTitle>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>
            Run ID: <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--text-primary)" }}>{run.run_id}</span>
          </div>
          {Object.entries(run.log_paths).map(([key, path]) => (
            <div key={key} style={{ display: "flex", gap: 8, fontSize: 11, padding: "3px 0", borderBottom: "1px dashed #1a2e4a" }}>
              <span style={{ color: "var(--text-muted)", width: 60, flexShrink: 0 }}>{key}</span>
              <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--action-primary)", wordBreak: "break-all" }}>{path}</span>
            </div>
          ))}
        </React.Fragment>
      )}

      <SectionTitle right={<span style={{ fontSize: 11, color: "var(--text-muted)" }}>{(artifacts?.artifacts || []).length}</span>}>Artifacts</SectionTitle>
      {(artifacts?.artifacts || []).length === 0 && <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No artifacts.</div>}
      {(artifacts?.artifacts || []).map((a, i) => (
        <div key={i} style={{ display: "flex", justifyContent: "space-between", gap: 8, fontSize: 12, padding: "5px 0", borderBottom: "1px dashed #23364e" }}>
          <span style={{ fontFamily: "ui-monospace,Menlo,monospace", color: "var(--text-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.path}</span>
          <span style={{ color: a.exists ? "#22c55e" : "#ef4444", flexShrink: 0 }}>{a.exists ? "exists" : "missing"}</span>
        </div>
      ))}
    </Panel>
  );
}

// ── ContextModal ────────────────────────────────────────────────────────────
function ContextModal({ runId, run, onClose }) {
  const [state, setStateCtx] = useStateI("idle"); // idle | loading | done | error
  const [data, setData]     = useStateI(null);
  const [openCode, setOpenCode] = useStateI(false);

  useEffectI(() => {
    if (!runId) return;
    setStateCtx("loading");
    setData(null);
    mockApi.contextReport(runId)
      .then(d => { setData(d); setStateCtx(d.ok ? "done" : "error"); })
      .catch(e => { setData({ error: String(e) }); setStateCtx("error"); });
  }, [runId]);

  const sections = data?.sections || {};
  const gctx     = data?.graph_context || null;
  const flowName = gctx && gctx.flow ? gctx.flow : null;
  const flowDoc  = gctx && gctx.doc ? gctx.doc.split("/").pop() : null;

  return (
    <React.Fragment>
      {/* Backdrop */}
      <div onClick={onClose} style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.55)", zIndex: 300 }} />
      {/* Modal */}
      <div style={{
        position: "fixed", top: "50%", left: "50%",
        transform: "translate(-50%,-50%)",
        zIndex: 301, width: "min(820px,92vw)", maxHeight: "85vh",
        background: "var(--surface-card)", border: "1px solid #0ea5a3", borderRadius: 12,
        display: "flex", flexDirection: "column", overflow: "hidden",
      }}>
        {/* Header */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "14px 18px", borderBottom: "1px solid #23364e", flexShrink: 0 }}>
          <div>
            <span style={{ fontSize: 15, fontWeight: 700, color: "var(--action-primary)" }}>🧠 Context Report</span>
            <span style={{ fontSize: 11, color: "var(--text-muted)", fontFamily: "ui-monospace,Menlo,monospace", marginLeft: 10 }}>{runId?.slice(0, 12)}</span>
          </div>
          <span onClick={onClose} style={{ cursor: "pointer", fontSize: 18, color: "var(--text-muted)", lineHeight: 1 }}>✕</span>
        </div>

        {/* Body */}
        <div style={{ overflowY: "auto", padding: "16px 18px", flex: 1 }}>

          {/* Loading */}
          {state === "loading" && (
            <div style={{ textAlign: "center", padding: "40px 0", color: "var(--text-muted)", fontSize: 13 }}>
              <div style={{ fontSize: 22, marginBottom: 10 }}>⏳</div>
              Analyzing execution context…
            </div>
          )}

          {/* Error */}
          {state === "error" && (
            <div style={{ background: "#2d1515", border: "1px solid #ef4444", borderRadius: 8, padding: 14, color: "#ef4444", fontSize: 13 }}>
              <strong>Analysis failed:</strong> {data?.error || "Unknown error"}
            </div>
          )}

          {/* Done */}
          {state === "done" && (
            <React.Fragment>
              {/* Execution Summary */}
              {run && (
                <React.Fragment>
                  <div style={ctxSectionTitle}>Execution Summary</div>
                  <div style={{ background: "var(--surface-card)", borderRadius: 8, padding: 12, fontSize: 12, color: "var(--text-primary)", fontFamily: "ui-monospace,Menlo,monospace", marginBottom: 14 }}>
                    <div><span style={{ color: "var(--text-muted)" }}>command  </span>{run.command_id}</div>
                    <div><span style={{ color: "var(--text-muted)" }}>status   </span><span style={{ color: run.status === "succeeded" ? "#22c55e" : run.status === "failed" ? "#ef4444" : "#f59e0b" }}>{run.status}</span></div>
                    <div><span style={{ color: "var(--text-muted)" }}>exit code</span> {run.exit_code ?? "—"}</div>
                    {data.model && <div style={{ marginTop: 6, color: "var(--text-muted)" }}>model: {data.model} · symbols: {data.code_context_count ?? 0}</div>}
                  </div>
                </React.Fragment>
              )}

              {/* Export mode — hand the prompt to Claude Code (no API, $0) */}
              {data.source === "export" ? (
                <React.Fragment>
                  <div style={ctxSectionTitle}>
                    Architecture Prompt
                    {flowName && (
                      <span style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 400, textTransform: "none", letterSpacing: 0, marginLeft: 8 }}>
                        {flowName}{flowDoc ? ` · ${flowDoc}` : ""}
                      </span>
                    )}
                  </div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8, lineHeight: 1.5 }}>
                    No API used. Paste this into Claude Code for the 5-section architecture report
                    {data.prompt_file ? <span> — also saved to <code style={{ color: "var(--action-primary)" }}>{data.prompt_file}</code></span> : null}.
                  </div>
                  <Button onClick={() => { try { navigator.clipboard.writeText(data.prompt || ""); } catch (e) {} }} style={{ marginBottom: 8 }}>Copy prompt</Button>
                  <div style={{ ...ctxFlowBox, maxHeight: 340, overflowY: "auto" }}>{data.prompt}</div>
                </React.Fragment>
              ) : (
                <React.Fragment>
                  {/* Executive Summary */}
                  {sections.executive_summary && (
                    <React.Fragment>
                      <div style={ctxSectionTitle}>Executive Summary</div>
                      <div style={ctxBox}>{sections.executive_summary}</div>
                    </React.Fragment>
                  )}

                  {/* Architecture Notes */}
                  {sections.architecture_notes && (
                    <React.Fragment>
                      <div style={ctxSectionTitle}>Architecture Notes</div>
                      <div style={ctxBox}>{sections.architecture_notes}</div>
                    </React.Fragment>
                  )}

                  {/* Code Flow — architectural narration (monospace to preserve → arrows) */}
                  {sections.code_flow && (
                    <React.Fragment>
                      <div style={ctxSectionTitle}>
                        Code Flow
                        {flowName && (
                          <span style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 400, textTransform: "none", letterSpacing: 0, marginLeft: 8 }}>
                            {flowName}{flowDoc ? ` · ${flowDoc}` : ""}
                          </span>
                        )}
                      </div>
                      <div style={ctxFlowBox}>{sections.code_flow}</div>
                    </React.Fragment>
                  )}

                  {/* Impact Radius */}
                  {sections.impact_radius && (
                    <React.Fragment>
                      <div style={ctxSectionTitle}>Impact Radius</div>
                      <div style={ctxBox}>{sections.impact_radius}</div>
                    </React.Fragment>
                  )}

                  {/* Structural Observations */}
                  {sections.structural_observations && (
                    <React.Fragment>
                      <div style={ctxSectionTitle}>Structural Observations</div>
                      <div style={ctxBox}>{sections.structural_observations}</div>
                    </React.Fragment>
                  )}

                  {/* Code Context — collapsible */}
                  {(data.code_context_count ?? 0) > 0 && (
                    <React.Fragment>
                      <div style={{ ...ctxSectionTitle, cursor: "pointer", userSelect: "none" }} onClick={() => setOpenCode(v => !v)}>
                        Code Context {openCode ? "▲" : "▼"}
                        <span style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 8 }}>{data.code_context_count} symbol{data.code_context_count !== 1 ? "s" : ""} extracted</span>
                      </div>
                      {openCode && (
                        <div style={{ fontSize: 11, color: "var(--text-muted)", fontStyle: "italic", marginBottom: 8 }}>
                          (Code context is embedded in the prompt sent to Claude — expand here for reference only)
                        </div>
                      )}
                    </React.Fragment>
                  )}
                </React.Fragment>
              )}

              {data.parse_warning && (
                <div style={{ marginTop: 10, fontSize: 11, color: "#f59e0b" }}>⚠ {data.parse_warning}</div>
              )}
            </React.Fragment>
          )}
        </div>

        {/* Footer */}
        <div style={{ padding: "10px 18px", borderTop: "1px solid #23364e", display: "flex", justifyContent: "flex-end", flexShrink: 0 }}>
          <Button onClick={onClose}>Close</Button>
        </div>
      </div>
    </React.Fragment>
  );
}

const ctxSectionTitle = { fontSize: 12, fontWeight: 700, color: "var(--action-primary)", textTransform: "uppercase", letterSpacing: ".08em", marginBottom: 6, marginTop: 0 };
const ctxBox = { background: "var(--surface-card)", borderRadius: 8, padding: 12, fontSize: 13, color: "var(--text-primary)", lineHeight: 1.6, marginBottom: 14, whiteSpace: "pre-wrap", wordBreak: "break-word" };
// code_flow renders in monospace so dependency-graph arrows (A → B → C) line up.
const ctxFlowBox = { ...ctxBox, fontFamily: "ui-monospace,Menlo,monospace", fontSize: 12.5, lineHeight: 1.7 };

// ── NodeContextDrawer (M5) — code (flow) + run + docs for a Workflow node ──────
function ArchitectureView({ arch }) {
  if (!arch || arch.available === false) {
    return <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No flow mapped for this node — see run details below.</div>;
  }
  if (arch.source === "export") {
    return (
      <React.Fragment>
        <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8, lineHeight: 1.5 }}>
          No API used. Paste this into Claude Code for the architecture report
          {arch.prompt_file ? <span> — also saved to <code style={{ color: "var(--action-primary)" }}>{arch.prompt_file}</code></span> : null}.
        </div>
        <Button onClick={() => { try { navigator.clipboard.writeText(arch.prompt || ""); } catch (e) {} }} style={{ marginBottom: 8 }}>Copy prompt</Button>
        <div style={{ ...ctxFlowBox, maxHeight: 300, overflowY: "auto" }}>{arch.prompt}</div>
      </React.Fragment>
    );
  }
  const s = arch.sections || {};
  return (
    <React.Fragment>
      {["executive_summary", "architecture_notes", "code_flow", "impact_radius", "structural_observations"].map(k =>
        s[k] ? (
          <React.Fragment key={k}>
            <div style={ctxSectionTitle}>{k.replace(/_/g, " ")}</div>
            <div style={k === "code_flow" ? ctxFlowBox : ctxBox}>{s[k]}</div>
          </React.Fragment>
        ) : null
      )}
    </React.Fragment>
  );
}

function NodeContextDrawer({ commandId, onClose, onOpenRun }) {
  const [state, setState] = useStateI("idle");  // idle | loading | done | error
  const [data, setData] = useStateI(null);

  useEffectI(() => {
    if (!commandId) return;
    setState("loading"); setData(null);
    mockApi.nodeContext(commandId)
      .then(d => { setData(d); setState("done"); })
      .catch(e => { setData({ error: String(e) }); setState("error"); });
  }, [commandId]);

  const run = data?.latest_run || null;
  const doc = data?.doc || null;

  return (
    <React.Fragment>
      <div onClick={onClose} style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.55)", zIndex: 300 }} />
      <div style={{ position: "fixed", top: 0, right: 0, height: "100vh", zIndex: 301, width: "min(560px,94vw)", background: "var(--surface-card)", borderLeft: "1px solid #0ea5a3", display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "14px 18px", borderBottom: "1px solid #23364e", flexShrink: 0 }}>
          <div>
            <span style={{ fontSize: 15, fontWeight: 700, color: "var(--action-primary)" }}>🧠 {commandId}</span>
            {data?.flow && <span style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 10 }}>{data.flow}{doc ? ` · ${doc.split("/").pop()}` : ""}</span>}
          </div>
          <span onClick={onClose} style={{ cursor: "pointer", fontSize: 18, color: "var(--text-muted)", lineHeight: 1 }}>✕</span>
        </div>

        <div style={{ overflowY: "auto", padding: "16px 18px", flex: 1 }}>
          {state === "loading" && <div style={{ textAlign: "center", padding: "40px 0", color: "var(--text-muted)", fontSize: 13 }}>Loading node context…</div>}
          {state === "error" && <div style={{ background: "#2d1515", border: "1px solid #ef4444", borderRadius: 8, padding: 14, color: "#ef4444", fontSize: 13 }}>{data?.error || "Failed"}</div>}
          {state === "done" && (
            <React.Fragment>
              {/* Code / Architecture */}
              <div style={ctxSectionTitle}>Code / Architecture</div>
              <ArchitectureView arch={data.architecture} />

              {/* Run details */}
              <div style={{ ...ctxSectionTitle, marginTop: 16 }}>Run Details</div>
              {run ? (
                <div style={{ background: "var(--surface-card)", borderRadius: 8, padding: 12, fontSize: 12, color: "var(--text-primary)", fontFamily: "ui-monospace,Menlo,monospace", marginBottom: 10 }}>
                  <div><span style={{ color: "var(--text-muted)" }}>run   </span>{(run.run_id || "").slice(0, 12)}</div>
                  <div><span style={{ color: "var(--text-muted)" }}>status</span> <span style={{ color: run.status === "succeeded" ? "#22c55e" : run.status === "failed" ? "#ef4444" : "#f59e0b" }}>{run.status}</span></div>
                  <div><span style={{ color: "var(--text-muted)" }}>exit  </span>{run.exit_code ?? "—"}</div>
                  <div><span style={{ color: "var(--text-muted)" }}>ended </span>{run.ended_at || "—"}</div>
                  <div style={{ marginTop: 6, color: "var(--text-muted)" }}>{(run.artifacts || []).length} artifact(s)</div>
                  {onOpenRun && <div style={{ marginTop: 8 }}><Button onClick={() => onOpenRun(run.run_id)}>Open run Context</Button></div>}
                </div>
              ) : (
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>No runs yet for this command.</div>
              )}

              {/* Documents */}
              <div style={{ ...ctxSectionTitle, marginTop: 6 }}>Documents</div>
              <div style={{ fontSize: 12, color: doc ? "var(--action-primary)" : "var(--text-muted)" }}>{doc || "No flow document."}</div>
            </React.Fragment>
          )}
        </div>

        <div style={{ padding: "10px 18px", borderTop: "1px solid #23364e", display: "flex", justifyContent: "flex-end", flexShrink: 0 }}>
          <Button onClick={onClose}>Close</Button>
        </div>
      </div>
    </React.Fragment>
  );
}

window.ContextModal = ContextModal;
window.NodeContextDrawer = NodeContextDrawer;
window.InspectorPanel = InspectorPanel;
