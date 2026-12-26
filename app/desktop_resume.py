"""Crash recovery for explicitly submitted Windows queue runners.

The queue DB is authoritative. A desktop worker owns an OS lock throughout a
claim. Time passing, network errors and sleep never prove that an owner died.
"""
from contextlib import contextmanager
import hashlib
import json
import sqlite3
import uuid

import execution_log as journal
import task_worktree
import intake_review
import queue_recovery

ZH = True


def local(zh, en):
    return zh if ZH else en


OPTIONS = [
    local('已核实本步完成，跳过本步', 'Verified complete. Skip this step'),
    local('已确认原进程停止且本步未生效，仅重试本步',
          'Verified stopped with no effects. Retry this step'),
    local('取消剩余步骤，保留记录', 'Cancel remaining steps and keep history'),
]


ADAPTERS = ('fixture', 'codex', 'external')


@contextmanager
def ownership(data, *, probe=False):
    """Use SQLite's native file locks on a separate DB. Never lock the task DB
    during an agent call. A dead process releases ownership on Windows too.
    A busy file is the only condition interpreted as another live worker.
    """
    path = data/'runner-ownership.sqlite3'
    if path.is_symlink():
        raise ValueError('Unsafe runner lock path')
    db = sqlite3.connect(path.as_uri()+'?mode=rw' if probe else path, uri=probe, timeout=0)
    try:
        try:
            db.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            if getattr(exc, 'sqlite_errorcode', None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            yield False
        else:
            yield True
    finally:
        db.close()


def owner_state(data):
    try:
        with ownership(data,probe=True) as free:
            return 'interrupted' if free else 'active'
    except (ValueError, OSError, sqlite3.Error):
        return 'unknown'


def outline(steps):
    if (not isinstance(steps,list) or not 1 <= len(steps) <= 32 or
            not all(isinstance(x,str) and x.strip() and '\0' not in x for x in steps)):
        raise ValueError('Expected 1–32 self-contained steps')
    text='\n'.join(f'{i}. {step}' for i,step in enumerate(steps,1))
    if len(text)>12000:
        raise ValueError('Steps exceed 12000 characters')
    return text


def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS desktop_attempts(
        run TEXT PRIMARY KEY, task TEXT, owner TEXT, signature TEXT,
        stage TEXT, step INTEGER, question TEXT UNIQUE)""")
    db.execute("CREATE INDEX IF NOT EXISTS desktop_attempts_task ON desktop_attempts(task)")
    db.execute("""CREATE TABLE IF NOT EXISTS desktop_receipts(
        task TEXT, step INTEGER, run TEXT, signature TEXT, output TEXT,
        at TEXT, PRIMARY KEY(task,step))""")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def plan(db, task):
    record = db.execute('SELECT metadata FROM runner_requests WHERE task=?', (task['id'],)).fetchone()
    if not record:
        raise ValueError('Missing desktop metadata')
    meta = json.loads(record[0])
    if not isinstance(meta,dict):
        raise ValueError('Invalid metadata')
    steps = meta.get('steps', [task['prompt']])
    if (meta['adapter'] not in ADAPTERS or not isinstance(steps, list) or not steps or
            not all(isinstance(x, str) and x.strip() for x in steps) or
            ('steps' in meta and outline(steps) != task['prompt'])):
        raise ValueError('Desktop plan changed')
    signature = digest(json.dumps([task['id'],task['title'],task['prompt'],task['depends_on'],meta], sort_keys=True))
    binding = task_worktree.binding(db, task['id'], meta)
    if binding:
        signature = digest(json.dumps([signature, binding]))
    return steps, signature


def receipts(db, tid, signature, count):
    # A missing trailing receipt still leaves a contiguous prefix. Compare it
    # with prior attempts before reclaiming, even after a clean pause.
    prior = db.execute("""SELECT MAX(step), COUNT(DISTINCT signature), MIN(signature)
                          FROM desktop_attempts WHERE task=?""", (tid,)).fetchone()
    rows = db.execute("""SELECT r.step, r.signature, r.output, a.step AS saved
                         FROM desktop_receipts r LEFT JOIN desktop_attempts a
                           ON a.run=r.run AND a.task=r.task AND a.signature=r.signature
                         WHERE r.task=? ORDER BY r.step""", (tid,)).fetchall()
    if ((prior[0] or 0) != len(rows) or len(rows) > count or
            (prior[1] and (prior[1] != 1 or prior[2] != signature)) or
            any(i != row['step'] or row['signature'] != signature or
                not isinstance(row['output'], str) or not row['output'].strip() or
                row['saved'] is None or row['saved'] <= i for i, row in enumerate(rows))):
        raise ValueError('Inconsistent step receipts')
    return [r['output'] for r in rows]


def register(db, tid):
    """Runs inside the same transaction as claimed and execution_history."""
    install(db)
    task = db.execute('SELECT * FROM tasks WHERE id=?', (tid,)).fetchone()
    steps, signature = plan(db, task)
    saved = receipts(db, tid, signature, len(steps))
    run, = db.execute("""SELECT run FROM execution_history WHERE task=? AND kind='task'
                         AND ended IS NULL AND state='running'""", (tid,)).fetchone()
    meta=json.loads(db.execute('SELECT metadata FROM runner_requests WHERE task=?',(tid,)).fetchone()[0])
    runner=meta['runner'] or meta['adapter']
    db.execute('UPDATE execution_history SET agent=? WHERE run=?',(runner,run))
    db.execute('INSERT INTO desktop_attempts VALUES(?,?,?,?,?,?,NULL)',
               (run, tid, digest(task['lease']), signature, 'ready', len(saved)))


def current(db, tid):
    task = db.execute("SELECT * FROM tasks WHERE id=? AND status='running'", (tid,)).fetchone()
    attempt = db.execute("""SELECT a.* FROM desktop_attempts a JOIN execution_history h
        ON h.run=a.run AND h.task=a.task WHERE a.task=? AND h.kind='task'
        AND h.ended IS NULL AND h.state='running'""", (tid,)).fetchone()
    if not task or not attempt or attempt['owner'] != digest(task['lease']):
        raise ValueError('Not the owning attempt')
    return task, attempt


def validated(db, task, attempt):
    steps, sig = plan(db, task)
    saved = receipts(db, task['id'], sig, len(steps))
    if sig != attempt['signature'] or len(saved) != attempt['step']:
        raise ValueError('Receipt or request changed')
    intake_review.require_review(db, task['id'], task['lease'])
    if queue_recovery.unresolved(db, task['id']):
        raise ValueError('Unresolved side effects')
    return steps, saved


def save(q, db, attempt, output):
    if not isinstance(output, str) or not output.strip():
        raise ValueError('Missing result')
    tid, slot = attempt['task'], attempt['step']
    db.execute('INSERT INTO desktop_receipts VALUES(?,?,?,?,?,?)',
               (tid, slot, attempt['run'], attempt['signature'], output, q.now()))
    db.execute("UPDATE desktop_attempts SET step=step+1,stage='ready' WHERE run=?", (attempt['run'],))
    q.record(db, tid, 'desktop_step_saved:'+str(slot+1))


def settle(q, db, tid, saved, complete):
    status = 'done' if complete else 'queued'
    result = '\n\n'.join(saved)
    db.execute('UPDATE tasks SET status=?,lease=NULL,updated=?,result=? WHERE id=?',
               (status, q.now(), result, tid))
    q.record(db, tid, 'done' if complete else 'desktop_resume_ready')
    return status


def question(q, db, task, attempt, steps, saved, reason):
    tid, slot = task['id'], attempt['step']
    qid = 'Q-resume-'+uuid.uuid4().hex[:16]
    text = local(
        f'第 {slot+1}/{len(steps)} 步没有确认结果。此前 {slot} 步已有回执。请核对执行记录和实际产物，原进程可能仍在运行。未选择时不重试。\n本步内容：',
        f'Step {slot+1} of {len(steps)} has no confirmed result. {slot} prior steps are saved. '
        'Check the run history and actual changes. The agent may still be running. No automatic retry.\nStep: ')
    text += steps[slot][:240] + ('…' if len(steps[slot]) > 240 else '')
    now = q.now()
    db.execute('INSERT INTO questions VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (qid, tid, text, json.dumps(OPTIONS, ensure_ascii=False), 'pending','me',
                None, None, '', now, now))
    db.execute("UPDATE desktop_attempts SET stage='review',question=? WHERE run=?", (qid,attempt['run']))
    db.execute("UPDATE tasks SET status='waiting_user',lease=NULL,result=?,updated=? WHERE id=?",
               ('\n\n'.join(saved+[reason]), now, tid))
    q.record(db, tid, 'question:'+qid)
    return 'waiting_user'


def answer(q, db, task, item, reply):
    """Only exact, task-bound decisions. Never turn free text into approval."""
    attempt = db.execute("SELECT * FROM desktop_attempts WHERE question=? AND task=? AND stage='review'",
                         (item['id'],task['id'])).fetchone()
    options = json.loads(item['options'])
    if not attempt or reply not in options or len(options)!=3:
        raise ValueError(local('请选择核对后的处理方式。','Choose a recovery option after checking results.'))
    tid = task['id']
    choice = options.index(reply)
    if choice == 2:
        db.execute("UPDATE tasks SET status='cancelled',updated=? WHERE id=?", (q.now(),tid))
        q.record(db,tid,'cancelled:desktop_review')
    else:
        steps, sig = plan(db, task)
        saved = receipts(db, tid, sig, len(steps))
        if (sig != attempt['signature'] or len(saved) != attempt['step'] or
                len(saved) >= len(steps) or queue_recovery.unresolved(db, tid)):
            raise ValueError('Review required. Inputs or checkpoint changed.')
        if choice == 0:
            output = local('本人核实本步已完成。','Step verified complete by owner.')
            save(q, db, attempt, output)
            saved.append(output)
        q.record(db, tid, 'owner_verified_done' if choice == 0 else 'owner_verified_no_effect')
        settle(q, db, tid, saved, len(saved)==len(steps))
    db.execute("UPDATE desktop_attempts SET stage='resolved' WHERE run=?", (attempt['run'],))
    q.record(db, tid, 'answered:'+item['id'])


def reconcile(q):
    """Called by the dispatcher at startup and before dispatch. Never invokes a model."""
    with ownership(q.DATA) as owned:
        if not owned:
            return 'active'
        with q.db() as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='desktop_attempts'").fetchone():
                return 'idle'
            row = db.execute("""SELECT t.id FROM tasks t JOIN execution_history h ON h.task=t.id
                JOIN desktop_attempts a ON h.run=a.run AND a.task=t.id
                WHERE t.status='running' AND h.state='running' AND h.ended IS NULL AND h.kind='task'""").fetchone()
            if not row:
                return 'idle'
            tid = row[0]
            task, attempt = current(db, tid)
            q.record(db, tid, 'desktop_interrupted:'+attempt['stage'])
            try:
                steps, saved = validated(db, task, attempt)
                if attempt['stage'] not in ('ready','calling'):
                    raise ValueError('Unknown stage')
            except (ValueError,KeyError,TypeError):
                db.execute("""UPDATE tasks SET status='needs_review',lease=NULL,updated=?,
                    result=result||? WHERE id=?""",
                    (q.now(), local('\n输入或回执有变，请核对后处理。','\nCheck inputs and receipts before continuing.'),tid))
                q.record(db,tid,'needs_review')
                outcome='needs_review'
            else:
                if attempt['stage']=='calling':
                    outcome=question(q,db,task,attempt,steps,saved,
                                     local('执行中断，结果未确认。','Interrupted. Outcome unknown.'))
                else:
                    outcome=settle(q,db,tid,saved,len(saved)==len(steps))
        queue_recovery.refresh_related(q.recovery_api(),tid)
        return outcome


def execute(q, task, props):
    """One durable receipt per explicit step. Never infer progress inside a prompt."""
    import runner_adapters
    tid, lease = task['id'], task['lease']
    root = q.DATA/'journal'
    options = {}
    while True:
        with q.db() as db:
            db.execute('BEGIN IMMEDIATE')
            current_task, attempt = current(db, tid)
            if current_task['lease'] != lease or attempt['stage'] != 'ready':
                raise ValueError('Attempt changed')
            steps, saved = validated(db, current_task, attempt)
            flags = dict(db.execute("SELECT key,value FROM settings WHERE key IN ('paused','drain_only')"))
            if len(saved)==len(steps) or any(v!='false' for v in flags.values()):
                state = settle(q,db,tid,saved,len(saved)==len(steps))
                break
            slot = len(saved)
            prepare = 'repo' in props and not options
            if not prepare:
                db.execute("UPDATE desktop_attempts SET stage='calling' WHERE run=?", (attempt['run'],))
                q.record(db,tid,'desktop_calling:'+str(slot+1))
        if prepare:
            # Run Git outside the queue transaction. Check pause and receipts again before dispatch.
            try:
                options['workspace'] = task_worktree.prepare(q, tid, lease, props)
            except (OSError, RuntimeError, ValueError) as exc:
                message = local('请检查任务工作区。本步尚未调用执行器。', 'Check the task worktree. This step was not dispatched.')
                if isinstance(exc, task_worktree.WorkspaceError):
                    message += ' ' + str(exc)
                q.finish(tid, lease, 'needs_review', message)
                state = 'needs_review'
                break
            continue
        kwargs, options = options, {}
        row = journal.start(root,tid,steps[slot],props['runner'] or props['adapter'],project=props['project'],
                            group=props['group'],requirement=task['title'],
                            # Keep a public run UUID distinct from redacted lease strings.
                            desktop_run=str(uuid.UUID(attempt['run'])),desktop_step=slot)
        ctx = journal.active.set((root,row))
        try:
            if props['adapter']=='external':
                result,tokens = runner_adapters.external(steps[slot],props['runner'], **kwargs)
            else:
                result,tokens = runner_adapters.adapter(props['adapter'])(steps[slot], **kwargs)
            with q.db() as db:
                db.execute('BEGIN IMMEDIATE')
                live, active = current(db,tid)
                if live['lease']!=lease or active['stage']!='calling' or active['step']!=slot:
                    raise ValueError('Receipt belongs to another attempt')
                validated(db,live,active)
                save(q,db,active,result)
        except Exception as exc:
            with q.db() as db:
                db.execute('BEGIN IMMEDIATE')
                live,active=current(db,tid)
                if active['stage']!='calling' or live['lease']!=lease:
                    raise
                q.record(db,tid,'needs_review')
                question(q,db,live,active,steps,saved,type(exc).__name__)
            journal.finish(root,row,'review',error=type(exc).__name__)
            state='needs_review'
            break
        finally:
            journal.active.reset(ctx)
        journal.finish(root,row,'done',result,tokens,acceptance='Step receipt saved')
    queue_recovery.refresh_related(q.recovery_api(),tid)
    return state


def annotate(db, tasks):
    """Augment the local task detail without exposing leases or prompt metadata."""
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if 'task_worktrees' in tables:
        task_worktree.annotate(db, tasks)
    if 'runner_requests' not in tables:
        return
    tracked = set()
    if 'desktop_attempts' in tables:
        tracked = {r[0] for r in db.execute("SELECT run FROM desktop_attempts WHERE task IN (SELECT id FROM tasks WHERE status='running')")}
    active = dict(db.execute("""SELECT task,run FROM execution_history
        WHERE ended IS NULL AND state='running' AND kind='task'"""))
    requests = dict(db.execute("""SELECT task,metadata FROM runner_requests JOIN tasks ON task=id
        WHERE status NOT IN ('done','cancelled','archived')"""))
    for task in tasks:
        tid = task['id']
        if tid not in requests or task['status'] in ('done','cancelled','archived'):
            continue
        try:
            meta=json.loads(requests[tid])
            if not isinstance(meta,dict) or meta.get('adapter') not in ADAPTERS:
                continue
            total=len(meta.get('steps',[task['prompt']]))
        except (ValueError,TypeError):
            continue
        if tid in active:
            if active[tid] in tracked:
                task['runner_tracked']=True
            else:
                task['untracked_run']=active[tid]
        if total>1:
            saved=0
            if 'desktop_receipts' in tables:
                saved=db.execute('SELECT count(*) FROM desktop_receipts WHERE task=?',(tid,)).fetchone()[0]
            task['desktop_steps']={'saved':saved,'total':total}


def review_legacy(q, tid, run):
    """Old builds had no worker lock. Only a local owner can attest it has stopped."""
    with ownership(q.DATA) as owned:
        if not owned:
            raise ValueError('Desktop worker active')
        with q.db() as db:
            db.execute('BEGIN IMMEDIATE')
            task = db.execute("SELECT * FROM tasks WHERE id=? AND status='running'",(tid,)).fetchone()
            if not task:
                raise ValueError('Task changed')
            info=dict(task)
            annotate(db,[info])
            if not run or info.get('untracked_run')!=run:
                raise ValueError('This run is no longer eligible')
            steps,_=plan(db,task)
            if len(steps)!=1:
                raise ValueError('Cannot infer progress for an untracked plan')
            register(db,tid)
            _,attempt=current(db,tid)
            validated(db,task,attempt)
            q.record(db,tid,'owner_verified_worker_stopped')
            question(q,db,task,attempt,steps,[],local('旧版执行结果需核对。','Legacy run requires review.'))
        queue_recovery.refresh_related(q.recovery_api(),tid)
