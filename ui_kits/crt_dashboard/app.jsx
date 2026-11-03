// app.jsx — Runtime Store + Shell
// Owns ALL runtime state. Pages are pure projections receiving data via props.
// ApiClient (window.ApiClient) is the only fetch surface.

function CrtDashboard() {
  // ── Navigation ────────────────────────────────────────────────────────────
  const [activePage, setActivePage] = React.useState("Client Demo");
  const [activeSub,  setActiveSub]  = React.useState("Client Demo");
  const [navigationOpen, setNavigationOpen] = React.useState(false);
  const [workspaceScope,setWorkspaceScope] = React.useState({category:"All checks",methodId:"performance",direction:"LONG"});
  const [workspaceEvidence,setWorkspaceEvidence] = React.useState(null);
  const onWorkspaceEvidence = React.useCallback(value=>setWorkspaceEvidence(value),[]);
  window.__crtNav = navigate;

  // ── Instrument state ──────────────────────────────────────────────────────
  const [instruments,       setInstruments]       = React.useState(["EURUSD"]);
  const [selectedInstrument,setSelectedInstrument]= React.useState(
    () => localStorage.getItem("crt_instrument") || "EURUSD"
  );
  const [instrumentLoading, setInstrumentLoading] = React.useState(true);

  // ── Run state (per-instrument backtest runs) ──────────────────────────────
  const [runs,              setRuns]              = React.useState([]);
  const [selectedRun,       setSelectedRun]       = React.useState("");
  const [runLoading,        setRunLoading]        = React.useState(false);
  // Consolidated Executive Overview payload for (instrument, run).
  const [executive,         setExecutive]         = React.useState(null);
  const [refreshKey, setRefreshKey] = React.useState(0);
  const [executiveError, setExecutiveError] = React.useState("");
  const [showGuide, setShowGuide] = React.useState(false);

  // ── Runtime data state ────────────────────────────────────────────────────
  const [status,         setStatus]         = React.useState(null);
  const [trades,         setTrades]         = React.useState([]);
  const [tradeKpis,      setTradeKpis]      = React.useState(null);
  const [equity,         setEquity]         = React.useState([]);
  const [oppStats,       setOppStats]       = React.useState(null);

  // ── Global (non-instrument-scoped) registry data ──────────────────────────
  const [models,         setModels]         = React.useState([]);
  const [zoneModels,     setZoneModels]     = React.useState([]);
  const [rrModels,       setRrModels]       = React.useState([]);
  const [tradenetModels, setTradenetModels] = React.useState([]);
  const [backtestHistory,setBacktestHistory]= React.useState([]);
  const [scanJobs,             setScanJobs]             = React.useState([]);
  const [opportunityAnalytics, setOpportunityAnalytics] = React.useState(null);

  // ── Helpers ───────────────────────────────────────────────────────────────
  function mapTrades(recs) {
    return (recs || []).map(t => ({
      id:         t.trade_id  || "—",
      time:       t.opened_at ? t.opened_at.slice(0, 16).replace("T", " ") : "—",
      dir:        (t.direction || "").toUpperCase(),
      entry:      "—",
      exit:       "—",
      rr:         +(t.pnl_rr_net || 0),
      result:     (t.exit_reason || "").toUpperCase().includes("TP") ? "TP" : "SL",
      session:    t.session    || "—",
      exitReason: t.exit_reason|| "—",
      conf:       t.risk_score != null ? +t.risk_score : null,
      regime:     t.volatility_regime_label || "—",
    }));
  }

  function deriveTradeKpis(recs) {
    if (!recs || recs.length === 0) return null;
    const wins     = recs.filter(t => (t.pnl_rr_net || 0) > 0);
    const total    = recs.length;
    const totalPnl = recs.reduce((s, t) => s + (t.pnl_rr_net || 0), 0);
    const avgW     = wins.length ? wins.reduce((s,t)=>s+t.pnl_rr_net,0)/wins.length : 0;
    const losses   = recs.filter(t => (t.pnl_rr_net||0) <= 0);
    const avgL     = losses.length ? losses.reduce((s,t)=>s+Math.abs(t.pnl_rr_net||0),0)/losses.length : 1;
    return {
      totalPnl:     (totalPnl >= 0 ? "+" : "") + totalPnl.toFixed(2),
      winRate:      ((wins.length / total) * 100).toFixed(2) + "%",
      profitFactor: avgL ? (avgW * wins.length / (avgL * losses.length || 1)).toFixed(2) : "—",
      expectancy:   (totalPnl / total).toFixed(2),
      avgRR:        avgW.toFixed(2) + " / -" + avgL.toFixed(2),
      maxDD:        "—",
    };
  }

  function mapEquity(pts) {
    return (pts || []).map(p => +(p.cumulative_pnl_rr || 0));
  }

  // ── On mount: fetch instrument list ──────────────────────────────────────
  React.useEffect(() => {
    window.ApiClient.fetchInstruments()
      .then(d => {
        const list = d.instruments || ["EURUSD"];
        setInstruments(list);
        // Validate stored instrument is still valid
        const stored = localStorage.getItem("crt_instrument");
        if (stored && !list.includes(stored)) {
          localStorage.setItem("crt_instrument", list[0]);
          setSelectedInstrument(list[0]);
        }
      })
      .catch(() => {/* keep default ["EURUSD"] */});
  }, []);

  // ── On mount + instrument change: full data reload ────────────────────────
  React.useEffect(() => {
    let cancelled = false;
    setInstrumentLoading(true);
    setRunLoading(true);
    setStatus(null);
    setTrades([]);
    setTradeKpis(null);
    setEquity([]);
    setOppStats(null);
    setScanJobs([]);
    setOpportunityAnalytics(null);
    localStorage.setItem("crt_instrument", selectedInstrument);

    Promise.allSettled([
      window.ApiClient.fetchStatus(selectedInstrument),
      window.ApiClient.fetchTrades(selectedInstrument),
      window.ApiClient.fetchEquityCurve(selectedInstrument),
      window.ApiClient.fetchOpportunityStats(selectedInstrument),
      window.ApiClient.fetchModels(),
      window.ApiClient.fetchZoneGateModels(),
      window.ApiClient.fetchRRModels(),
      window.ApiClient.fetchTradeNetModels(),
      window.ApiClient.fetchBacktestHistory(),
      window.ApiClient.fetchScanJobs(selectedInstrument),
      window.ApiClient.fetchOpportunityAnalytics(selectedInstrument),
      window.ApiClient.fetchRuns(selectedInstrument),
    ]).then(([sR, tR, eR, oR, mR, zgR, rrR, tnR, btR, sjR, oaR, rR]) => {
      if (cancelled) return;
      if (sR.status === "fulfilled") setStatus(sR.value);

      if (tR.status === "fulfilled") {
        const recs = tR.value.records || [];
        setTrades(mapTrades(recs));
        setTradeKpis(deriveTradeKpis(recs));
      }

      if (eR.status === "fulfilled") setEquity(mapEquity(eR.value.curve));
      if (oR.status === "fulfilled") setOppStats(oR.value);

      if (mR.status  === "fulfilled") {
        setModels((mR.value.models || []).map(m => ({
          ver:        m.version || "—",
          type:       "Gaussian (ML)",
          corr:       +(m.corr_expected_rr  || 0),
          cal:        +(m.calibration_error || 0),
          trained:    (m.trained_at || "—").slice(0, 10),
          samples:    m.n_train || null,
          status:     m.active ? "ACTIVE" : "Archived",
          action:     m.active ? "Active" : "Promote",
          run_id:     m.run_id     || null,
          instrument: m.instrument || null,
        })));
      }
      if (zgR.status === "fulfilled") {
        setZoneModels((zgR.value.models || []).map(m => ({
          ver:        m.version || "—",
          nZones:     m.n_zones || 0,
          nClusters:  m.n_clusters_requested || 0,
          trained:    (m.trained_at || "—").slice(0, 10),
          modelFile:  (m.model_file || "").split(/[\\/]/).pop() || "—",
          fileExists: !!m.file_exists,
          status:     m.active ? "ACTIVE" : "Archived",
          action:     m.active ? "Active" : "Promote",
          run_id:     m.run_id     || null,
          instrument: m.instrument || null,
        })));
      }
      if (rrR.status === "fulfilled") {
        setRrModels((rrR.value.models || []).map(m => ({
          ver:         m.version || "—",
          samples:     m.n_samples,
          features:    m.n_features || 35,
          ridgeAlpha:  m.ridge_alpha,
          modelExists: !!m.model_exists,
          trained:     (m.trained_at || "—").slice(0, 10),
          status:      m.active ? "ACTIVE" : "Archived",
          action:      m.active ? "Active" : "Promote",
          run_id:      m.run_id     || null,
          instrument:  m.instrument || null,
        })));
      }
      if (tnR.status === "fulfilled") {
        setTradenetModels((tnR.value.models || []).map(m => ({
          ver:        m.version || "—",
          modelFile:  (m.model_file || "").split(/[\\/]/).pop() || "—",
          trained:    (m.trained_at || "—").slice(0, 10),
          fileExists: !!m.file_exists,
          status:     m.active ? "ACTIVE" : "Archived",
          action:     m.active ? "Active" : "Promote",
          run_id:     m.run_id     || null,
          instrument: m.instrument || null,
        })));
      }
      if (btR.status === "fulfilled") {
        setBacktestHistory((btR.value.backtests || []).map(b => ({
          ver:      b.version || "—",
          type:     "Gaussian",
          corr:     +(b.corr_expected_rr || 0),
          cal:      +(b.calibration_error || 0),
          trained:  b.trained_at ? b.trained_at.slice(0, 10) : "—",
          samples:  b.n_samples || 0,
          verdict:  b.verdict || "—",
          approved: !!b.integration_approved,
        })));
      }
      if (sjR.status === "fulfilled") setScanJobs(sjR.value.jobs || []);
      if (oaR.status === "fulfilled") setOpportunityAnalytics(oaR.value);

      if (rR.status === "fulfilled") {
        const list = rR.value.runs || [];
        setRuns(list);
        const ids = list.map(r => r.run_id);
        // Selecting a run is an explicit workspace step, never an automatic default.
        setSelectedRun(current=>ids.includes(current)?current:"");
      } else {
        setRuns([]);
      }
      setRunLoading(false);

      setInstrumentLoading(false);
    });
    return () => { cancelled = true; };
  }, [selectedInstrument, refreshKey]);

  // ── 30s lightweight refresh (status + trades + equity only) ──────────────
  React.useEffect(() => {
    let cancelled = false;
    const id = setInterval(function () {
      Promise.allSettled([
        window.ApiClient.fetchStatus(selectedInstrument),
        window.ApiClient.fetchTrades(selectedInstrument),
        window.ApiClient.fetchEquityCurve(selectedInstrument),
      ]).then(function ([sR, tR, eR]) {
        if (cancelled) return;
        if (sR.status === "fulfilled") setStatus(sR.value);
        if (tR.status === "fulfilled") {
          const recs = tR.value.records || [];
          setTrades(mapTrades(recs));
          setTradeKpis(deriveTradeKpis(recs));
        }
        if (eR.status === "fulfilled") setEquity(mapEquity(eR.value.curve));
      });
    }, 30000);
    return function () { cancelled = true; clearInterval(id); };
  }, [selectedInstrument]);

  // ── Executive Overview (run-scoped): fetch when both instrument + run set ──
  const execReady = !!selectedInstrument && !!selectedRun;
  const workspaceReady=execReady && !runLoading && runs.some(run=>run.run_id===selectedRun) && workspaceEvidence?.ready && workspaceEvidence.instrument===selectedInstrument && workspaceEvidence.run===selectedRun;
  function navigate(page, sub) {
    if (!workspaceCanNavigate(page,workspaceReady,activePage)) return;
    setActivePage(page);
    setActiveSub(sub || page);
    setNavigationOpen(false);
    document.getElementById("main-content")?.scrollTo({top:0});
  }
  React.useEffect(()=>{if(activePage!=="Client Demo" && activePage!=="Admin" && activePage!=="Research" && !workspaceReady){setActivePage("Client Demo");setActiveSub("Client Demo");}},[selectedInstrument,selectedRun,workspaceReady,activePage]);
  React.useEffect(() => {
    let cancelled = false;
    setExecutive(null);
    setExecutiveError("");
    if (!execReady) { setExecutive(null); return; }
    window.ApiClient.fetchExecutive(selectedInstrument, selectedRun)
      .then(d => { if (cancelled) return; setExecutive(d); localStorage.setItem("crt_run", selectedRun); })
      .catch(e => { if (!cancelled) { setExecutive(null); setExecutiveError(e.message); } });
    return () => { cancelled = true; };
  }, [selectedInstrument, selectedRun, refreshKey]);

  // Re-read the run list (e.g. after a Backtest Lab launch finishes) and
  // optionally select a run from it; resolves with the fresh list.
  function refreshRuns(selectId) {
    return window.ApiClient.fetchRuns(selectedInstrument).then(d => {
      const list = d.runs || [];
      setRuns(list);
      if (selectId && list.some(r => r.run_id === selectId)) setSelectedRun(selectId);
      return list;
    });
  }

  // ── Shared runtime props (passed to every page) ───────────────────────────
  const runtimeProps = {
    navigate,
    workspaceScope,
    onWorkspaceScopeChange:setWorkspaceScope,
    onWorkspaceEvidence,
    initialDirection:workspaceMethodDirection(workspaceMethodById(workspaceScope.methodId),workspaceScope.direction),
    refreshKey,
    refreshDashboard: () => setRefreshKey(k => k + 1),
    executiveError,
    setSelectedRun,
    refreshRuns,
    selectedInstrument,
    instruments,
    instrumentLoading,
    runs,
    selectedRun,
    runLoading,
    execReady,
    executive,
    status,
    trades,
    tradeKpis,
    equity,
    oppStats,
    models,
    zoneModels,
    rrModels,
    tradenetModels,
    backtestHistory,
    scanJobs,
    opportunityAnalytics,
    // Setters needed by pages that promote/mutate registry data
    setModels,
    setZoneModels,
    setRrModels,
    setTradenetModels,
  };

  // ── Pages ─────────────────────────────────────────────────────────────────
  const PAGES = [
    { id: "Client Demo", Component: ClientWorkspace },
    { id: "Executive",    Component: ExecutivePage    },
    { id: "Runtime",      Component: RuntimePage      },
    { id: "Research",     Component: ResearchPage     },
    { id: "Validation",   Component: ValidationPage   },
    { id: "Models",       Component: ModelsPage       },
    { id: "Trades",       Component: TradesPage       },
    { id: "Backtests",    Component: BacktestsPage    },
    { id: "System",       Component: SystemPage       },
    { id: "Intelligence", Component: IntelligencePage },
    { id: "Replay Lab",   Component: ReplayPage       },
    { id: "Knowledge",    Component: KnowledgePage    },
    { id: "Admin",        Component: AdminPage        },
  ];
  const active = PAGES.find(p => p.id === activePage) || PAGES[0];

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <TopBar
        activePage={activePage}
        onNav={navigate}
        instruments={instruments}
        selectedInstrument={selectedInstrument}
        instrumentLoading={instrumentLoading}
        status={status}
        onInstrumentChange={(inst) => { if (inst === selectedInstrument) return; localStorage.removeItem("crt_run"); setSelectedInstrument(inst); setSelectedRun(""); }}
        runs={runs}
        selectedRun={selectedRun}
        runLoading={runLoading}
        onRunChange={(r) => setSelectedRun(r)}
        execDisabled={!execReady}
        workspaceOnly
      />
      <button className="mobile-navigation-toggle" type="button" onClick={() => navigate("Client Demo")}>
        <span>{activePage === "Client Demo" ? "Client Workspace" : activePage}</span><span>{activePage === "Client Demo" ? "Workspace home" : "Back to workspace ←"}</span>
      </button>
      <div className="app-body">
        <SidebarNew
          activePage={activePage}
          activeSub={activeSub}
          onNav={navigate}
          navigationOpen={navigationOpen}
          execDisabled={!execReady}
          workspaceOnly
        />
        <main className="content-area" id="main-content" tabIndex={-1}>
          <OperationsControl selectedInstrument={selectedInstrument} selectedRun={selectedRun}/>
          {activePage!=="Client Demo" && <div className="workspace-return"><button className="btn outline" onClick={()=>navigate("Client Demo")}>← Back to Client Workspace</button><span className="muted">Choose another check from Research-method coverage.</span></div>}
          <div className="showcase-toolbar">
            <div className="workspace-context"><strong>{selectedInstrument} · {selectedRun ? "Saved-run workspace" : "Choose a saved run"}</strong><span className="muted">{instrumentLoading ? "Loading data…" : status ? "Backend available" : "Backend unavailable"}{selectedRun ? ` · ${selectedRun}` : " · Select a run above to inspect recorded results."}</span></div>
            <div className="toolbar-actions">
              <button className="btn outline" onClick={() => setShowGuide(v => !v)} aria-expanded={showGuide}>Showcase guide</button>
              <button className="btn outline" onClick={() => setRefreshKey(k => k + 1)} disabled={instrumentLoading}>Refresh data</button>
            </div>
          </div>
          {showGuide && <section className="card showcase-guide" aria-label="Showcase guide">
            <h2>Explore the trading workflow</h2><p>Select an instrument and saved run, then explore its performance, candle replay and model registry. Saved results describe historical runs.</p>
            <div className="toolbar-actions"><button className="btn outline" onClick={()=>navigate("Client Demo")}>Choose a check in Client Workspace</button></div>
            <p className="muted">Runtime and Intelligence use recorded event artifacts with explicit sample boundaries. Model promotion and backtest launch buttons perform real actions.</p>
          </section>}
          <active.Component
            activeSub={activeSub}
            setActiveSub={setActiveSub}
            {...runtimeProps}
          />
        </main>
      </div>
    </div>
  );
}

// Mount immediately — realData.js is being phased out
window.CrtDashboard = CrtDashboard;
ReactDOM.createRoot(document.getElementById("root")).render(<CrtDashboard />);
