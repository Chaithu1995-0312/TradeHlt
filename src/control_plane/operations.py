"""Local-operator operations API; explicit CSRF capability and same-origin checks."""
from __future__ import annotations
import ipaddress
import json
import secrets
from urllib.parse import urlparse,parse_qs

TOKEN=secrets.token_urlsafe(32)


def authorize(headers,client,*,mutation=False):
    if not ipaddress.ip_address(client).is_loopback: raise PermissionError('Operations require a local operator')
    host=headers.get('Host','')
    parsed=urlparse('http://'+host)
    if parsed.hostname not in ('localhost','127.0.0.1','::1'): raise PermissionError('Invalid operations host')
    origin=headers.get('Origin')
    if origin and origin not in ('http://'+host,'https://'+host): raise PermissionError('Cross-origin operations refused')
    if mutation and not secrets.compare_digest(headers.get('X-Operations-Token',''),TOKEN):
        raise PermissionError('Refresh operations before submitting a command')


def snapshot():
    from uat.safety_state import status
    from src.control_plane.agent_tasks import list_tasks
    from src.research.paper_sessions import list_sessions,profile
    return {'ok':True,'token':TOKEN,'safety':status(),'agents':list_tasks(),'paper':list_sessions(),'paper_profile':profile()}


def execute(action,body):
    if not isinstance(body,dict): raise ValueError('Object request required')
    if action in ('playground/analyze', 'playground/scan'):
        from src.control_plane import strategy_playground
        if set(body) != {'execution_id'}:
            raise ValueError('Playground requires only a research execution identity')
        return (strategy_playground.scan if action.endswith('/scan') else strategy_playground.analyze)(body['execution_id'])
    if action.startswith('mt5/'):
        from src.research import mt5_demo
        if action=='mt5/connect':
            if body: raise ValueError('Demo connection accepts no credentials or account overrides')
            return mt5_demo.snapshot(connect=True)
        if action=='mt5/preview': return mt5_demo.preview(body)
        if action=='mt5/submit': return mt5_demo.submit(body)
        raise ValueError('Unknown MT5 demo action')
    if action=='safety':
        from uat.safety_state import command,status
        if set(body)-{'action','request_id','reviewed','expected_revision'}: raise ValueError('Unsupported safety fields')
        command(body.get('action'),body.get('request_id'),reviewed=body.get('reviewed') is True,expected_revision=body.get('expected_revision'))
        return {'ok':True,'safety':status()}
    if action=='agent/start':
        from src.control_plane.agent_tasks import create
        return {'ok':True,'task':create(body)}
    if action=='agent/cancel':
        from src.control_plane.agent_tasks import cancel
        return cancel(body.get('task_id'))
    if action=='paper/start':
        from src.research.paper_sessions import start
        return {'ok':True,'session':start(body)}
    if action=='paper/stop':
        from src.research.paper_sessions import stop
        return stop(body.get('session_id'))
    if action=='comparison':
        from src.control_plane.research_execution import execution_report,_config
        from src.research.passive_benchmark import from_report
        report=execution_report(body.get('execution_id'))['report']
        if not report: raise ValueError('No completed research report')
        config,identity=_config()
        if report.get('config')!=identity: raise ValueError('Historical configuration differs; comparison requires its original snapshot')
        return {'ok':True,'comparison':from_report(report,config)}
    raise ValueError('Unknown operations action')


def handle(handler,*,post=False):
    parsed=urlparse(handler.path)
    if not parsed.path.startswith('/api/operations/'): return False
    try:
        authorize(handler.headers,handler.client_address[0],mutation=post)
        action=parsed.path.removeprefix('/api/operations/')
        if post:
            length=int(handler.headers.get('Content-Length','0'))
            if not 0<length<=65536: raise ValueError('Invalid operations request size')
            body=json.loads(handler.rfile.read(length))
            result=execute(action,body)
        elif action=='status': result=snapshot()
        elif action=='mt5/status':
            from src.research.mt5_demo import snapshot as mt5_snapshot
            result=mt5_snapshot()
        else: raise ValueError('Unknown operations resource')
        handler._send_json(200,result)
    except PermissionError as exc: handler._send_json(403,{'ok':False,'error':str(exc)})
    except Exception as exc: handler._send_json(400,{'ok':False,'error':f'{type(exc).__name__}: {exc}'})
    return True
