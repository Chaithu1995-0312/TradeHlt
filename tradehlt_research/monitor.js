"use strict";
const $ = id => document.getElementById(id);
const ui = {tab:"overview",overview:null,detail:null,run:null,loading:false,selection:0};
const tabs = {"overview":"Overview","trace":"Execution trace","responses":"Framework responses","evaluation":"Evaluation","frameworks":"Framework inventory"};
const metricLabels = {id_context_precision:"Context precision",id_context_recall:"Context recall",tool_exact_match:"Tool exact match",reflection_faithfulness:"Reflection faithfulness",reference_context_agreement:"Reference agreement"};
const esc = value => String(value ?? "—").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num = value => typeof value === "number" && Number.isFinite(value) ? value : null;
const txt = value => value == null ? "—" : (typeof value==="object"?JSON.stringify(value):String(value));
const nice = value => String(value??"unknown").replaceAll("_"," ").replaceAll("-"," ");
const time = value => value ? new Date(value).toLocaleString(undefined,{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",second:"2-digit"}) : "—";
const dur = value => num(value)===null?"—":value>=1000?(value/1000).toFixed(2)+" s":Math.round(value)+" ms";
const short = value => String(value??"").slice(0,12);
const tone = value => ["finished","measured","scored","linked_discovery_record","UNSET","OK"].includes(value)?"ok":
    ["failed","ERROR","unavailable","missing_or_mismatched_result"].includes(value)?"bad":
    ["running"].includes(value)?"blue":["stale","step_limit","not_requested","trace_only"].includes(value)?"warn":"";
const pill = value => '<span class="pill '+tone(value)+'">'+esc(nice(value))+'</span>';
const panel=(title,subtitle,body,tail="")=>`<section class="panel"><div class="section-head"><div><h2>${esc(title)}</h2>${subtitle?'<p>'+esc(subtitle)+'</p>':""}</div>${tail}</div>${body}</section>`;
const box=(label,value,sub)=>`<div class="card"><span class="metric">${esc(label)}</span><strong>${esc(value)}</strong><div class="sub">${esc(sub)}</div></div>`;
const empty=(title,body,command="")=>`<div class="empty"><strong>${esc(title)}</strong>${esc(body)}${command?"<code>"+esc(command)+"</code>":""}</div>`;
const detail = (title,value,open=false)=>`<details ${open?"open":""}><summary>${esc(title)}</summary><pre>${esc(JSON.stringify(value,null,2))}</pre></details>`;
const dl = values=>'<dl>'+Object.entries(values).map(([k,v])=>`<dt>${esc(nice(k))}</dt><dd>${esc(txt(v))}</dd>`).join("")+'</dl>';
const get = async path => {const r=await fetch(path,{cache:"no-store"});if(!r.ok) throw new Error("Monitor record unavailable (HTTP "+r.status+")");return r.json();};
function setTab(tab) {
    ui.tab=tab;
    $("pageTitle").textContent=tabs[tab];
    document.querySelectorAll(".nav").forEach(b=>{b.classList.toggle("active",b.dataset.tab===tab);b.setAttribute("aria-current",b.dataset.tab===tab?"page":"false");});
    render();
}
function selectRun(id) {ui.run=id;ui.detail=null;ui.selection++; $("run").value=id;render();refresh(true);}
function syncRunSelector(){
    const select=$("run"), runs=ui.overview?.runs??[];
    const old=ui.run;
    if (!runs.some(r=>r.id===old)) ui.run=runs[0]?.id??null;
    select.replaceChildren();
    if(!runs.length){const opt=new Option("No observed runs","");select.append(opt);select.disabled=true;}
    else {
        select.disabled=false;
        for(const r of runs) select.append(new Option(`${nice(r.command??"trace")} · ${short(r.id)} · ${nice(r.state)} · ${time(r.updated)}`,r.id));
        select.value=ui.run;
    }
}
async function refresh(force=false){
    if(ui.loading&&!force)return;
    const selection=++ui.selection;
    ui.loading=true;
    try {
        const overview=await get("/api/overview");
        if(selection!==ui.selection)return;
        ui.overview=overview;
        syncRunSelector();
        let d=null;
        if(ui.run)d=await get("/api/run?id="+encodeURIComponent(ui.run));
        if(selection!==ui.selection)return;
        // Avoid collapsing expanded record inspectors on every background poll.
        const changed=JSON.stringify(ui.detail)!==JSON.stringify(d);
        ui.detail=d;
        $("demoBanner").hidden=!overview.demo;
        $("errorBanner").hidden=true;
        $("refreshState").textContent=overview.demo?"Demo data":"Updated "+new Date().toLocaleTimeString();
        if(changed||force||ui.tab==="overview"||ui.tab==="frameworks")render();
    }catch(err){
        if(selection===ui.selection){
            $("errorBanner").textContent=err.message;$("errorBanner").hidden=false;$("refreshState").textContent="Refresh failed";
        }
    }finally{if(selection===ui.selection)ui.loading=false;}
}
function runTable(){
    const runs=ui.overview?.runs??[];
    if(!runs.length)return empty("No observed runs yet","Start a reviewed research cycle with observation enabled. This page only reads saved records and does not run the model.","python -m tradehlt_research research --source … --admission … --observe");
    return '<div class="table-wrap"><table><thead><tr><th>Run</th><th>Operation</th><th>Updated</th><th>State</th><th>Time</th><th>Errors</th></tr></thead><tbody>'+
      runs.map(r=>`<tr><td><button class="link mono" data-run="${esc(r.id)}">${esc(short(r.id))}</button></td><td>${esc(nice(r.command))}</td><td>${esc(time(r.updated))}</td><td>${pill(r.state)}</td><td>${esc(dur(r.metrics?.duration_ms))}</td><td>${esc(r.metrics?.error_spans??"—")}</td></tr>`).join("")+"</tbody></table></div>";
}
function inventory(compact=false){
    const list=ui.overview?.frameworks??[];
    const found=list.filter(x=>x.version).length;
    const items=list.map(f=>`<div class="framework"><h3>${esc(f.name)}</h3><p>${esc(f.role)}</p><span class="pill ${f.version?"ok":"warn"}">${f.version?esc(f.version):"Not installed"}</span></div>`).join("");
    if(!list.length)return empty("Inventory unavailable","Refresh the monitor.");
    return panel(compact?"Framework availability":"Installed framework inventory",
      "Installed packages are not proof of successful execution.",'<div class="framework-grid">'+items+"</div>",`<span class="pill blue">${found} / ${list.length} installed</span>`);
}
const roots = summary => Object.keys(summary?.metrics??{}).length>0;
function cards(){
    const m=ui.detail?.summary?.metrics??{};
    return '<div class="cards">'+box("Run latency",dur(m.duration_ms),"Wall-clock duration")+
      box("LLM calls",m.llm_calls??"—","Proposal, reflection, judge")+
      box("Retrieval calls",m.retrieval_calls??"—",m.retrieved_hits==null?"Recorded searches":m.retrieved_hits+" retrieved hits")+
      box("Error spans",m.error_spans??"—",m.rejected_tool_turns==null?"Recorded errors":m.rejected_tool_turns+" rejected tool turns")+"</div>";
}
function spans(){
    const records=(ui.detail?.trace?.spans??[]).filter(s=>s&&typeof s.name==="string").map(s=>({
      ...s, a:Date.parse(s.start_time),b:Date.parse(s.end_time),statusCode:s.status?.status_code??s.status??"unknown"
    })).filter(s=>Number.isFinite(s.a)&&Number.isFinite(s.b)&&s.b>=s.a).sort((a,b)=>a.a-b.a||b.b-a.b);
    return records;
}
function bars(limit=300){
    const ss=spans();
    if(!ss.length)return empty("No completed spans","The next completed steps appear here when OpenTelemetry trace snapshots are available.");
    const min=Math.min(...ss.map(s=>s.a)),total=Math.max(1,Math.max(...ss.map(s=>s.b))-min);
    const row=s=>{
        const kind=s.statusCode==="ERROR"?"error":s.name.startsWith("llm.")?"llm":s.name.startsWith("retrieval.")?"retrieve":s.name.startsWith("tradehlt.")?"root":"";
        const left=Math.max(0,Math.min(100,(s.a-min)/total*100)),width=Math.max(.2,Math.min(100-left,(s.b-s.a)/total*100));
        return `<div class="water-row"><span class="water-label" title="${esc(s.name)}">${esc(s.name.replace("stage.",""))}</span><div class="track"><span class="bar ${kind}" style="left:${left.toFixed(3)}%;width:${width.toFixed(3)}%"></span></div><span class="latency">${esc(dur(s.b-s.a))}</span></div>`;
    };
    return '<div class="legend"><span><i style="background:#536d9b"></i>Run</span><span><i style="background:#6796e6"></i>Stage</span><span><i style="background:#6fdbcd"></i>LLM</span><span><i style="background:#b29df0"></i>Retrieval</span><span><i style="background:#ff8d97"></i>Error</span></div>'+
      '<div class="waterfall">'+ss.slice(0,limit).map(row).join("")+'</div>'+
      (ss.length>limit?`<p class="muted">Showing ${limit} of ${ss.length} completed spans.</p>`:"");
}
function overview(){
    const info=ui.detail?.summary??{};
    const runs=ui.overview?.runs??[];
    return cards()+`<div class="split">${panel("Execution timeline","Timing of completed stages and framework calls",bars(12),`<button class="plain" data-go="trace">Full trace</button>`)}
    ${panel("Run information","Recorded metadata",runs.length?dl({state:info.state,operation:nice(info.command),outcome:info.outcome,trace_id:info.trace_id??ui.detail?.trace?.trace_id,orchestrator:info.params?.orchestrator,retrieval:info.params?.retrieval}):empty("No run selected","Select a recorded run to inspect its framework activity."))}</div>`+
      panel("Recent runs",`Showing ${runs.length} of ${ui.overview?.total??0} local runs`,runTable())+inventory(true);
}
function traceView(){
    const ss=spans();
    const rows=ss.slice(0,300).map(s=>`<tr><td class="mono">${esc(s.name)}</td><td>${pill(s.statusCode)}</td><td>${esc(dur(s.b-s.a))}</td><td>${esc(s.attributes?.["tool.name"]??(s.attributes?.["tool.rejected"]?"Rejected":s.attributes?.["retrieval.hit_count"]==null?"—":s.attributes["retrieval.hit_count"]+" hits"))}</td><td>${esc(short(s.context?.span_id))}</td></tr>`).join("");
    return cards()+panel("Span waterfall","Completed spans on a shared time axis. Missing spans are not assumed successful.",bars())+
      panel("Span details","Observed metadata, never raw prompts or model payloads",ss.length?'<div class="table-wrap"><table><thead><tr><th>Span</th><th>Status</th><th>Duration</th><th>Tool / result</th><th>Span ID</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+detail("Recorded span JSON (first 100)",ss.slice(0,100)):empty("No trace details","Select an observed run."));
}
function responses(){
    const r=ui.detail?.research;
    if(!r||!["linked_discovery_record","synthetic_preview"].includes(r.status))return panel("Recorded framework responses","Accepted structured LLM proposals, tool results, cited evidence, and reflections",empty("No linked research record",r?.status==="not_found"?"The plan fingerprint was not found in the reviewed local ledger.": "Select a completed observed research run. Evaluation runs and older trace-only runs have no linked response record."));
    const tools=r.tools??[];
    return panel("Recorded model response","Only accepted structured output, not the raw completion. "+(r.scope??"Synthetic preview."),
      detail("Accepted proposal · Pydantic validated",r.proposal,true)+detail("Model reflection · unverified commentary",r.reflection,true))+
      panel("Tool responses","Recorded accepted calls and rejected turns",tools.length?tools.map((t,i)=>detail(`${i+1}. ${t.tool??"Rejected tool turn"}`,t,i===0)).join(""):empty("No intermediate tools","The agent did not record intermediate tool calls."))+
      `<div class="response-grid">${panel("Cited retrieval evidence","Recorded citations; not all initially retrieved context",detail("Evidence records",r.evidence??[],true))}
      ${panel("Deterministic measurement","Recorded discovery statistics, not independently replayed",detail("Measurement",r.measurement,true))}</div>`+panel("Framework metadata","Versions and backend choices frozen in the plan",detail("Framework metadata",r.frameworks??{},true));
}
function evaluation(){
    const selected=ui.detail?.summary??{}, ev=selected.evaluation;
    if(!ev)return panel("Evaluation results","Ragas and DeepEval scores remain separate from research measurements",empty("No evaluation report selected","Choose an observed ai-eval or retrieval-eval run. A missing judge score is not zero.","python -m tradehlt_research ai-eval --benchmark reviewed-benchmark.json --observe"));
    const ag=ev.aggregate??{},isAI=selected.command==="ai-eval";
    const names=isAI?Object.entries(metricLabels):["legacy","tfidf","semantic","hybrid"].flatMap(method=>[["mean_recall", "Recall"],["mrr","MRR"],["no_answer_abstention_rate","Abstention"]].map(([k,v])=>[method+"."+k,nice(method)+" · "+v]));
    const rows=names.map(([key,label])=>{
        const val=num(ag[isAI?key+".mean":key]),pct=val===null?null:Math.max(0,Math.min(100,val*100));
        return `<tr><td>${esc(label)}</td><td><div class="score"><strong>${val===null?"—":esc((val*100).toFixed(1)+"%")}</strong>${pct===null?'<span class="muted">Not scored</span>':`<div class="progress"><span style="width:${pct}%"></span></div>`}</div></td><td>${isAI?esc((ag[key+".scored"]??"—")+" / "+(ag[key+".total"]??"—")):"—"}</td></tr>`;
    }).join("");
    return panel("Evaluation summary","Independent labels and optional judge agreement — not factual or financial validation",
      '<div class="table-wrap"><table><thead><tr><th>Metric</th><th>Mean score</th><th>Scored / total</th></tr></thead><tbody>'+rows+'</tbody></table></div>',pill(nice(selected.outcome)))+
      panel("Case-by-case responses","Metric statuses and scores only; questions, prompts and judge payloads are not copied.",
      (ev.cases??[]).map(c=>detail("Case "+c.case,c)).join("")||empty("No cases","This record contains only aggregate metrics."))+
      panel("Evaluation metadata","Run and benchmark identities",dl({benchmark_sha256:selected.benchmark_sha256,trace_id:selected.trace_id,case_count:ev.case_count,frameworks:selected.frameworks}));
}
function render(){
    const r=ui.overview?.runs?.find(x=>x.id===ui.run);
    $("runStatus").innerHTML=r?pill(r.state):'<span class="pill">No run</span>';
    const view=$("view");
    if(!ui.overview){view.innerHTML=panel("Connecting","",empty("Reading local records","Please wait."));return;}
    view.innerHTML=({overview,trace:traceView,responses,evaluation,frameworks:()=>inventory()})[ui.tab]();
    view.querySelectorAll("[data-run]").forEach(b=>b.addEventListener("click",()=>selectRun(b.dataset.run)));
    view.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>setTab(b.dataset.go)));
}
document.querySelectorAll(".nav").forEach(b=>b.addEventListener("click",()=>setTab(b.dataset.tab)));
$("run").addEventListener("change",e=>selectRun(e.target.value));
$("refresh").addEventListener("click",()=>refresh(true));
setInterval(()=>{if($("auto").checked)refresh();},3000);
render();refresh(true);
