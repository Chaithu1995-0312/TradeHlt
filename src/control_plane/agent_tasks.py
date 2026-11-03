"""Bounded dashboard agent plans using the existing registry, executor and audit."""
from __future__ import annotations
import dataclasses
import hashlib
import json
from pathlib import Path
import threading

from src.control_plane.research_execution import ROOT, _write

TASKS = {'inspect_run':'Inspect saved-run evidence', 'explain_rejections':'Inspect rejection evidence',
         'prepare_research':'Prepare registered research choices', 'monitor_paper':'Inspect paper sessions'}
OUTPUT = ROOT / 'logs/dashboard_agent_tasks'
_lock = threading.RLock()
_running = {}
_cancel = set()


def _tools():
    from agent.tool_registry import REGISTRY, register_tool
    def evidence(instrument,run_id):
        from src.control_plane.dashboard_observability import run_evidence
        return run_evidence(instrument,run_id,limit=50)
    def capabilities(instrument):
        from src.control_plane.research_capabilities import research_capabilities
        return research_capabilities()
    def paper(instrument):
        from src.research.paper_sessions import list_sessions
        return list_sessions()
    for name,handler in [('dashboard.run_evidence',evidence),('dashboard.research_choices',capabilities),('dashboard.paper_sessions',paper)]:
        if name not in REGISTRY:
            register_tool(name,description='Read current dashboard evidence; no trading/configuration mutation',write=False)(handler)


def create(body):
    if not isinstance(body,dict) or set(body)-{'task','instrument','run_id','request_id'}:
        raise ValueError('Unsupported agent request')
    task,instrument,run_id = (body.get(k,'') for k in ('task','instrument','run_id'))
    if task not in TASKS or not isinstance(instrument,str) or not instrument.isalnum():
        raise ValueError('Choose a supported task and instrument')
    if not isinstance(run_id,str) or len(run_id)>500 or '..' in Path(run_id).parts:
        raise ValueError('Invalid run scope')
    if task in ('inspect_run','explain_rejections') and not run_id:
        raise ValueError('Choose a saved run for this task')
    rid=body.get('request_id')
    if not isinstance(rid,str) or not 8<=len(rid)<=100:
        raise ValueError('A request identity is required')
    task_id=hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()
    with _lock:
        folder=OUTPUT/task_id
        if (folder/'task.json').exists():
            return json.loads((folder/'task.json').read_text(encoding='utf-8'))
        record={'task_id':task_id,'request':body,'status':'QUEUED','steps':[],'read_only':True}
        _write(folder/'task.json',record)
        thread=threading.Thread(target=_run,args=(record,),daemon=True,name='dashboard-agent-'+task_id[:8])
        _running[task_id]=thread
        thread.start()
        return record


def _run(record):
    from agent.executor import Executor
    from agent.state import AgentState
    from agent.audit import AuditLogger
    from agent.plan_compiler import PLAN_REGISTRY, PlanCompiler, ToolStep
    task_id=record['task_id'];folder=OUTPUT/task_id
    try:
        _tools()
        req=record['request']
        tool={'inspect_run':'dashboard.run_evidence','explain_rejections':'dashboard.run_evidence',
              'prepare_research':'dashboard.research_choices','monitor_paper':'dashboard.paper_sessions'}[req['task']]
        # The selected task maps to a registered deterministic plan, never an arbitrary model tool name.
        key='dashboard_'+req['task']
        PLAN_REGISTRY.setdefault(key,[ToolStep(tool=tool)])
        plan=PlanCompiler.build(key)
        state=AgentState(session_id=task_id,plan_id=task_id,mode='copilot',intent_key=key)
        executor=Executor(state,AuditLogger(str(folder/'audit.jsonl'),str(folder/'intent.jsonl')))
        record['status']='RUNNING';_write(folder/'task.json',record)
        for step in plan.steps:
            if task_id in _cancel: break
            args={'instrument':req['instrument']}
            if step.tool=='dashboard.run_evidence': args['run_id']=req['run_id']
            result=executor.dispatch(step.tool,args,confirmed=False)
            trace=dataclasses.asdict(state.tool_calls[-1])
            if isinstance(result,dict) and (result.get('ok') is False or result.get('status') in ('error','not_found')):
                trace['outcome']='fail'
            record['steps'].append(trace);_write(folder/'task.json',record)
        record['status']='CANCELLED' if task_id in _cancel else 'FAILED' if any(s['outcome']!='success' for s in record['steps']) else 'SUCCEEDED'
    except Exception as exc:
        record.update(status='FAILED',error=f'{type(exc).__name__}: {exc}')
    finally:
        _write(folder/'task.json',record)
        with _lock: _running.pop(task_id,None)


def cancel(task_id):
    if not isinstance(task_id,str) or len(task_id)!=64 or any(c not in '0123456789abcdef' for c in task_id):
        raise ValueError('Invalid task identity')
    with _lock: _cancel.add(task_id)
    return {'ok':True,'status':'CANCELLATION_REQUESTED','task_id':task_id}


def list_tasks():
    rows=[]
    if OUTPUT.exists():
        for path in sorted(OUTPUT.glob('*/task.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:100]:
            try:
                record=json.loads(path.read_text(encoding='utf-8'))
                if record['status'] in ('QUEUED','RUNNING') and record['task_id'] not in _running:
                    record['status']='INTERRUPTED'
                rows.append(record)
            except (OSError,ValueError,KeyError): continue
    return {'ok':True,'tasks':rows,'choices':TASKS}
