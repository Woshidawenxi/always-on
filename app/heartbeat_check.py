"""Hourly host fallback. No model, message or business execution on inspection."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager
from datetime import datetime

import queue_store as q
from queue_profile import UDP,WECHAT
import queue_phases as phases
import queue_recovery as recovery
import watchdog

ROOT = Path(__file__).resolve().parent
STALE = 90
DAY = 86400


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def packet(script):
    proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', script+'.py'],
                          cwd=ROOT, capture_output=True, timeout=65)
    if proc.returncode:
        raise RuntimeError(script+' failed '+str(proc.returncode)+' '+fingerprint(proc.stderr.decode('utf8','replace'))[:12])
    return json.loads(proc.stdout)


def sync_pass():
    before = packet('wake_snapshot')
    control = packet('dispatch_control')
    after = packet('wake_snapshot')
    return before, control, after


def listening(port):
    import psutil
    for c in psutil.net_connections(kind='udp4'):
        if c.laddr.ip in ('127.0.0.1','0.0.0.0') and c.laddr.port == port:
            if not c.pid:
                return 'unknown'
            try:
                args = psutil.Process(c.pid).cmdline()
            except psutil.Error:
                return 'unknown'
            expected = 'event_scheduler.py' if port == UDP else 'wechat_notices.py'
            if any(Path(arg).name == expected for arg in args):return 'present'
            if port==UDP and ('always_on' in args or any(Path(arg).name=='always_on.py' for arg in args)):
                try:
                    status=json.loads((q.DATA/'event-scheduler-status.json').read_bytes())
                    if status['pid']==c.pid:return 'present'
                except (OSError,ValueError,KeyError):pass
            return 'occupied'
    return 'absent'


def fresh(stamp):
    try:
        dt = datetime.fromisoformat(stamp)
        return dt.tzinfo is not None and -5 <= time.time()-dt.timestamp() <= STALE
    except (TypeError,ValueError,OverflowError):
        return False


def ensure(port, stamp, repair):
    state = listening(port)
    if state == 'present' and port == UDP and not fresh(stamp):
        return 'stale_listener'
    if state != 'absent' or not repair:
        return state
    cmd = ['event_scheduler.py','serve'] if port == UDP else ['wechat_notices.py']
    child = subprocess.Popen([sys.executable,'-B','-X','utf8',*cmd], cwd=ROOT,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(20):
        time.sleep(.5)
        if listening(port) == 'present':
            if port == UDP+1 or fresh(packet('wake_snapshot')['scheduler_checked_at']):
                return 'restored'
        if child.poll() is not None:
            break
    return 'restart_unconfirmed'


def receipts():
    path = q.DATA/'wechat-notices.sqlite3'
    try:
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
            counts = dict(db.execute("SELECT state,count(*) FROM notices GROUP BY state"))
            counts['with_receipt'] = db.execute("""SELECT count(*) FROM notices
                WHERE state='accepted' AND length(trim(receipt))>0""").fetchone()[0]
            counts['held_pending'] = db.execute("""SELECT count(*) FROM notices
                WHERE state='pending' AND length(held_reason)>0""").fetchone()[0]
            err = db.execute("SELECT last_error FROM relay_guard LIMIT 1").fetchone()
            if err and err[0]:
                counts['last_error'] = err[0] if err[0]=='WeChat ret=-2 prepare failed' else 'see relay_guard '+fingerprint(err[0])[:12]
            return counts
    except sqlite3.Error as exc:
        return {'unavailable':type(exc).__name__}


def worker_evidence(watches):
    path = q.DATA/'managed-workers.json'
    result = []
    for item in json.loads(path.read_bytes()) if path.exists() else []:
        root = Path(item['directory'])
        w = watches.get(item['id'],{})
        flag = root/item['stop_marker'] if item.get('stop_marker') else None
        stopped = bool(flag and flag.exists())
        files = list(root.glob(item['progress_glob']))
        last = max((p.stat().st_mtime_ns for p in files), default=0)
        sig = 'stop:'+hashlib.sha256(flag.read_bytes()).hexdigest() if stopped else json.dumps([len(files),last])
        result.append(dict(id=item['id'],state=w.get('state'),stop=stopped,
            version_match=item['version']==w.get('lease'),signature_match=w.get('signature')==sig,
            processes=len(watchdog.matching(root/item['script'])),outputs=len(files),last_ns=last))
    return result


def check_files(row):
    checkpoint = row.get('checkpoint')
    if not checkpoint:
        return 'missing'
    payload = checkpoint['payload']
    if payload.get('prompt_sha256') != recovery.digest(row['prompt'].encode('utf8')):
        return 'prompt_changed'
    for ref in payload['artifacts']:
        try:
            with Path(ref['path']).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=ref['sha256']:
                    return 'changed'
        except OSError:
            return 'unavailable'
    return 'hashes_match'


def inflight(s, watches):
    rows = {r['id']:r for r in s['tasks']+s['phases']}
    result = []
    with closing(sqlite3.connect((q.DATA/'queue.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory = sqlite3.Row
        for key,r in rows.items():
            if r['status']!='running':
                continue
            watch = watches.get(key,{})
            match = bool(r['lease']) and r['lease']==watch.get('lease')
            uncertain = recovery.unresolved(db,r.get('task_id',key))
            cp = 'phase_verify_manually' if 'task_id' in r else check_files(r)
            changed = watchdog.artifacts(r) != watch.get('signature')
            if r.get('runner_tracked'):
                import desktop_resume
                owner=desktop_resume.owner_state(q.DATA)
                result.append(dict(id=key,executor='runner',lease_match=owner=='active',
                    checkpoint=cp,uncertain=uncertain,artifact_or_record_changed=changed,
                    action='verify_owner' if owner=='active' and not uncertain else 'review',
                    worker_signal=owner))
                continue
            action = 'verify_owner'
            if not match or uncertain or cp in ('changed','unavailable','prompt_changed'):
                action = 'review'
            elif not s['paused'] and r.get('executor','codex')=='codex' and not changed and watch.get('state') in ('resume','recovery_due') and watch.get('retries')==1:
                action = 'original_owner_only'
            result.append(dict(id=key,executor=r.get('executor','codex'),lease_match=match,
                checkpoint=cp,uncertain=uncertain,artifact_or_record_changed=changed,action=action))
    return result


def candidate(s, state):
    if s['paused'] or s['drain_only'] or s['running_tasks'] or any(
            p['executor']=='codex' for p in s['running_phases']):
        return None
    from dispatch_control import analyze
    fresh_gates=analyze(state,q.now())
    if (s['ready_ids'][:1]!=fresh_gates['ready'][:1] or
        s['ready_phase_ids'][:1]!=fresh_gates['development'][:1]):
        return None
    primary = s['ready_ids']
    ids = primary or s['ready_phase_ids']
    if not ids:
        return None
    tasks = {r['id']:r for r in state['tasks']}
    row = tasks[ids[0]] if primary else next(p for p in state['phases'] if p['id']==ids[0])
    parent = tasks[row.get('task_id',row['id'])]
    meta = dict(kind='task' if primary else 'phase',id=row['id'],parent=parent['id'])
    scope=[tasks[k] for k in sorted(set(row.get('scope',[]))-{parent['id']})]
    return dict(meta,ticket=approval_key(row,parent,scope))


def approval_key(row,parent,scope=()):
    keys = ('id','title','prompt','status','updated','depends_on','not_before','executor','task_id','kind','parent_id')
    return fingerprint([[x.get(k) for k in keys] for x in (row,parent,*scope)])


def claim(ticket):
    s = packet('wake_snapshot')
    if not fresh(s['scheduler_checked_at']) or s.get('watchdog_error'):
        return dict(state='verify_scheduler')
    choice = candidate(s,q.snapshot())
    if not ticket or not choice or choice.get('ticket')!=ticket:
        return dict(state='changed_or_ineligible')
    def authorized(c, row):
        if row['id']!=choice['id']:
            return False
        from dispatch_control import current
        gates=current(c,q.now())
        if (gates['ready'] or gates['development'])[:1]!=[choice['id']]:return False
        parent = dict(c.execute('SELECT * FROM tasks WHERE id=?',(choice['parent'],)).fetchone())
        scope=[]
        if choice['kind']=='phase':
            scope=[dict(r) for r in c.execute('SELECT t.* FROM tasks t JOIN phase_task_scope s ON t.id=s.task_id WHERE s.phase_id=? AND t.id<>? ORDER BY t.id',(row['id'],parent['id']))]
        return approval_key(dict(row),parent,scope)==ticket
    result = q.claim(guard=authorized)
    if result['state']=='empty' and choice['kind']=='phase':
        result = phases.claim(q,guard=authorized)
    response = dict(state=result['state'],kind=choice['kind'],id=choice['id'])
    if result['state']=='claimed' and result.get('intake_review'):
        response['intake_review']=result['intake_review']
    return response


def remind(old, key, eligible, at):
    if not eligible:
        return {}, False
    due = old.get('key')!=key or at-old.get('at',0)>=DAY
    return (dict(key=key,at=at) if due else old), due


def decide(last, snap, errors, at):
    health = snap['dispatch_health']
    available = not (snap['paused'] or snap['drain_only'] or snap['running_tasks'] or
        any(p['executor']=='codex' for p in snap['running_phases']) or
        snap['ready_ids'] or snap['ready_phase_ids'])
    issue = [x for x in (health.get('import_error'),snap.get('dispatch_error')) if x]
    key = fingerprint([health['signature'],issue])
    idle = available and bool(issue or health['blocked'])
    count = 0
    if idle:
        count = last.get('count',0)+1 if key==last.get('key') else 1
        if not issue:
            count = max(count,health.get('idle',0))
    idle_note, backlog = remind(last.get('idle_note',{}),key,idle and count>=2,at)
    fault_note, fault = remind(last.get('fault_note',{}),fingerprint(errors),bool(errors),at)
    return dict(key=key,count=count,idle_note=idle_note,fault_note=fault_note), dict(backlog=backlog,fault=fault)


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(json.dumps(data).encode())
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)


def run(commit):
    channel_error=None
    if commit and (q.DATA/"wechat-notices.sqlite3").exists():
        try:
            import owner_channels
            with closing(sqlite3.connect((q.DATA/'wechat-notices.sqlite3').resolve().as_uri()+'?mode=rw',uri=True,timeout=2)) as notices:
                if owner_channels.enabled(notices):
                    with closing(sqlite3.connect((q.DATA/'queue.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as source:
                        owner_channels.collect(notices,source,owner_channels.load().get('memory_workbench_dir'))
        except Exception as exc:
            channel_error=type(exc).__name__
    if not (q.DATA/"queue.sqlite3").is_file():q.snapshot()
    from event_scheduler import Broker
    watchdog.init(Broker(q.DATA/"queue.sqlite3"))
    before, control, s = sync_pass()
    if not isinstance(control,dict) or 'signature' not in control:
        raise RuntimeError('dispatch_control missing diagnostic')
    services = {}
    for port in ((UDP,UDP+1) if WECHAT else (UDP,)):
        services[str(port)] = ensure(port,s['scheduler_checked_at'],commit)
    if 'restored' in services.values():
        s = packet('wake_snapshot')
    state = q.snapshot()
    watches = {w['id']:w for w in s['watchdog']}
    workers = worker_evidence(watches)
    active = inflight(state,watches)
    wx = receipts() if WECHAT else {"enabled":False}
    errors = {k:v for k,v in services.items() if v not in ('present','restored')}
    if channel_error:
        errors['owner_channels']=channel_error
    for k in ('watchdog_error','notification_error'):
        if s.get(k):
            errors[k] = s[k]
    if wx.get('unavailable') or wx.get('last_error') or wx.get('accepted',0)!=wx.get('with_receipt',0):
        errors['wechat'] = wx.get('unavailable') or wx.get('last_error') or 'missing_receipt'
    for item in workers:
        if (not item['version_match'] or item['processes']>1 or
            (item['stop'] and (item['processes'] or not item['signature_match']))):
            errors[item['id']] = 'verify_registered_worker'
    for item in active:
        if item['action']=='review':
            errors[item['id']] = 'verify_lease_or_checkpoint'
    choice = candidate(s,state)
    h = s['dispatch_health']
    path = q.DATA/'heartbeat-report.json'
    last = json.loads(path.read_bytes()) if path.exists() else {}
    ledger, report = decide(last,s,errors,time.time())
    # Track business transitions even when a task began and ended between host ticks.
    events = [[r['id'],r['status'],r['updated']] for r in state['tasks']+state['phases']]
    ledger['business'] = fingerprint([events,s['paused'],s['drain_only'],s['jobs'],
        [[w['id'],w['state']] for w in workers]])
    report['business_change'] = bool(last and ledger['business']!=last.get('business'))
    report['restored'] = 'restored' in services.values()
    out = {k:s[k] for k in ('paused','drain_only','scheduler_checked_at','ready_ids','ready_phase_ids',
        'task_counts','due_job_ids','dispatch_error','watchdog_error','pools')}
    from owner_updates import questions, explain
    decisions=questions(state)
    out.update(pending_questions=decisions, blocked_groups=explain(state,h['blocked']), services=services,changed_during_sync=before['revision']!=s['revision'],
        running_tasks=[r['id'] for r in s['running_tasks']],running_phases=[p['id'] for p in s['running_phases']],
        inflight=active,managed_workers=workers,
        watchdog=[{k:w[k] for k in ('id','state','retries')} for w in s['watchdog']],
        pending_alerts=[dict(id=r['id'],state=r['state'],digest=r.get('task')=='wechat-digest') for r in s['pending_alerts']],
        dispatch_health={k:h.get(k) for k in ('signature','idle','notice','summary','cancel_review','blocked','import_error')},
        wechat=wx,errors=errors,candidate=choice,report=report,committed=commit)
    if commit:
        try:
            import execution_service
            execution_service.export()
        except Exception as exc:
            errors['execution_log']=type(exc).__name__
            report['fault']=True
        save(path,ledger)
        if (not any(report.values()) and not active and not choice and not s['due_job_ids']
            and not decisions and not s['pending_alerts'] and not errors and not s.get('dispatch_error')
            and not h.get('import_error') and all(r['state'] in ('operator_stopped','complete','needs_review') for r in workers)):
            return dict(quiet=True,report=report,services=services,paused=s['paused'],drain_only=s['drain_only'],
                        idle=h.get('idle',0),blocked_count=len(h['blocked']),cancel_review_count=len(h.get('summary',{}).get('cancelled_queued',[])),cancel_review_total=len(h['cancel_review']),
                        stopped=sum(r['stop'] for r in workers),pending_alerts=[],candidate=None)
    return out


@contextmanager
def exclusive():
    # SQLite releases the local mutex on process exit, including a crashed run.
    with closing(sqlite3.connect(q.DATA/'heartbeat-lock.sqlite3',timeout=5)) as db:
        db.execute('BEGIN IMMEDIATE')
        yield


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--run',action='store_true',help='sync, inspect, repair services, record report decisions')
    action.add_argument('--check',action='store_true',help='sync and inspect only, no service repair or report write')
    action.add_argument('--claim',metavar='TICKET',help='only after host checks authorization and capacity')
    args = parser.parse_args()
    with exclusive():
        output = claim(args.claim) if args.claim is not None else run(args.run)
    print(json.dumps(output,ensure_ascii=False))


if __name__=='__main__':
    main()
