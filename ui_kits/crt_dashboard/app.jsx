// app.jsx — Runtime Store + Shell
// Owns ALL runtime state. Pages are pure projections receiving data via props.
// ApiClient (window.ApiClient) is the only fetch surface.

const DASHBOARD_INSTRUMENTS_KEY = "crt_instruments";

function dashboardInstrumentList(values) {
  if (!Array.isArray(values)) return [];
  return [...new Set(values.filter(value => typeof value === "string" && /^[A-Z0-9_.-]{1,64}$/.test(value)))];
}

function cachedDashboardInstruments() {
  try { return dashboardInstrumentList(JSON.parse(localStorage.getItem(DASHBOARD_INSTRUMENTS_KEY))); }
  catch (_) { return []; }
}

function CrtDashboard() {
  // ── Navigation ────────────────────────────────────────────────────────────
  const link = new URLSearchParams(window.location.search);
  const workspaceRoute = readWorkspaceResult(link);
  const researchInspection = workspaceRoute?.inspect && workspaceRoute.result.kind==="research_execution";
  const linkedId = researchInspection ? workspaceRoute.result.id : workspaceRoute ? "" : link.get("execution_id") || "";
  const linkedExecutionId = researchExecutionIdValid(linkedId) ? linkedId : "";
  const linkedTimeframe = link.get("research_timeframe") || "";
  const researchTimeframe = /^[MHD]\d{1,2}$/.test(linkedTimeframe) ? linkedTimeframe : "";
  const openResearchHistory = !!(linkedExecutionId || researchTimeframe);
  const [activePage, setActivePage] = React.useState(openResearchHistory ? "Research" : "Client Demo");
  const [activeSub,  setActiveSub]  = React.useState(openResearchHistory ? "ResearchHistory" : "Client Demo");
  const [navigationOpen, setNavigationOpen] = React.useState(false);
  const [workspaceScope,setWorkspaceScope] = React.useState(()=>workspaceRoute?.scope || {category:"All checks",methodId:"performance",direction:"LONG"});
  const [selectedResult,setSelectedResult] = React.useState(()=>workspaceRoute?.result || null);
  const [restoreSavedScreen,setRestoreSavedScreen] = React.useState(()=>workspaceRoute?.inspect && workspaceRoute.result.kind==="saved_run");
  const [workspaceEvidence,setWorkspaceEvidence] = React.useState(null);
  const [researchNavigation,setResearchNavigation] = React.useState(null);
  const onWorkspaceEvidence = React.useCallback(value=>setWorkspaceEvidence(value),[]);
  window.__crtNav = navigate;

  // ── Instrument state ──────────────────────────────────────────────────────
  const [instruments, setInstruments] = React.useState(cachedDashboardInstruments);
  const [instrumentListLoading, setInstrumentListLoading] = React.useState(true);
  const [instrumentListError, setInstrumentListError] = React.useState("");
  const [instrumentListRetry, setInstrumentListRetry] = React.useState(0);
  const [selectedInstrument,setSelectedInstrument]= React.useState(
    () => workspaceRoute?.result.instrument || localStorage.getItem("crt_instrument") || "EURUSD"
  );
  const [instrumentLoading, setInstrumentLoading] = React.useState(false);
  const instrumentOptions = instruments.includes(selectedInstrument) ? instruments : [selectedInstrument, ...instruments];
  const loadDetailData = activePage !== "Client Demo" && activePage !== "Research";

  // ── Run state (per-instrument backtest runs) ──────────────────────────────
  const [runs,              setRuns]              = React.useState([]);
  const selectedRun=selectedResult?.kind==="saved_run" && selectedResult.instrument===selectedInstrument ? selectedResult.id : "";
  const [runLoading,        setRunLoading]        = React.useState(true);
  const [runListError,      setRunListError]      = React.useState("");
  const [runListRetry,      setRunListRetry]      = React.useState(0);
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

  // Instrument discovery has its own loading and retry state.
  React.useEffect(() => {
    let cancelled = false;
    setInstrumentListLoading(true);
    setInstrumentListError("");
    window.ApiClient.fetchInstruments().then(value => {
      if (cancelled) return;
      const list = dashboardInstrumentList(value.instruments);
      if (!list.length) throw new Error("The server returned no instrument list.");
      setInstruments(list);
      try { localStorage.setItem(DASHBOARD_INSTRUMENTS_KEY, JSON.stringify(list)); } catch (_) {}
    }).catch(error => {
      if (!cancelled) setInstrumentListError(error.name === "AbortError" ? "Instrument discovery timed out." : error.message);
    }).finally(() => {
      if (!cancelled) setInstrumentListLoading(false);
    });
    return () => { cancelled = true; };
  }, [refreshKey, instrumentListRetry]);

  React.useEffect(() => {
    localStorage.setItem("crt_instrument", selectedInstrument);
    setStatus(null);
  }, [selectedInstrument]);

  React.useEffect(() => {
    let cancelled = false;
    setRunLoading(true);
    setRunListError("");
    setRuns([]);
    window.ApiClient.fetchRuns(selectedInstrument).then(value => {
      if (cancelled) return;
      if (!Array.isArray(value.runs)) throw new Error(value.error || "Invalid run list response");
      setRuns(value.runs);
    }).catch(error => {
      if (cancelled) return;
      setRuns([]);
      setRunListError(error.name === "AbortError" ? "The saved-run request timed out." : error.message);
    }).finally(() => {
      if (!cancelled) setRunLoading(false);
    });
    return () => { cancelled = true; };
  }, [selectedInstrument, refreshKey, runListRetry]);

  // Load the other dashboard data when a screen needs it.
  React.useEffect(() => {
    if (!loadDetailData) {
      setInstrumentLoading(false);
      return;
    }
    let cancelled = false;
    setInstrumentLoading(true);
    setStatus(null);
    setTrades([]);
    setTradeKpis(null);
    setEquity([]);
    setOppStats(null);
    setScanJobs([]);
    setOpportunityAnalytics(null);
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
    ]).then(([sR, tR, eR, oR, mR, zgR, rrR, tnR, btR, sjR, oaR]) => {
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

      setInstrumentLoading(false);
    });
    return () => { cancelled = true; };
  }, [selectedInstrument, refreshKey, loadDetailData]);

  // ── 30s lightweight refresh (status + trades + equity only) ──────────────
  React.useEffect(() => {
    if (!loadDetailData) return;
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
  }, [selectedInstrument, loadDetailData]);

  // ── Executive Overview (run-scoped): fetch when both instrument + run set ──
  const execReady = !!selectedInstrument && !!selectedRun;
  const workspaceSavedRun=runs.find(run=>run.run_id===selectedRun);
  const workspaceReady=execReady && !runLoading && !!workspaceSavedRun && workspaceEvidence?.ready && workspaceEvidence.instrument===selectedInstrument && workspaceEvidence.run===selectedRun;

  const workspaceSidebar=activePage==="Client Demo" && workspaceEvidence?.refreshKey===refreshKey
    ? workspaceResearchSidebar(workspaceEvidence.report,selectedResult,workspaceScope) : null;

  function setSelectedRun(id) {
    setRestoreSavedScreen(false);
    setSelectedResult(id ? {kind:"saved_run",instrument:selectedInstrument,id} : null);
    if(selectedResult?.kind==="research_execution" || researchNavigation){
      setWorkspaceScope({category:"All checks",methodId:"performance",direction:"LONG"});
      if(activeSub==="ResearchHistory"){
        window.history.replaceState(window.history.state,"",window.location.pathname);
        setActivePage("Client Demo");
        setActiveSub("Client Demo");
      }
    }
  }

  function selectResearchResult(id) {
    setRestoreSavedScreen(false);
    setSelectedResult({kind:"research_execution",instrument:selectedInstrument,id});
    setWorkspaceScope({category:"Directional research",methodId:"overview",direction:"LONG"});
  }

  React.useEffect(()=>{
    if(activePage!=="Client Demo" || restoreSavedScreen)return;
    const url=new URL(window.location.href);
    if(selectedResult){
      const destination=workspaceResultHref(selectedResult,workspaceScope);
      if(url.search!==destination)window.history.replaceState(window.history.state,"",destination);
    }else if(readWorkspaceResult(url.searchParams)){
      window.history.replaceState(window.history.state,"",url.pathname);
    }
  },[selectedResult,workspaceScope,activePage,restoreSavedScreen]);

  React.useEffect(()=>{
    function restoreWorkspaceLocation(){
      const url=new URL(window.location.href);
      const route=readWorkspaceResult(url.searchParams);
      const legacyResearch=!route && (researchExecutionIdValid(url.searchParams.get("execution_id") || "") || url.searchParams.has("research_timeframe"));
      const report=route?.inspect && route.result.kind==="research_execution";
      setSelectedResult(route?.result || null);
      if(route){setSelectedInstrument(route.result.instrument);setWorkspaceScope(route.scope);}
      setRestoreSavedScreen(!!route?.inspect && route.result.kind==="saved_run");
      setActivePage(report || legacyResearch?"Research":"Client Demo");
      setActiveSub(report || legacyResearch?"ResearchHistory":"Client Demo");
    }
    window.addEventListener("popstate",restoreWorkspaceLocation);
    return ()=>window.removeEventListener("popstate",restoreWorkspaceLocation);
  },[]);

  React.useEffect(()=>{
    if(!restoreSavedScreen || !workspaceReady)return;
    const method=workspaceMethodById(workspaceScope.methodId);
    setRestoreSavedScreen(false);
    if(workspaceSavedMethodEnabled(method,true,workspaceSavedRun) && !method.export)navigate(method.page,method.sub || method.page);
  },[restoreSavedScreen,workspaceReady,workspaceScope.methodId]);

  function openWorkspaceCheck(id) {
    if(!selectedResult)return;
    const scope={...workspaceScope,methodId:id};
    if(selectedResult.kind==="research_execution"){
      window.history.replaceState(window.history.state,"",workspaceResultHref(selectedResult,scope));
      window.location.assign(workspaceResultHref(selectedResult,scope,true));
      return;
    }
    const method=workspaceMethodById(id);
    if(!workspaceReady || !workspaceSavedMethodEnabled(method,true,workspaceSavedRun) || method.export)return;
    if(scope.category!=="All checks")scope.category=method.category;
    setWorkspaceScope(scope);
    window.history.replaceState(window.history.state,"",workspaceResultHref(selectedResult,scope));
    window.history.pushState(null,"",workspaceResultHref(selectedResult,scope,true));
    navigate(method.page,method.sub || method.page);
  }

  function navigate(page, sub) {
    if (!workspaceCanNavigate(page,workspaceReady,activePage)) return;
    if (activeSub==="ResearchHistory" && sub!=="ResearchHistory") {
      const url=new URL(window.location.href);
      if(page==="Client Demo" && researchNavigation?.instrument){
        const {instrument,executionId,view}=researchNavigation;
        const result={kind:"research_execution",instrument,id:executionId};
        const scope={...workspaceScope,category:researchInspection?workspaceScope.category:"Directional research",
          methodId:view==="coverage"?"overview":view};
        setSelectedInstrument(instrument);
        setSelectedResult(result);
        setWorkspaceScope(scope);
        window.history.replaceState(window.history.state,"",workspaceResultHref(result,scope));
      }else{
        for(const key of ["execution_id","research_view","research_timeframe","trade_id","screen"])url.searchParams.delete(key);
        if(url.href!==window.location.href)window.history.replaceState(window.history.state,"",url);
      }
    }
    if(page==="Client Demo")setRestoreSavedScreen(false);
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
    linkedExecutionId,
    linkedResearchInstrument:researchInspection ? workspaceRoute.result.instrument : "",
    researchTimeframe,
    onWorkspaceScopeChange:setWorkspaceScope,
    onWorkspaceEvidence,
    onResearchNavigation:setResearchNavigation,
    selectedResult,
    selectResearchResult,
    openWorkspaceCheck,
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
    runListError,
    retryRunList: () => setRunListRetry(attempt => attempt + 1),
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
        instruments={instrumentOptions}
        selectedInstrument={selectedInstrument}
        instrumentLoading={instrumentListLoading}
        status={status}
        onInstrumentChange={(inst) => {
          if (inst === selectedInstrument) return;
          localStorage.removeItem("crt_run");
          setRuns([]);
          setRunLoading(true);
          setRunListError("");
          setSelectedInstrument(inst);
          setSelectedRun("");
        }}
        runs={runs}
        selectedRun={selectedRun}
        runLoading={runLoading}
        onRunChange={setSelectedRun}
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
          researchNavigation={activeSub==="ResearchHistory" ? researchNavigation : workspaceSidebar}
          execDisabled={!execReady}
          workspaceOnly
        />
        <main className="content-area" id="main-content" tabIndex={-1}>
          <OperationsControl selectedInstrument={selectedInstrument} selectedRun={selectedRun}/>
          {instrumentListError && <div className="data-notice" role="alert">
            <strong>{instrumentListError}</strong>
            <p>{instruments.length ? "Showing the last loaded instrument list." : "Showing the selected instrument while the list is unavailable."}</p>
            <button className="btn outline" onClick={() => setInstrumentListRetry(attempt => attempt + 1)}>Retry instruments</button>
          </div>}
          {activePage!=="Client Demo" && <div className="workspace-return"><button className="btn outline" onClick={()=>navigate("Client Demo")}>← Back to Client Workspace</button><span className="muted">Choose another check from Research-method coverage.</span></div>}
          <div className="showcase-toolbar">
            <div className="workspace-context">{activeSub==="ResearchHistory" && researchNavigation
              ? <><strong>{researchNavigation.instrument} · Research execution</strong><span className="muted">{researchNavigation.executionId.slice(0,12)}</span></>
              : activePage==="Client Demo" && selectedResult?.kind==="research_execution"
              ? <><strong>{selectedInstrument} · Research execution selected</strong><span className="muted">{selectedResult.id.slice(0,12)}</span></>
              : <><strong>{selectedInstrument} · {selectedRun ? "Saved-run workspace" : "Choose a saved run"}</strong><span className="muted">{instrumentListLoading ? "Loading instruments…" : instrumentListError ? "Instrument list unavailable" : instrumentLoading ? "Loading page data…" : "Instrument list loaded"}{selectedRun ? ` · ${selectedRun}` : " · Select a run above to inspect recorded results."}</span></>}</div>
            <div className="toolbar-actions">
              <button className="btn outline" onClick={() => setShowGuide(v => !v)} aria-expanded={showGuide}>Showcase guide</button>
              <button className="btn outline" onClick={() => setRefreshKey(k => k + 1)}>Refresh data</button>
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
