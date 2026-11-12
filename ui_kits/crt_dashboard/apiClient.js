// apiClient.js — Centralized fetch surface for the CRT dashboard.
// Sets window.ApiClient. All dashboard fetch() calls go through here.
// No side effects, no state, pure fetch wrappers only.
// Loaded as a plain <script> (not Babel) before all JSX files.

(function () {
  "use strict";

  // The control plane serves both the UI and API on port 8787. Keep those
  // requests on the page's origin, including when it was opened by IP.
  var BASE = window.location.port === "8787" ? window.location.origin : "http://localhost:8787";

  function get(url, timeoutMs = 30000) {
    var controller = new AbortController();
    var timer = setTimeout(function () { controller.abort(); }, timeoutMs);
    return fetch(BASE + url, { signal: controller.signal }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status + " " + url);
      return r.json();
    }).finally(function () { clearTimeout(timer); });
  }

  window.ApiClient = {
    fetchResearchCapabilities: function () { return get("/api/research_capabilities"); },
    preflightResearch: function (body) { return fetch(BASE+'/api/research_execution/preflight',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json();}); },
    launchResearch: function (body) { return fetch(BASE+'/api/research_execution/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json();}); },
    fetchResearchResult: function (id) { return get('/api/research_execution/result?execution_id='+encodeURIComponent(id)); },
    fetchResearchTradeChart: function (id, tradeId) {
      return get('/api/research_execution/chart?'+new URLSearchParams({execution_id:id,trade_id:tradeId}), 120000);
    },
    listResearchExecutions: function (instrument) {
      if (!instrument) return get('/api/research_execution/list');
      return get('/api/research_execution/list?view=picker&instrument='+encodeURIComponent(instrument), 45000);
    },
    listResearchCorpora: function (instrument) { return get('/api/research_corpora?instrument='+encodeURIComponent(instrument)); },
    fetchResearchReadiness: function (instrument,run,method,direction) {
      return get('/api/research_readiness?instrument='+encodeURIComponent(instrument)+'&run_id='+encodeURIComponent(run)+'&method='+encodeURIComponent(method)+'&direction='+encodeURIComponent(direction));
    },
    fetchModelEvidence: function () { return get("/api/model_evidence"); },
    fetchJobStatus: function (id) { return get("/api/job_status?job_id=" + encodeURIComponent(id)); },
    fetchOpportunities: function (instrument, page, direction, outcome) {
      return get("/api/opportunities?instrument=" + encodeURIComponent(instrument) + "&page=" + encodeURIComponent(page || 1) + "&direction=" + encodeURIComponent(direction || "") + "&outcome=" + encodeURIComponent(outcome || ""));
    },
    fetchSystemHealth: function (instrument) {
      return get("/api/system_health?instrument=" + encodeURIComponent(instrument));
    },
    fetchRunEvidence: function (instrument, run_id) {
      return get("/api/run_evidence?instrument=" + encodeURIComponent(instrument) + "&run_id=" + encodeURIComponent(run_id || ""));
    },
    // Instrument discovery (reads from active prod config)
    fetchInstruments: function () {
      return get("/api/instruments", 15000);
    },

    // Per-instrument runtime status (model version, kill switch, trades_24h)
    fetchStatus: function (instrument) {
      return get("/api/status?instrument=" + encodeURIComponent(instrument));
    },

    // Per-instrument trade records
    fetchTrades: function (instrument) {
      return get("/api/trades?instrument=" + encodeURIComponent(instrument) + "&per_page=50");
    },

    // Per-instrument equity curve (cumulative PnL)
    fetchEquityCurve: function (instrument) {
      return get("/api/equity_curve?instrument=" + encodeURIComponent(instrument));
    },

    // Per-instrument opportunity / research stats
    fetchOpportunityStats: function (instrument) {
      return get("/api/opportunity_stats?instrument=" + encodeURIComponent(instrument));
    },

    // Per-instrument backtest runs (run dropdown) — results/run_<ts>_<INSTR>/
    fetchRuns: function (instrument) {
      return get("/api/runs?instrument=" + encodeURIComponent(instrument), 60000);
    },

    // Per-run consolidated Executive Overview payload
    fetchExecutive: function (instrument, run_id) {
      return get("/api/executive?instrument=" + encodeURIComponent(instrument) +
                 "&run_id=" + encodeURIComponent(run_id));
    },

    // Per-run OHLC + CRT-state (engine + resolver) + trades + event pins + gap bands +
    // dataset-integrity verdict, for the Trade Chart tab. `run_id` optional (defaults to
    // the latest run); `from`/`to` are ISO timestamps, optional (default: tail `limit` bars).
    fetchChartSeries: function (instrument, run_id, timeframe, limit, from_ts, to_ts) {
      var q = "/api/chart_series?instrument=" + encodeURIComponent(instrument);
      if (run_id)    q += "&run_id="   + encodeURIComponent(run_id);
      if (timeframe) q += "&timeframe=" + encodeURIComponent(timeframe);
      if (limit)     q += "&limit="    + encodeURIComponent(limit);
      if (from_ts)   q += "&from="     + encodeURIComponent(from_ts);
      if (to_ts)     q += "&to="       + encodeURIComponent(to_ts);
      return get(q);
    },

    // Per-instrument scan job history (list of scanner runs)
    fetchScanJobs: function (instrument) {
      return get("/api/scan_jobs?instrument=" + encodeURIComponent(instrument));
    },

    // Per-instrument analytics: scatter points + quarterly outcomes over time
    fetchOpportunityAnalytics: function (instrument) {
      return get("/api/opportunity_analytics?instrument=" + encodeURIComponent(instrument));
    },

    // Global model registries (not instrument-scoped)
    fetchModels:          function () { return get("/api/models"); },
    fetchZoneGateModels:  function () { return get("/api/zone_gate_models"); },
    fetchRRModels:        function () { return get("/api/rr_models"); },
    fetchTradeNetModels:  function () { return get("/api/tradenet_models"); },
    fetchBacktestHistory: function () { return get("/api/backtest_history"); },

    // Backtest Lab: strategies (config versions) / model sets / corpus range for an instrument
    fetchBacktestLabOptions: function (instrument) {
      return get("/api/backtest_lab/options?instrument=" + encodeURIComponent(instrument));
    },
    // Backtest Lab: everything the page shows for one run, optionally period-filtered
    fetchBacktestLab: function (instrument, run_id, start, end) {
      var q = "/api/backtest_lab?instrument=" + encodeURIComponent(instrument) +
              "&run_id=" + encodeURIComponent(run_id || "");
      if (start) q += "&start=" + encodeURIComponent(start);
      if (end)   q += "&end="   + encodeURIComponent(end);
      return get(q);
    },
    // Backtest Lab: cut the period's corpus window and start a backtest_v2 job
    launchBacktest: function (body) {
      return fetch(BASE + "/api/backtest_lab/run", {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify(body),
      }).then(function (r) { return r.json(); });
    },
    // Control-plane job status (queued / running / succeeded / failed)
    fetchJob: function (job_id) { return get("/runs/" + encodeURIComponent(job_id)); },
    listJobs: function () { return get("/runs"); },
    fetchJobLogTail: function (job_id, tail_bytes) {
      return get("/runs/" + encodeURIComponent(job_id) + "/logs?tail_bytes=" + encodeURIComponent(tail_bytes));
    },

    fetchKnowledgeSearch: function (q, opts) {
      opts = opts || {};
      var params = new URLSearchParams();
      params.set("q", q || "");
      if (opts.top_k) params.set("top_k", String(opts.top_k));
      if (opts.truth_class) params.set("truth_class", opts.truth_class);
      if (opts.include_historical === false) params.set("include_historical", "0");
      if (opts.explain) params.set("explain", "1");
      return get("/api/knowledge/search?" + params.toString());
    },
    fetchKnowledgeStatus: function () {
      return get("/api/knowledge/status");
    },

    fetchModelVersions:   function () { return get("/api/model_versions"); },

    // Groq AI explanation of a model's training results
    explainModel: function (model_type, version) {
      return fetch(BASE + "/api/explain_model", {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ model_type: model_type, version: version }),
      }).then(function (r) { return r.json(); });
    },
  };
})();
