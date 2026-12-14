"""Durable local event broker. Idle checks run Python, never a language model."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import threading
import uuid
from contextlib import contextmanager

SCHEMA = '''
CREATE TABLE IF NOT EXISTS dispatch_jobs(
 id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
 priority INTEGER NOT NULL, dependencies TEXT NOT NULL,
 state TEXT NOT NULL, due_at TEXT, lease TEXT, result TEXT, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dispatch_outbox(
 id TEXT PRIMARY KEY, target TEXT NOT NULL, payload TEXT NOT NULL,
 state TEXT NOT NULL, created TEXT NOT NULL);
'''
from queue_profile import SITE,UDP,EXECUTOR,JOB
PORT = UDP


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def timestamp(value):
    parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Timezone required')
    return parsed


def notify():
    # Signal is only a hint; committed database records remain the durable source.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.sendto(b'queue_changed', ('127.0.0.1', PORT))
    except OSError:
        pass


class Broker:
    def __init__(self, database):
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.database, timeout=15)
        c.row_factory = sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()

    def add(self, identifier, kind, payload, priority=0, dependencies=(), due_at=None):
        if kind not in (JOB, 'codex_chat'):
            raise ValueError('Only explicitly implemented adapters may run')
        if type(priority) is not int or identifier in dependencies:
            raise ValueError('Invalid priority or self dependency')
        if due_at:
            timestamp(due_at)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            old = c.execute('SELECT * FROM dispatch_jobs WHERE id=?', (identifier,)).fetchone()
            if old:
                if old['kind'] != kind or json.loads(old['payload']) != payload or json.loads(old['dependencies']) != list(dependencies):
                    raise ValueError('Immutable job identity conflict')
                return False
            for dependency in dependencies:
                if not c.execute('SELECT 1 FROM dispatch_jobs WHERE id=?', (dependency,)).fetchone():
                    raise ValueError('Dependency must exist first; cycles cannot be introduced')
            c.execute('INSERT INTO dispatch_jobs VALUES(?,?,?,?,?,?,?,?,?,?)',
                      (identifier, kind, json.dumps(payload), priority, json.dumps(list(dependencies)),
                       'queued', due_at, None, None, now()))
        notify()
        return True

    def claim(self, at=None, paused=False):
        if paused:
            return None
        at = timestamp(at or now())
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            # Separate executor lanes. A busy external adapter must not block Codex delivery.
            busy_kinds = {r[0] for r in c.execute("SELECT kind FROM dispatch_jobs WHERE state='running'")}
            states = dict(c.execute('SELECT id,state FROM dispatch_jobs'))
            for dependency in c.execute("SELECT id,result FROM dispatch_jobs WHERE state='succeeded'").fetchall():
                evidence = json.loads(dependency['result'] or '{}').get('artifacts', [])
                try:
                    valid = bool(evidence) and all(hashlib.sha256(Path(a['path']).read_bytes()).hexdigest() == a['sha256'] for a in evidence)
                except OSError:
                    valid = False
                if not valid:
                    states[dependency['id']] = 'needs_review'
                    c.execute("UPDATE dispatch_jobs SET state='needs_review',updated=? WHERE id=?", (now(), dependency['id']))
            rows = c.execute("SELECT * FROM dispatch_jobs WHERE state IN ('queued','quota_wait') ORDER BY priority DESC,updated,id")
            row = next((r for r in rows if r['kind'] not in busy_kinds and (not r['due_at'] or timestamp(r['due_at']) <= at)
                        and all(states.get(d) == 'succeeded' for d in json.loads(r['dependencies']))), None)
            if row is None:
                return None
            lease = uuid.uuid4().hex
            c.execute("UPDATE dispatch_jobs SET state='running',lease=?,updated=? WHERE id=?", (lease, now(), row['id']))
            job = dict(row)
            job.update(state='running', lease=lease, payload=json.loads(row['payload']))
            return job

    def finish(self, identifier, lease, state, result, due_at=None):
        if state not in ('succeeded', 'quota_wait', 'needs_review', 'failed', 'awaiting_delivery'):
            raise ValueError('Invalid outcome')
        if state == 'quota_wait' and not due_at:
            raise ValueError('Quota waits require an explicit next check')
        if due_at:
            timestamp(due_at)
        if state == 'succeeded':
            artifacts = result.get('artifacts', [])
            if not artifacts:
                raise ValueError('Success requires reviewable artifact evidence')
            for artifact in artifacts:
                if hashlib.sha256(Path(artifact['path']).read_bytes()).hexdigest() != artifact['sha256']:
                    raise ValueError('Artifact evidence changed')
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            row = c.execute('SELECT * FROM dispatch_jobs WHERE id=?', (identifier,)).fetchone()
            if not row or row['state'] != 'running' or row['lease'] != lease:
                raise ValueError('Original live lease required; duplicate completion rejected')
            c.execute('UPDATE dispatch_jobs SET state=?,lease=NULL,result=?,due_at=?,updated=? WHERE id=?',
                      (state, json.dumps(result), due_at, now(), identifier))
        notify()

    def outbox(self, identifier, payload):
        with self.connect() as c:
            if identifier.startswith(('ready:','phase:')) and c.execute("SELECT 1 FROM sqlite_master WHERE name='tasks'").fetchone():
                from dispatch_control import valid_delivery
                c.execute('BEGIN IMMEDIATE')
                if not valid_delivery(c,identifier,payload.get('id'),now()):return
            c.execute('INSERT OR IGNORE INTO dispatch_outbox VALUES(?,?,?,?,?)',
                      (identifier, 'current_codex_chat', json.dumps(payload), 'pending', now()))
            # Reactivate only an unsent intent once it is eligible again.
            if identifier.startswith(('ready:','phase:')):
                c.execute("UPDATE dispatch_outbox SET state='pending',created=? WHERE id=? AND state='superseded' AND payload=?",
                          (now(),identifier,json.dumps(payload)))

    def snapshot(self):
        with self.connect() as c:
            return {'jobs': [dict(x) for x in c.execute('SELECT * FROM dispatch_jobs ORDER BY priority DESC,id')],
                    'outbox': [dict(x) for x in c.execute('SELECT * FROM dispatch_outbox ORDER BY created')]}

    def acknowledge(self, identifier):
        # Called only after a real native send/receipt, never on elapsed time.
        with self.connect() as c:
            changed = c.execute("UPDATE dispatch_outbox SET state='delivered' WHERE id=? AND state='pending'", (identifier,)).rowcount
        return bool(changed)

    def supersede(self, identifier):
        """Obsolete requests remain auditable and are never mislabeled delivered."""
        with self.connect() as c:
            return bool(c.execute("UPDATE dispatch_outbox SET state='superseded' WHERE id=? AND state='pending'", (identifier,)).rowcount)


def reconcile_queue(broker, snapshot):
    if snapshot['paused']:
        return
    all_phases = [p for p in snapshot.get('phases', []) if p['status'] == 'running']
    active = [p for p in all_phases if p.get('executor', 'codex') == 'codex']
    active += [t for t in snapshot['tasks'] if t['status'] == 'running']
    if active:
        return
    if snapshot.get('drain_only'):
        return
    from dispatch_control import analyze
    gates=analyze(dict(snapshot,phases=snapshot.get('phases',[])),now())
    if gates['ready']:
        task=next(t for t in snapshot['tasks'] if t['id']==gates['ready'][0])
        broker.outbox('ready:' + task['id'] + ':' + task['updated'],
                      {'action': 'claim_dependency_ready_task', 'id': task['id'],
                       'priority_position': task['position']})

    elif gates['development']:
        phase=next(p for p in snapshot['phases'] if p['id']==gates['development'][0])
        broker.outbox('phase:'+phase['id']+':'+phase['updated'],{'action':'claim_development','id':phase['id']})

def observe_provider_worker(root, status, active_runs, evidence, due_at=None):
    """Publish worker evidence to the same pool used by recovery probes."""
    path = Path(root) / 'state/provider-capacity-v1.json'
    ledger = json.loads(path.read_text(encoding='utf-8'))
    pool = next(p for p in ledger['pools'] if p['pool_id'] == SITE.get('pool','external'))
    observed_at = now()
    pool.update(status=status, active_runs=active_runs, remaining=None,
                run_observation_at=observed_at, last_checked_at=observed_at,
                evidence=[str(evidence)])
    if due_at:
        timestamp(due_at)
        pool.update(next_probe_at=due_at, estimated_reset_at=due_at)
    ledger['updated_at'] = observed_at
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temporary.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporary, path)


def dispatch_provider(job, config):
    import subprocess
    if not config.get("memory_workbench_dir"):return "needs_review", {"reason":"No provider configured"}, None
    root = Path(config["memory_workbench_dir"])
    from dispatch_control import bindings
    rule=bindings(config['data_dir']).get('joint_adapter',{})
    if not rule.get('phase') or rule['phase']!=job['payload'].get('phase_id'):
        return 'needs_review', {'reason':'Unregistered phase'}, None
    folder=(root/'runs'/rule['run']).resolve(strict=True)
    folder.relative_to((root/'runs').resolve(strict=True))
    def permitted():
        if bindings(config['data_dir']).get('joint_adapter')!=rule:return False
        registration=json.loads((root/'state/active-development-phase.json').read_bytes())['phase']
        snapshot=queue_store.snapshot()
        phase=next((p for p in snapshot['phases'] if p['id']==rule['phase']),None)
        if not phase or phase['executor']!=EXECUTOR or snapshot['paused'] or snapshot.get('drain_only'):return False
        owners={phase['task_id'],*phase.get('scope',[])}
        eligible={t['id'] for t in snapshot['tasks'] if t['status']=='queued' and not t.get('uncertain_effects')}
        return (owners<=eligible and phase['status']=='running' and phase['lease'] and
            phase['lease']==job['payload'].get('phase_lease')==registration.get('lease') and
            phase['id']==registration.get('id') and not (folder/'STOP').exists())
    # No arbitrary commands from queue messages: this is the one explicitly enabled adapter.
    sys_path = root / 'tools' / SITE.get('provider_dir','external')
    import sys
    import queue_store
    if not permitted():
        return 'needs_review', {'reason': 'Original phase changed or queue paused'}, None
    if (folder / '.runner.lock').exists():
        return 'needs_review', {'reason': 'Existing runner lock; inspect live owner, never replay'}, None
    import importlib.util
    spec=importlib.util.spec_from_file_location('probe_capacity',sys_path/'probe_capacity.py')
    probe_capacity=importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(sys_path))
    try:
        spec.loader.exec_module(probe_capacity)
        probe_capacity.main()
    finally:
        sys.path.pop(0)
    quota = json.loads((root / 'state' / SITE.get('quota','provider-quota-current.json')).read_text(encoding='utf-8'))
    if not quota.get('recovery_verified'):
        future = quota.get('provider_reset_at') or quota.get('estimated_reset_at') or quota.get('next_probe_at')
        due = future if future and timestamp(future) > timestamp(now()) else (timestamp(now()) + dt.timedelta(minutes=10)).isoformat()
        return 'quota_wait', {'reason': 'Actual availability unverified', 'evidence': quota.get('evidence')}, due
    if not permitted() or (folder/'.runner.lock').exists():
        return 'needs_review', {'reason':'Worker conditions changed'}, None
    process = subprocess.Popen([sys.executable, str(sys_path / 'resume_joint_phase.py')], cwd=root,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    status_file = folder / 'phase-runner-status.json'
    observe_provider_worker(root, 'available', 1, status_file)
    # Completion, rather than a language-model timer, wakes the scheduler.
    code = process.wait()
    observe_provider_worker(root, 'unknown', 0, status_file)
    status = json.loads(status_file.read_text(encoding='utf-8'))
    if code != 0 or status.get('pid') != process.pid:
        return 'needs_review', {'exit_code': code, 'reason': 'Worker failed or receipt is from an older run'}, None
    if status.get('status') == 'waiting_quota':
        quota = json.loads((root / 'state' / SITE.get('quota','provider-quota-current.json')).read_text(encoding='utf-8'))
        due = quota.get('next_probe_at') or (timestamp(now()) + dt.timedelta(minutes=10)).isoformat()
        observe_provider_worker(root, 'quota_exhausted', 0, status_file, due)
        return 'quota_wait', {'exit_code': code, 'status_file': str(status_file)}, due
    return 'needs_review', {'exit_code': code, 'status_file': str(status_file),
                            'note': 'Process exit is not semantic acceptance; whole tasks remain unchanged'}, None


globals()["dispatch_"+EXECUTOR]=dispatch_provider
globals()["observe_"+EXECUTOR+"_worker"]=observe_provider_worker

def serve(on_ready=None):
    import queue_store
    from queue_config import load
    config = load()
    broker = Broker(config['data_dir'] / 'queue.sqlite3')
    stop = threading.Event()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:
        listener.bind(('127.0.0.1', PORT))  # Exclusive bind prevents duplicate daemon instances.
        status_path = config['data_dir'] / 'event-scheduler-status.json'
        def work(job):
            try:
                if job['kind'] == 'codex_chat':
                    broker.outbox(job['id'], job['payload'])
                    outcome = ('awaiting_delivery', {'note': 'No external native chat bridge configured'}, None)
                else:
                    outcome = dispatch_provider(job, config)
                broker.finish(job['id'], job['lease'], *outcome)
                if outcome[0] in ('needs_review', 'failed', 'succeeded'):
                    broker.outbox('worker-result:' + job['id'] + ':' + job['lease'],
                                  {'action': 'review_worker_completion', 'job_id': job['id'],
                                   'outcome': outcome[0], 'receipt': outcome[1]})
            except Exception as error:
                broker.finish(job['id'], job['lease'], 'needs_review', {'error_type': type(error).__name__})
        import time
        last_check=0
        control_error=None
        while not stop.is_set():
            if not last_check or time.monotonic()-last_check>=300:
                try:
                    from dispatch_control import tick as inspect_list
                    inspect_list(queue_store)
                    control_error=None
                except Exception as exc:
                    control_error=str(exc)[:200]
                last_check=time.monotonic()
            snapshot = queue_store.snapshot()
            from watchdog import tick
            watchdog_error=None
            try:
                tick(queue_store,broker,config,snapshot)
                snapshot=queue_store.snapshot()
            except Exception as error:
                watchdog_error=type(error).__name__+': '+str(error)[:200]
            projection_error=None
            try:
                from dispatch_control import analyze
                from dispatch_control import publish
                publish(config.get('memory_workbench_dir'),snapshot,analyze(snapshot,now()),now())
            except Exception as exc:
                projection_error=type(exc).__name__+': '+str(exc)[:150]
            transport=None
            bridge = config['data_dir'] / 'desktop-dispatch.json'
            try:
                reconcile_queue(broker,snapshot)
                if bridge.exists():
                    from desktop_dispatch import deliver
                    transport=deliver(broker,snapshot,json.loads(bridge.read_text(encoding='utf-8')))
            except Exception as exc:
                transport='bridge_error:'+type(exc).__name__
            if on_ready and not bridge.exists() and not snapshot['paused'] and not snapshot.get('drain_only'):
                try:on_ready()
                except Exception as exc:transport='callback_error:'+type(exc).__name__
            job = broker.claim(paused=snapshot['paused'] or snapshot.get('drain_only', False))
            if job:
                threading.Thread(target=work, args=(job,), daemon=True).start()
            state = broker.snapshot()
            temp=status_path.with_suffix('.tmp')
            temp.write_text(json.dumps({'pid': os.getpid(), 'at': now(), 'mode': 'event_driven',
                'transport':transport,'projection_error':projection_error,'dispatch_error':control_error or projection_error,'watchdog_error':watchdog_error, 'model_calls_for_idle_checks': 0, 'native_codex_push': 'queue_resume_configured' if bridge.exists() else 'not_connected',
                'jobs': [{k: j[k] for k in ('id','kind','state','due_at')} for j in state['jobs']],
                'pending_outbox': sum(x['state'] == 'pending' for x in state['outbox'])}, indent=2), encoding='utf-8')
            try:os.replace(temp,status_path)
            except PermissionError:pass
            # Durable deadline recovery costs no tokens. UDP completion/state events wake immediately.
            listener.settimeout(30)
            try:
                listener.recvfrom(64)
            except socket.timeout:
                pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['serve', 'status'])
    args = parser.parse_args()
    if args.action == 'serve':
        serve()
    else:
        from queue_config import load
        print(json.dumps(Broker(load()['data_dir'] / 'queue.sqlite3').snapshot(), ensure_ascii=False))
