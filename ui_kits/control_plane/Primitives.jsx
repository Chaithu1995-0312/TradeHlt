// Reusable primitives matching control-plane styling exactly.
const { useState, useEffect, useRef, useMemo } = React;

function Panel({ title, children, id, style }) {
  return (
    <section id={id} style={{ background: "var(--surface-card)", border: "1px solid var(--border-subtle)", borderRadius: 12, overflow: "hidden", display: "flex", flexDirection: "column", ...style }}>
      {title && <h2 style={{ fontSize: 14, margin: 0, padding: "10px 12px", borderBottom: "1px solid var(--border-subtle)", fontWeight: 600 }}>{title}</h2>}
      <div style={{ padding: "10px 12px", overflow: "auto", flex: 1 }}>{children}</div>
    </section>
  );
}

function StatusPill({ status }) {
  const map = {
    running:   { color: "var(--status-warning)" },
    succeeded: { color: "var(--status-success)" },
    failed:    { color: "var(--status-error)" },
    stopped:   { color: "var(--status-error)" },
    queued:    { color: "var(--text-muted)" },
  };
  const c = map[status] || map.queued;
  return <span style={{ fontSize: 12, padding: "2px 9px", borderRadius: 20, border: `1px solid ${c.color}`, color: c.color }}>{status || "—"}</span>;
}

function Chip({ children, completed }) {
  const color = completed ? "var(--status-success)" : "var(--text-muted)";
  return <span style={{ fontSize: 11, border: `1px solid ${color}`, borderRadius: 16, padding: "1px 8px", color, marginLeft: 6 }}>{children}</span>;
}

function Helper({ title, children }) {
  return (
    <div style={{ border: "1px dashed var(--border-subtle)", borderRadius: 8, padding: 8, marginTop: 8 }}>
      <strong style={{ display: "block", fontSize: 12, marginBottom: 4, color: "var(--text-primary)", fontWeight: 600 }}>{title}</strong>
      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{children}</div>
    </div>
  );
}

function Pre({ children, style }) {
  return (
    <pre style={{ background: "var(--surface-canvas)", border: "1px solid var(--border-subtle)", padding: 8, borderRadius: 8, maxHeight: 260, overflow: "auto", whiteSpace: "pre-wrap", margin: 0, fontFamily: "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace", fontSize: 12, color: "var(--text-muted)", ...style }}>
      {children}
    </pre>
  );
}

function Label({ children }) {
  return <label style={{ display: "block", fontSize: 12, color: "var(--text-muted)", marginTop: 8, marginBottom: 4 }}>{children}</label>;
}

function Input(props) {
  return <input {...props} style={{ width: "100%", padding: "8px 10px", borderRadius: 8, border: "1px solid var(--border-subtle)", background: "var(--surface-card)", color: "var(--text-primary)", fontFamily: "inherit", fontSize: 13, boxSizing: "border-box", ...props.style }} />;
}
function Select(props) {
  return <select {...props} style={{ width: "100%", padding: "8px 10px", borderRadius: 8, border: "1px solid var(--border-subtle)", background: "var(--surface-card)", color: "var(--text-primary)", fontFamily: "inherit", fontSize: 13, boxSizing: "border-box", ...props.style }}>{props.children}</select>;
}
function Button({ children, onClick, variant, style, autoWidth }) {
  const base = { cursor: "pointer", padding: "8px 12px", borderRadius: 8, color: "var(--text-primary)", fontFamily: "inherit", fontSize: 13, width: autoWidth ? "auto" : "100%", boxSizing: "border-box" };
  const variants = {
    primary: { background: "var(--action-primary)", border: "1px solid var(--action-primary)", color: "var(--action-on-primary)" },
    ghost:   { background: "transparent", border: "1px solid var(--border-subtle)", color: "var(--text-muted)" },
    danger:  { background: "var(--surface-card)", border: "1px solid var(--status-error)", color: "var(--text-primary)" },
  };
  return <button type="button" onClick={onClick} style={{ ...base, ...(variants[variant || "primary"]), ...style }} onMouseEnter={e => e.currentTarget.style.filter = "brightness(1.12)"} onMouseLeave={e => e.currentTarget.style.filter = ""}>{children}</button>;
}

Object.assign(window, { Panel, StatusPill, Chip, Helper, Pre, Label, Input, Select, Button });
