"""Crash recovery for explicitly submitted Mac desktop work.

The queue DB is authoritative. A desktop worker owns an OS lock throughout a
claim. Time passing, network errors and sleep never prove that an owner died.
"""
from contextlib import contextmanager, ExitStack
from contextvars import ContextVar
import time
import hashlib
import json
import os
import subprocess
import sys
import uuid

import execution_log as journal
import task_worktree
import intake_review
import queue_recovery

ZH = False


def local(zh, en):
    return zh if ZH else en


OPTIONS = [
    local('已核实本步完成，跳过本步', 'Verified complete. Skip this step'),
    local('已确认原进程停止且本步未生效，仅重试本步',
          'Verified stopped with no effects. Retry this step'),
    local('取消剩余步骤，保留记录', 'Cancel remaining steps and keep history'),
]


@contextmanager
def ownership(data):
    """One stable inode per desktop queue. Never unlink a held lock."""
    import fcntl
    fd = os.open(data/'desktop-run.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(fd)


_batch = ContextVar('desktop_power_lease', default=None)


@contextmanager
def awake_batch():
    """Cover checkout and handoffs as long as there is runnable work."""
    with ExitStack() as stack:
        helper, started = None, None

        def renew():
            nonlocal helper, started
            # Allow a full 600s call within each 660s assertion. Acquire before release.
            if started is None or time.monotonic()-started >= 45 or (
                    helper is not None and helper.poll() is not None):
                previous = stack.pop_all()
                try:
                    started = time.monotonic()
                    helper = stack.enter_context(_power_assertion())
                finally:
                    previous.close()
            return helper

        token = _batch.set(renew)
        try:
            renew()
            yield
        finally:
            _batch.reset(token)


@contextmanager
def prevent_idle_sleep():
    renew = _batch.get()
    if renew:
        yield renew()
    else:
        with _power_assertion() as helper:
            yield helper


@contextmanager
def _power_assertion():
    helper = None
    if sys.platform == 'darwin' and os.environ.get('ALWAYS_ON_ALLOW_IDLE_SLEEP') != '1':
        try:
            helper = subprocess.Popen(
                ['/usr/bin/caffeinate', '-i', '-w', str(os.getpid()), '-t', '660'],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                close_fds=True, env={})
        except OSError:
            pass  # Power management must not change the outcome of a task.
    try:
        yield helper
    finally:
        if helper is not None:
            try:
                helper.terminate()
                try:
                    helper.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    helper.kill()
                    helper.wait(timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass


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
    import portable
    record = db.execute('SELECT metadata FROM runner_requests WHERE task=?', (task['id'],)).fetchone()
    if not record:
        raise ValueError('Missing desktop metadata')
    meta = json.loads(record[0])
    if not isinstance(meta,dict):
        raise ValueError('Invalid metadata')
    steps = meta.get('steps', [task['prompt']])
    if (meta['adapter'] != 'desktop' or not isinstance(steps, list) or not steps or
            not all(isinstance(x, str) and x.strip() for x in steps) or
            ('steps' in meta and portable.outline(steps) != task['prompt']) or
            portable.digest(task['title'], task['prompt'], meta['runner']) != meta['digest']):
        raise ValueError('Desktop plan changed')
    signature = digest(json.dumps([task['id'], task['depends_on'], meta], sort_keys=True))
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
    runner=json.loads(db.execute('SELECT metadata FROM runner_requests WHERE task=?',(tid,)).fetchone()[0])['runner']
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
                with prevent_idle_sleep():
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
        row = journal.start(root,tid,steps[slot],props['runner'],project=props['project'],
                            group=props['group'],requirement=task['title'],
                            # Keep a public run UUID distinct from redacted lease strings.
                            desktop_run=str(uuid.UUID(attempt['run'])),desktop_step=slot)
        ctx = journal.active.set((root,row))
        try:
            with prevent_idle_sleep():
                result,tokens = runner_adapters.desktop(steps[slot],props['runner'], **kwargs)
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
            if not isinstance(meta,dict) or meta.get('adapter')!='desktop':
                continue
            total=len(meta.get('steps',[task['prompt']]))
        except (ValueError,TypeError):
            continue
        if tid in active and active[tid] not in tracked:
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
