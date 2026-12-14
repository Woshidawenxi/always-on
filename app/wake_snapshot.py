"""Small metadata-only wake packet; no task bodies, model calls or automatic claims."""
import argparse
import collections
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from event_scheduler import now, timestamp
from queue_phases import active_task_ids


def build(data_dir, workbench):
    data_dir, workbench = Path(data_dir), Path(workbench) if workbench else None
    with closing(sqlite3.connect('file:' + (data_dir / 'queue.sqlite3').as_posix() + '?mode=ro', uri=True)) as c:
        c.row_factory = sqlite3.Row
        c.execute("BEGIN")
        paused = c.execute("SELECT value FROM settings WHERE key='paused'").fetchone()
        drain_only = bool(c.execute("SELECT 1 FROM settings WHERE key='drain_only' AND value='true'").fetchone())
        rank = 'source_rank,' if 'source_rank' in {r[1] for r in c.execute('pragma table_info(tasks)')} else ''
        tasks = [dict(r) for r in c.execute('SELECT id,status,position,updated,not_before,depends_on FROM tasks ORDER BY '+rank+'position,id')]
        from queue_recovery import unresolved
        for t in tasks:
            if t['status'] in ('queued','waiting_quota'):
                t['uncertain_effects']=unresolved(c,t['id'])
        if rank:
            ranks=dict(c.execute("select id,source_rank from tasks"))
            for t in tasks:t['source_rank']=ranks[t['id']]
        phases = [dict(r) for r in c.execute("SELECT id,task_id,status,lease,executor FROM work_phases WHERE status='running'")]
        reserved = active_task_ids(c)
        running_reserved=sorted(reserved)
        pending_phases=[dict(r) for r in c.execute("SELECT * FROM work_phases WHERE status IN ('queued','failed','needs_review')")]
        settled=[dict(r) for r in c.execute("SELECT id,task_id,status,executor FROM work_phases WHERE status IN ('implemented','cancelled','archived')")]
        for p in phases+pending_phases:
            p['scope']=[r[0] for r in c.execute('SELECT task_id FROM phase_task_scope WHERE phase_id=?',(p['id'],))]
        reserved.update(p['task_id'] for p in pending_phases)
        pending = [r[0] for r in c.execute("SELECT id FROM dispatch_outbox WHERE state='pending' ORDER BY created LIMIT 8")]
        jobs = [dict(r) for r in c.execute('SELECT id,state,due_at FROM dispatch_jobs ORDER BY id')]
        from watchdog import packet
        observed=packet(c)
    # Optional notification store. An unavailable adapter never blocks a claim.
    notice_path=data_dir/'wechat-notices.sqlite3'
    if notice_path.is_file():
        try:
            with closing(sqlite3.connect(notice_path.resolve().as_uri()+'?mode=ro',uri=True,timeout=.1)) as alerts:
                alerts.row_factory=sqlite3.Row
                if alerts.execute("select 1 from sqlite_master where name='problem_mail'").fetchone():
                    seen={r['id'] for r in observed['pending_alerts']}
                    observed['pending_alerts'].extend(dict(r) for r in alerts.execute("select * from problem_mail where state!='sent' order by id") if r['id'] not in seen)
        except sqlite3.Error as exc:observed['notification_error']=type(exc).__name__
    health_path=data_dir/'event-scheduler-status.json'
    try:
        health=json.loads(health_path.read_text('utf8'))
    except (OSError,ValueError):
        health={}
    registry=data_dir/'managed-workers.json'
    workers = {item['id']: item for item in json.loads(registry.read_text('utf-8-sig'))} if registry.exists() else {}
    keys = workers.keys()
    for row in observed['watchdog']:
        worker = workers.get(row['id'])
        if not worker or row['state'] != 'operator_stopped' or row['lease'] != worker.get('version'):
            continue
        folder = Path(worker['directory'])
        try:
            marker = (folder / worker['stop_marker']).read_bytes()
            if row['signature'] != 'stop:' + hashlib.sha256(marker).hexdigest():
                continue
            if json.loads(marker).get('event') == 'rollback_and_stop':
                row['stop_origin'] = 'automatic_rollback'
            plan = json.loads((folder / 'source-plan.json').read_bytes())
            progress = json.loads((folder / 'performance-current.json').read_bytes())
            if (plan.get('prompt_sha256') == row['lease'] and progress.get('source_coverage_complete')
                    and progress['sessions'] == plan['sessions'] and progress['messages'] == plan['messages']):
                row['source_coverage'] = {'sessions': progress['sessions'], 'messages': progress['messages']}
                row['note'] = progress['status'] + '。' + row['note']
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            # Optional coverage metadata must never block queue recovery.
            continue
    ledger = json.loads((workbench / 'state/provider-capacity-v1.json').read_text(encoding='utf-8')) if workbench else {'pools':[]}
    pools = [{k: p.get(k) for k in ('pool_id','status','active_runs','provider_reset_at','estimated_reset_at','next_probe_at')}
             for p in ledger['pools'] if p.get('authorized')]
    stable = {'paused': bool(paused and paused[0] == 'true'), 'tasks': tasks, 'running_phases': phases,
              'pending_outbox': pending, 'jobs': jobs, 'pools': pools, 'reserved_task_ids': sorted(reserved)}
    stable.update(observed,drain_only=drain_only)
    from dispatch_control import analyze
    health_file=data_dir/'dispatch-health.json'
    try:
        diagnostic=json.loads(health_file.read_bytes())
        if not isinstance(diagnostic,dict):diagnostic={}
    except (OSError,ValueError):diagnostic={}
    stable['phase_states']=[(p['id'],p['status'],p.get('updated'),p.get('depends_on'),p.get('scope')) for p in pending_phases+settled]
    stable['dispatch_notice']=[diagnostic.get(k) for k in ('notice','signature','import_error')]
    live=analyze(dict(stable,phases=phases+pending_phases+settled,reserved_task_ids=running_reserved),now())
    # Never report a cached ready id after claim/finish. Keep the diagnostic clock separate.
    if diagnostic.get('signature')!=live['signature']:
        diagnostic={**live, 'import_error':diagnostic.get('import_error',''),
                    'at':diagnostic.get('at'), 'idle':0, 'recomputed':True}
    # Cached metadata may carry an old breakdown even when eligibility matches.
    diagnostic.update({k:live[k] for k in ('summary','ready','development','blocked','cancel_review')})
    dev=live['development']
    # The clock can release work without any row changing.
    stable['eligible']=(live['ready'],dev)
    revision = hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()
    ack_path = data_dir / 'wake-ack.json'
    ack = json.loads(ack_path.read_text(encoding='utf-8')) if ack_path.exists() else {}
    return {**observed,'ready_phase_ids':dev,'dispatch_health':diagnostic,'dispatch_error':health.get('dispatch_error'),'managed_workers':[r for r in observed['watchdog'] if r['id'] in keys],
            'running_tasks':[t for t in tasks if t['status']=='running'],'scheduler_checked_at':health.get('at'),'watchdog_error':health.get('watchdog_error'),'revision': revision, 'changed_since_ack': revision != ack.get('revision'),
            'paused': stable['paused'], 'task_counts': dict(collections.Counter(t['status'] for t in tasks)),
            'drain_only':drain_only,'ready_ids': live['ready'][:8], 'running_phases': phases, 'pending_outbox': pending,
            'jobs': jobs, 'due_job_ids': [j['id'] for j in jobs if j['state'] in ('queued','quota_wait')
                and (not j['due_at'] or timestamp(j['due_at']) <= timestamp(now()))], 'pools': pools,
            'rule': 'Read task body only for selected actionable work; readiness never bypasses lease, pause or review gates.'}


if __name__ == '__main__':
    from queue_config import load
    p = argparse.ArgumentParser()
    p.add_argument('--ack', help='Explicitly acknowledge an actually handled revision; reading alone never acknowledges.')
    args = p.parse_args()
    config = load()
    packet = build(config['data_dir'], config['memory_workbench_dir'])
    if args.ack:
        if args.ack != packet['revision']:
            raise ValueError('State changed; do not acknowledge stale work')
        (config['data_dir'] / 'wake-ack.json').write_text(json.dumps({'revision': args.ack, 'at': now()}), encoding='utf-8')
    print(json.dumps(packet, ensure_ascii=False, separators=(',', ':')))
