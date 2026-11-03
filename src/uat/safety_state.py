"""One durable safety record and serialized entry boundary. Exit paths never use this guard."""
from __future__ import annotations

from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from functools import wraps
import json
import os
from pathlib import Path
import threading
import time
import uuid

DEFAULT_PATH = Path(__file__).resolve().parents[2] / 'logs/kill_switch_state.json'
_mutex = threading.RLock()


class SafetyError(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def locked(path,*,serialize=True):
    """Same OS lock for requests and final sends, including separate worker processes."""
    path = Path(path)
    with (_mutex if serialize else nullcontext()):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.with_suffix('.lock').open('a+b') as handle:
            # Windows byte-range locks also prohibit reading that byte before acquisition.
            if os.fstat(handle.fileno()).st_size == 0:
                handle.write(b'0'); handle.flush()
            deadline = time.monotonic() + 5
            while True:
                try:
                    handle.seek(0)
                    if os.name == 'nt':
                        import msvcrt
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise SafetyError('Safety lock unavailable; entries blocked')
                    time.sleep(.02)
            try:
                yield
            finally:
                handle.seek(0)
                if os.name == 'nt':
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _read(path):
    if not path.exists():
        return {'schema': 2, 'initialized': False, 'revision': 0, 'operator_halt': False,
                'automatic_latches': {}, 'consumers': {}, 'requests': [], 'tripped': False,
                'daily_loss_inr': 0., 'weekly_loss_inr': 0., 'current_day': '', 'current_week': ''}
    try:
        if path.stat().st_size>1024*1024:
            raise ValueError('Oversized safety state')
        state = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(state, dict) or type(state.get('tripped')) is not bool:
            raise ValueError('Invalid tripped flag')
        if state.get('schema') == 2:
            if (type(state.get('initialized')) is not bool or type(state.get('operator_halt')) is not bool
                    or type(state.get('revision')) is not int or state['revision']<0 or not isinstance(state.get('automatic_latches'),dict)
                    or not isinstance(state.get('consumers'),dict) or not isinstance(state.get('requests'),list)):
                raise ValueError('Invalid safety schema')
            if state['tripped'] != bool(state['operator_halt'] or state['automatic_latches']):
                raise ValueError('Contradictory safety latches')
            if any(not isinstance(v,dict) or type(v.get('revision')) is not int or not isinstance(v.get('seen'),(float,int)) for v in state['consumers'].values()):
                raise ValueError('Invalid consumer acknowledgements')
            return state
        # Legacy records migrate in memory; only an explicit command persists migration.
        reason = state.get('trip_reason') or state.get('reason') or 'legacy_loss_gate'
        key = 'loss' if reason in ('daily','weekly') else 'risk'
        return {**state, 'schema': 2, 'initialized': True, 'revision': 0, 'operator_halt': False,
                'automatic_latches': {key: reason} if state['tripped'] else {}, 'consumers': {}, 'requests': []}
    except (OSError, ValueError, TypeError) as exc:
        raise SafetyError('Safety state unreadable/invalid; entries blocked') from exc


def _save(path,state):
    state['tripped'] = bool(state['operator_halt'] or state['automatic_latches'])
    state['trip_reason'] = 'operator' if state['operator_halt'] else ', '.join(map(str,state['automatic_latches'].values()))
    state['reason'] = state['trip_reason']
    state['updated_at'] = now()
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('x',encoding='utf-8') as handle:
            json.dump(state,handle,allow_nan=False); handle.flush(); os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read(path=None):
    path = Path(path or DEFAULT_PATH)
    with locked(path):
        return _read(path)


def update(mutator,path=None):
    path = Path(path or DEFAULT_PATH)
    with locked(path):
        state = _read(path)
        if mutator(state) is False:
            return state
        state['revision'] += 1
        _save(path,state)
        return state


def command(action,request_id,*,reviewed=False,expected_revision=None,path=None):
    if action not in ('initialize','halt','resume') or not isinstance(request_id,str) or not 8<=len(request_id)<=100:
        raise ValueError('Invalid safety command')
    def change(state):
        if request_id in state['requests']:
            return False
        if action == 'halt':
            state['operator_halt'] = True
            state['trip_ts'] = now()
            state['initialized'] = True
        else:
            if action=='initialize' and state['initialized']:
                raise SafetyError('Already initialized; use the reviewed resume command')
            if not reviewed or expected_revision != state['revision']:
                raise SafetyError('Review the current safety revision before enabling entries')
            if state['automatic_latches']:
                raise SafetyError('Automatic loss latch remains active; resolve it through its owning gate')
            if action == 'resume' and not state['initialized']:
                raise SafetyError('Safety state has not been initialized')
            if action == 'resume' and any(v.get('revision') != state['revision'] or v.get('seen',0)<time.time()-30 for v in state['consumers'].values()):
                raise SafetyError('Workers have not acknowledged the halt; entries remain blocked')
            state['operator_halt'] = False
            state['initialized'] = True
        state['requests'] = (state['requests']+[request_id])[-500:]
        state['operator'] = 'local-dashboard-operator'
    return update(change,path)


def automatic(component,tripped,reason='',*,fields=None,path=None):
    def change(state):
        if tripped: state['automatic_latches'][component] = reason
        else: state['automatic_latches'].pop(component,None)
        if fields: state.update(fields)
        # Loss-gate initialization does not arm an uninitialized execution boundary.
    return update(change,path)


def status(path=None):
    try:
        state = read(path)
        cutoff = time.time()-30
        consumers = [{**v,'id':key,'fresh':v.get('seen',0)>=cutoff} for key,v in state['consumers'].items()]
        acknowledged = bool(consumers) and all(v['fresh'] and v.get('revision')==state['revision'] for v in consumers)
        return {'ok':True,**state,'consumers':consumers,
                'enforcement':'ACKNOWLEDGED' if acknowledged else 'NO_WORKERS_CONFIRMED' if not consumers else 'UNCONFIRMED'}
    except (SafetyError,OSError) as exc:
        return {'ok':False,'initialized':False,'tripped':True,'enforcement':'UNKNOWN','error':str(exc)}


def observe(consumer,path=None):
    """Worker heartbeat acknowledges this state revision without permitting entry."""
    path=Path(path or DEFAULT_PATH)
    with locked(path):
        state=_read(path)
        state['consumers'][consumer]={'revision':state['revision'],'seen':time.time(),'pid':os.getpid()}
        _save(path,state)
        return state['tripped'] or not state['initialized']


def unregister(consumer,path=None):
    path=Path(path or DEFAULT_PATH)
    with locked(path):
        state=_read(path)
        state['consumers'].pop(consumer,None)
        _save(path,state)


@contextmanager
def entry_guard(consumer,*,path=None):
    path = Path(path or DEFAULT_PATH)
    with locked(path):
        state = _read(path)
        state['consumers'][consumer] = {'revision':state['revision'],'seen':time.time(),'pid':os.getpid()}
        _save(path,state)
        if not state['initialized'] or state['tripped']:
            raise SafetyError('New entries halted or safety state uninitialized')
        # The halt command cannot acknowledge until an already-started send completes.
        yield state['revision']


def guarded_entry(function):
    @wraps(function)
    def wrapped(self,*args,**kwargs):
        try:
            with entry_guard(f'{os.getpid()}:{type(self).__name__}'):
                return function(self,*args,**kwargs)
        except (SafetyError,OSError):
            return None
    return wrapped
