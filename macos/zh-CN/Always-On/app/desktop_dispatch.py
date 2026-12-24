"""Deliver one eligible task to the configured chat through the official local CLI."""
import json
import subprocess
from pathlib import Path


def lifecycle(history):
    # Look backwards only for lifecycle metadata. Unknown state defers delivery.
    with history.open('rb') as stream:
        stream.seek(0, 2)
        stream.seek(max(0, stream.tell() - 4_000_000))
        for line in reversed(stream.readlines()):
            if b'"task_started"' not in line and b'"task_complete"' not in line and b'"turn_aborted"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get('payload', {}).get('type')
            if event.get('type') == 'event_msg' and kind in ('task_started','task_complete','turn_aborted'):
                return kind
    return None

def idle(history):
    return lifecycle(history) in ('task_complete','turn_aborted')


def current_history(settings):
    original=Path(settings['history'])
    thread=settings['thread'].lower()
    import re
    if not re.fullmatch(r'[a-z0-9-]+',thread):raise ValueError('Invalid thread')
    candidates={original,*((Path.home()/'.codex/sessions').glob(f'*/*/*/*-{thread}_*.jsonl'))}
    return max((p for p in candidates if p.is_file()),key=lambda p:(p.stat().st_mtime_ns,p.name))

def deliver(broker, snapshot, settings):
    if snapshot['paused']:
        return
    live = {t['id']:t for t in [*snapshot['tasks'],*snapshot.get('phases',[])]}
    reserved = set(snapshot.get('reserved_task_ids', ()))
    reserved.update(p['task_id'] for p in snapshot.get('phases',[]) if p['status'] in ('running','queued','failed','needs_review'))
    busy = any(t['status']=='running' for t in snapshot['tasks']) or any(
        p['status']=='running' and p.get('executor','codex')=='codex' for p in snapshot.get('phases',[]))
    def dispatch_order(entry):
        task=live.get(json.loads(entry['payload']).get('id'),{})
        return (0 if entry['id'].startswith('recover:') else 1, task.get('source_rank',2),task.get('position',0))
    for entry in sorted(broker.snapshot()['outbox'],key=dispatch_order):
        if entry['state'] != 'pending' or not entry['id'].startswith(('ready:','phase:','resume:','recover:',)):
            continue
        payload=json.loads(entry['payload'])
        target=payload['id']
        import re
        if not re.fullmatch(r'[\w.-]+',target):continue
        task=live.get(target)
        if entry['id'].startswith('ready:'):
            if snapshot.get('drain_only') or busy or not task or target in reserved or task['status'] not in ('queued','waiting_quota') or entry['id']!=f"ready:{target}:{task['updated']}":
                continue
            from event_scheduler import timestamp, now
            from dispatch_control import analyze
            if analyze(dict(snapshot,phases=snapshot.get('phases',[])),now())['ready'][:1]!=[target]:
                continue
            message=f"Queue {entry['id']}: in {Path(__file__).parent}. Verify the current task authorization, pause, dependencies and quota. Use queue_store.claim(task_id='{target}'). Execute only if claimed. Resolve any intake_review before work. Save verified receipts with the original lease."
        elif entry['id'].startswith('phase:'):
            from dispatch_control import analyze
            from event_scheduler import now
            if busy or not task or entry['id']!=f"phase:{target}:{task['updated']}":continue
            options=analyze(snapshot,now())
            if options['ready'] or options['development'][:1]!=[target]:continue
            message=f"Queue development phase {target} in {Path(__file__).parent}. Recheck the phase authorization, pause, dependencies and quota. Use queue_phases.claim(queue_store, phase_id='{target}'). Execute only if claimed. Save verified receipts with queue_phases.finish. Leave whole-task acceptance unchanged."
        else:
            continue
        message += " Report the concrete task in plain language, what changed, evidence and remaining work. Never report only an ID."
        if not idle(current_history(settings)):
            return 'host_busy_or_unknown'
        with broker.connect() as db:
            from dispatch_control import valid_delivery
            db.execute('BEGIN IMMEDIATE')
            if not valid_delivery(db,entry['id'],target,now()):return 'changed'
            if not db.execute("UPDATE dispatch_outbox SET state='submitting' WHERE id=? AND state='pending'",(entry['id'],)).rowcount:
                return
        code,warning=None,None
        try:
            result = subprocess.run([settings['cli'],'queue','--thread',settings['thread'],'--message',message,'--resume'],capture_output=True,timeout=40,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            code=result.returncode
            warning='stderr' if result.stderr.strip() else ''
            state = 'delivered' if code==0 and not warning else 'transport_review'
        except (OSError,subprocess.TimeoutExpired) as ex:
            warning=type(ex).__name__
            state = 'transport_review'
        with broker.connect() as db:
            # Never store the message, CLI output, or execution lease in diagnostics.
            db.execute("create table if not exists transport_attempts(at text,kind text,target text,state text,exit_code integer,warning text)")
            db.execute("insert into transport_attempts values(strftime('%Y-%m-%dT%H:%M:%fZ','now'),?,?,?,?,?)",
                       (entry['id'].split(':')[0],target,state,code,warning))
            db.execute("UPDATE dispatch_outbox SET state=? WHERE id=? AND state='submitting'",(state,entry['id']))
        return state


def serve_transition():
    """Keep the existing broker's live external worker until its next normal restart."""
    import sqlite3
    import time
    import queue_store
    from event_scheduler import Broker
    from queue_config import load
    data = load()['data_dir']
    broker = Broker(data / 'queue.sqlite3')
    settings = json.loads((data/'desktop-dispatch.json').read_text(encoding='utf-8'))
    while True:
        try:
            status = json.loads((data/'event-scheduler-status.json').read_text(encoding='utf-8'))
            if status.get('native_codex_push') == 'queue_resume_configured':
                return
            if status.get('pending_outbox') and idle(current_history(settings)):
                deliver(broker, queue_store.snapshot(), settings)
        except (OSError, ValueError, sqlite3.OperationalError):
            pass
        time.sleep(3)

if __name__ == "__main__":
    serve_transition()
