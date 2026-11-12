function DashboardView({ entries, commands }) {
  const cmdMeta = Object.fromEntries(commands.map(c => [c.id, c]));
  return (
    <Panel title="Monitoring Dashboard — latest per command">
      <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Most recent run per monitored command. Auto-refreshes every 2 s for running jobs.</div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(min(100%, 320px),1fr))", gap: 12 }}>
        {entries.map(entry => {
          const cmd = cmdMeta[entry.command_id] || { title: entry.command_id };
          const tsLabel = entry.started_at ? entry.started_at.replace("T", " ").replace(/\..*/, "") + " UTC" : "no runs yet";
          const runLabel = entry.run_id ? entry.run_id.slice(0, 8) : "—";
          return (
            <div key={entry.command_id} style={{ background: "var(--surface-card)", border: "1px solid var(--border-subtle)", borderRadius: 10, padding: 12, overflowWrap: "anywhere" }}>
              <h3 style={{ fontSize: 13, margin: "0 0 6px 0", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, fontWeight: 600 }}>
                <span>{cmd.title}</span>
                <StatusPill status={entry.status || "queued"} />
              </h3>
              <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 4, fontFamily: "ui-monospace,Menlo,monospace" }}>Run {runLabel} · {tsLabel}</div>
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <tbody>
                  {(entry.fields || []).length === 0 && (
                    <tr><td colSpan={2} style={{ color: "var(--text-muted)", fontSize: 12, padding: 4 }}>No data yet — run this command first.</td></tr>
                  )}
                  {(entry.fields || []).map((f, i) => (
                    <tr key={i}>
                      <td style={{ padding: "4px 0", fontSize: 12, borderBottom: "1px solid var(--border-subtle)", color: "var(--text-muted)" }}>{f.label}</td>
                      <td style={{ padding: "4px 0", fontSize: 12, borderBottom: "1px solid var(--border-subtle)", fontFamily: "ui-monospace,Menlo,monospace", color: "var(--action-primary)", textAlign: "right" }}>
                        {fmtMonitorValue(f)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}
window.DashboardView = DashboardView;
