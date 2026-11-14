function Header({ view, setView, onHelp }) {
  const btn = (label, target) => (
    <button className="control-tab" type="button" aria-current={view === target ? "page" : undefined}
      onClick={() => setView(target)}>
      {label}
    </button>
  );
  return (
    <header className="control-header">
      <div>
        <h1>CRT Web Control Plane</h1>
        <p>Data Prep → Tuning → Validation &amp; Promotion → Replay &amp; Backtest → Live Runner</p>
      </div>
      <nav aria-label="Control Plane views">
        {btn("Runs", "runs")}
        {btn("Dashboard", "dashboard")}
        {btn("Workflow", "workflow")}
        {btn("Explore", "explore")}
        {btn("Agent", "agent")}
        <Button autoWidth onClick={onHelp}>Help / Start Tour</Button>
      </nav>
    </header>
  );
}
window.Header = Header;
