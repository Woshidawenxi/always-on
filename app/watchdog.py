"""Queue progress supervision. Only local operator configuration may name an executable."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS progress_watch(
 id TEXT PRIMARY KEY, lease TEXT, signature TEXT, since REAL, retries INTEGER, state TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS problem_mail(
 id TEXT PRIMARY KEY, task TEXT, reason TEXT, state TEXT, message_id TEXT);
"""
WINDOW = 900


def init(broker):
    with broker.connect() as db:
        db.executescript(SCHEMA)


def advance(db, key, lease, signature, at, window):
    row = db.execute("SELECT * FROM progress_watch WHERE id=?", (key,)).fetchone()
    if not row or row['lease'] != lease or row['signature'] != signature:
        db.execute("INSERT OR REPLACE INTO progress_watch VALUES(?,?,?,?,0,'observing','')",
                   (key, lease, signature, at))
        return 'observe'
    if row['state'] in ('needs_review', 'complete') or at - row['since'] < window:
        return 'observe'
    if row['retries'] == 0:
        db.execute("UPDATE progress_watch SET retries=1,since=?,state='recovery_due' WHERE id=?", (at,key))
        return 'restart'
    return 'review'


def problem(db, key, lease, reason):
    code = 'QW-' + hashlib.sha256((key+'|'+lease).encode()).hexdigest()[:16]
    db.execute("INSERT OR IGNORE INTO problem_mail VALUES(?,?,?,'pending',NULL)", (code,key,reason))
    db.execute("UPDATE progress_watch SET state='needs_review',note=? WHERE id=?",(reason,key))


def retire(q, broker, row, phase, reason):
    # Issue + retirement are committed together. An old lease cannot retire a new owner.
    with broker.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute("SELECT 1 FROM settings WHERE key='paused' AND value='true'").fetchone():
            return
        table = 'work_phases' if phase else 'tasks'
        changed = db.execute(f"UPDATE {table} SET status='needs_review',updated=?,result=coalesce(result,'')||?,lease=NULL "
                             "WHERE id=? AND status='running' AND lease=?",
                             (q.now(),'\n'+reason,row['id'],row['lease'])).rowcount
        if not changed:
            return
        problem(db,row['id'],row['lease'],reason)
        q.record(db,row.get('task_id',row['id']),'watchdog_needs_review:'+row['id'])
    if not phase:
        q.md(next(t for t in q.snapshot()['tasks'] if t['id']==row['id']))


def artifacts(row):
    cp = row.get('checkpoint') or {}
    refs = cp.get('payload',{}).get('artifacts',[])
    versions = []
    for ref in refs:
        try:
            stat = Path(ref['path']).stat()
            versions.append((stat.st_size,stat.st_mtime_ns))
        except FileNotFoundError:
            versions.append(None)
    return json.dumps([row.get('updated'),cp.get('checkpoint_key'),versions])


def supervise_leases(q,broker,snapshot,at):
    for phase, rows in ((False,snapshot['tasks']),(True,snapshot.get('phases',[]))):
        for row in rows:
            if row['status']!='running':
                continue
            # Timers cannot fence a living agent, including across sleep.
            if not phase and (row.get('runner_tracked') or row.get('untracked_run')):
                continue
            key, lease = row['id'],row['lease']
            with broker.connect() as db:
                action = advance(db,key,lease,artifacts(row),at,WINDOW)
            if action=='restart':
                if phase and row.get('executor')!='codex':
                    # Never synthesize a second external worker. Reconcile its existing job's receipt.
                    matched=[j for j in broker.snapshot()['jobs'] if json.loads(j['payload']).get('phase_lease')==lease]
                    if any(j['state'] in ('quota_wait','running') for j in matched):
                        # A dispatched worker needs a positive checkpoint; a future quota deadline is authoritative.
                        if any(j['state']=='quota_wait' and j['due_at'] for j in matched):
                            with broker.connect() as db:
                                from event_scheduler import timestamp
                                until=max(timestamp(j['due_at']).timestamp() for j in matched if j['state']=='quota_wait' and j['due_at'])
                                if until>at:
                                    db.execute("UPDATE progress_watch SET since=?,retries=0,state='quota_wait' WHERE id=?",(until-WINDOW,key))
                                    continue
                # Recovery is visible to the original owner via progress_watch only.
                continue
            elif action=='review':
                retire(q,broker,row,phase,'连续两个观察窗口没有检查点或登记产物变化。已发起一次原凭证恢复，仍未观察到进展。')


def matching(script):
    import psutil
    target=os.path.normcase(str(script.resolve()))
    matches=[]
    for p in psutil.process_iter(['cmdline','name']):
        args=p.info['cmdline'] or []
        if 'python' in (p.info['name'] or '').lower() and any(os.path.normcase(a)==target for a in args[1:]):
            matches.append(p)
    return matches


def supervise_worker(broker, config, at):
    # Trusted local registration, never read commands from task prompts or outbox payloads.
    root=Path(config['directory']).resolve(strict=True)
    script=(root/config['script']).resolve(strict=True)
    script.relative_to(root)
    key=config['id']
    version=config['version']
    marker=config.get('stop_marker')
    if marker and (marker_path:=root/marker).exists():
        raw=marker_path.read_bytes()
        stop=json.loads(raw)
        incident=hashlib.sha256(raw).hexdigest()
        event='stop:'+incident
        reason='后台任务已停止提交。'
        if 'HTTP 402' in stop.get('detail',''):
            reason+='服务返回 HTTP 402，请核对计费状态。'
        elif stop.get('error'):
            reason+='执行错误：'+str(stop['error'])[:70]+'。'
        if stop.get('at'):
            from event_scheduler import timestamp
            stopped_at=timestamp(stop['at']).timestamp()
        else:
            stopped_at=marker_path.stat().st_mtime
        with broker.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            problem(db,key,version+event,reason)
            db.execute("INSERT OR REPLACE INTO progress_watch VALUES(?,?,?,?,0,'operator_stopped',?)",
                       (key,version,event,stopped_at,reason))
        return
    window=config.get('stall_seconds',WINDOW)
    paths=list(root.glob(config['progress_glob']))
    signature=json.dumps([len(paths),max((p.stat().st_mtime_ns for p in paths),default=0)])
    live=matching(script)
    with broker.connect() as db:
        row=db.execute("SELECT * FROM progress_watch WHERE id=?",(key,)).fetchone()
        if row and row['lease']==version and row['state'] in ('complete','needs_review'):
            return
        receipt=root/config['completion']
        if receipt.is_file() and json.loads(receipt.read_text('utf8')).get('state')==config['completion_state'] and all((root/p).is_file() for p in config['required_outputs']):
            db.execute("INSERT OR REPLACE INTO progress_watch VALUES(?,?,?,?,0,'complete','verified completion receipt')",
                       (key,version,signature,at))
            return
        action=advance(db,key,version,signature,at,window)
        if len(live)>1:
            problem(db,key,version,'检测到多个同入口进程，停止派发并核验所有者')
            return
        note=json.dumps({'pid':live[0].pid if live else None,'validated':len(paths)},sort_keys=True)
        seen='running_verified' if live else 'worker_absent'
        db.execute("UPDATE progress_watch SET note=?,state=CASE WHEN retries=0 THEN ? ELSE state END WHERE id=?",
                   (note,seen,key))
        if action=='review':
            if live:
                live[0].terminate()
                try:
                    live[0].wait(10)
                except Exception:
                    note+='; 原进程退出仍待确认'
            problem(db,key,version,'已尝试一次断点恢复，仍无新增通过校验的产物。'+note)
            return
    if action=='restart':
        # Revalidate identities and terminate only the exact registered checkpoint-safe worker.
        if live:
            live[0].terminate()
            try:
                live[0].wait(10)
            except Exception as exc:
                with broker.connect() as db:
                    problem(db,key,version,'原进程未确认退出，无法安全恢复：'+type(exc).__name__)
                return
        if matching(script):
            return
        with (root/'watchdog.log').open('ab') as log:
            subprocess.Popen([sys.executable,'-X','utf8','-u',str(script)],cwd=root,stdout=log,stderr=log,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))


def reconcile_delivery(q, broker, snapshot, at):
    """Observe accepted dispatch until a real claim. A retry uses the same intent id."""
    states={t['id']:t for t in [*snapshot['tasks'],*snapshot.get('phases',[])]}
    if any(t['status']=='running' for t in snapshot['tasks']) or any(
            p['status']=='running' and p.get('executor','codex')=='codex' for p in snapshot.get('phases',[])):
        return
    for entry in broker.snapshot()['outbox']:
        if not entry['id'].startswith(('ready:','phase:')) or entry['state'] not in ('delivered','transport_review','submitting'):
            continue
        target=states.get(json.loads(entry['payload'])['id'])
        if not target or target.get('execution_state') in ('dependency_blocked','waiting_dependency') or target['status'] not in ('queued','waiting_quota'):
            continue
        phase=entry['id'].startswith('phase:')
        from dispatch_control import valid_delivery
        if entry['id']!=('phase:' if phase else 'ready:')+target['id']+':'+target['updated']:
            continue
        key=entry['id']
        with broker.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not valid_delivery(db,key,target['id'],q.now()):continue
            action=advance(db,key,target['updated'],'awaiting_claim',at,WINDOW)
            if action=='restart':
                db.execute("UPDATE dispatch_outbox SET state='pending' WHERE id=? AND state=?", (key,entry['state']))
            elif action=='review':
                table='work_phases' if phase else 'tasks'
                changed=db.execute(f"UPDATE {table} SET status='needs_review',result=result||?,updated=? WHERE id=? "
                                   "AND updated=? AND status IN ('queued','waiting_quota')",
                                   ('\n两次投递后仍未领取，已释放队列位置',q.now(),target['id'],target['updated'])).rowcount
                if changed:
                    db.execute("UPDATE dispatch_outbox SET state='transport_review_closed' WHERE id=?",(key,))
                    problem(db,key,target['updated'],'两次投递后仍无真实领取：'+target['id'])
                    q.record(db,target.get('task_id',target['id']),'dispatch_not_claimed')
        if action=='review' and not phase:
            q.md(next(t for t in q.snapshot()['tasks'] if t['id']==target['id']))


def tick(q,broker,config,snapshot):
    init(broker)
    if any(row.get('runner_tracked') for row in snapshot['tasks']):
        import desktop_resume
        if desktop_resume.reconcile(q) not in ('idle','active'):
            snapshot=q.snapshot()
    if snapshot['paused']:
        with broker.connect() as db:
            db.execute("UPDATE progress_watch SET since=? WHERE state NOT IN ('complete','needs_review','closed')",(time.time(),))
        return
    at=time.time()
    supervise_leases(q,broker,snapshot,at)
    registry=config['data_dir']/'managed-workers.json'
    items=json.loads(registry.read_text('utf-8-sig')) if registry.is_file() else []
    for item in items:
        try:
            supervise_worker(broker,item,at)
        except (OSError,ValueError,ImportError,subprocess.SubprocessError) as exc:
            reason='运行证据或恢复入口无法核验：'+type(exc).__name__
            with broker.connect() as db:
                key=item['id']
                db.execute("INSERT OR IGNORE INTO progress_watch VALUES(?,?,?, ?,0,'observing','')",
                           (key,item['version'],'unverified',at))
                problem(db,key,item['version'],reason)
    with broker.connect() as db:
        # Owner-mail receipts settle the wake intent, including a desktop
        # warning followed by successful delivery in the heartbeat.
        db.execute("""update dispatch_outbox set state='notification_confirmed'
                      where state in ('pending','submitting','transport_review','delivered')
                      and id in (select 'problem:'||id from problem_mail
                                 where state='sent' and length(trim(message_id))>0)""")
        # The mail client consumes incident records directly. No Agent wake.
    # Clear obsolete undelivered events; retain the original rows as audit history.
    current=q.snapshot()
    managed={item['id'] for item in items}
    active={r['id'] for r in [*current['tasks'],*current.get('phases',[])] if r['status']=='running'}
    from dispatch_control import analyze
    gates=analyze(current,q.now())
    blocked=set(gates['blocked'])
    ready={'ready:'+r['id']+':'+r['updated'] for r in current['tasks'] if r['id'] not in blocked and r['status'] in ('queued','waiting_quota')}
    ready.update('phase:'+r['id']+':'+r['updated'] for r in current.get('phases',[]) if r['id'] not in blocked and r['status']=='queued')
    with broker.connect() as db:
        for item in list(db.execute("SELECT id FROM progress_watch WHERE state NOT IN ('needs_review','complete','closed')")):
            if item['id'] not in (managed | active | ready):
                db.execute("UPDATE progress_watch SET state='closed' WHERE id=?",(item['id'],))
    if not current.get('drain_only'):
        reconcile_delivery(q,broker,current,at)
    live={r['id']:r for r in [*current['tasks'],*current.get('phases',[])]}
    for entry in broker.snapshot()['outbox']:
        if entry['state']!='pending' or not entry['id'].startswith(('ready:','phase:','resume:','recover:')):
            continue
        request=json.loads(entry['payload'])
        row=live.get(request['id'])
        ready=entry['id'].startswith(('phase:','ready:'))
        valid=(row and ((row['id'] not in blocked and row['status'] in ('queued','waiting_quota') and entry['id']==('phase:' if 'task_id' in row else 'ready:')+row['id']+':'+row['updated']) if ready
                         else (row['status']=='running' and row['lease']==request.get('lease'))))
        if not valid:
            broker.supersede(entry['id'])


def packet(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='progress_watch'").fetchone():
        return {'watchdog':[],'pending_alerts':[]}
    return {'watchdog':[dict(r) for r in db.execute("SELECT * FROM progress_watch WHERE state!='closed' ORDER BY id")],
            'pending_alerts':[dict(r) for r in db.execute("SELECT * FROM problem_mail WHERE state!='sent' ORDER BY id")]}


def mail(broker,action,identifier,message_id=None):
    from contextlib import closing
    import sqlite3
    with broker.connect() as db:
        if db.execute("SELECT 1 FROM problem_mail WHERE id=?", (identifier,)).fetchone():
            return _mail(db,action,identifier,message_id)
    path=broker.database.with_name('wechat-notices.sqlite3')
    if not path.is_file():return False
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=rw',uri=True)) as c,c:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='problem_mail'").fetchone():return False
        return _mail(c,action,identifier,message_id)

def _mail(db,action,identifier,message_id):
        if action=='mail-receipt' and not (message_id or '').strip():raise ValueError('Missing Gmail receipt')
        if action=='mail-claim':
            changed=db.execute("UPDATE problem_mail SET state='sending' WHERE id=? AND state='pending'",(identifier,)).rowcount
        elif message_id:
            changed=db.execute("UPDATE problem_mail SET state='sent',message_id=? WHERE id=? AND state='sending'",
                               (message_id,identifier)).rowcount
        else:
            raise ValueError('A Gmail message receipt is required')
        return bool(changed)


if __name__=='__main__':
    from event_scheduler import Broker
    from queue_config import load
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['mail-claim','mail-receipt'])
    parser.add_argument('id')
    parser.add_argument('--message-id')
    args=parser.parse_args()
    broker=Broker(load()['data_dir']/'queue.sqlite3')
    init(broker)
    print(json.dumps({'changed':mail(broker,args.action,args.id,args.message_id)}))

