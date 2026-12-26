"""Ordered checkpoints for the agent already working in the user's chat.

The host plans from the direct request. This module neither parses documents as
instructions nor launches a model, claims a task, or approves an action.
"""
import json
import sys
from pathlib import Path

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import execution_log
import intake_review
import queue_recovery as recovery

PREFIX = 'chat-v1:'


def fingerprint(value):
    return recovery.digest(recovery.pack(value).encode())


def text(value, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or '\0' in value:
        raise ValueError('Expected short, nonempty text')
    return execution_log.clean(value.strip())


def read(db, row):
    """Read a contiguous prefix. Reject edits, missing receipts and changed plans."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='checkpoints'").fetchone():
        return None
    # Losing the last receipt must not turn a completed step into a new dispatch.
    events = [r[0] for r in db.execute(
        """SELECT event FROM events WHERE task=? AND
           (event GLOB 'checkpoint:chat-v1:*' OR event GLOB 'chat-answer:*') ORDER BY id""",
        (row['id'],))]
    records = dict(db.execute("""SELECT checkpoint_key,payload FROM checkpoints
        WHERE task_id=? AND checkpoint_key GLOB 'chat-v1:*'""", (row['id'],)))
    plan = None
    for event in events:
        if event.startswith('chat-answer:'):
            if not plan:
                raise ValueError('Missing chat plan')
            plan['prompt'] = event.removeprefix('chat-answer:')
            continue
        key = event.removeprefix('checkpoint:')
        if key not in records:
            raise ValueError('Missing receipt. Verify actual results.')
        item = json.loads(records.pop(key))
        if plan is None:
            if key != PREFIX+'plan':
                raise ValueError('Missing chat plan')
            goals = item['goals']
            scope = fingerprint([row['id'], row['title'], row['depends_on'], item['prompt_sha256'], goals])
            plan = dict(goals=goals, saved=[], pending=None, scope=scope, prompt=item['prompt_sha256'])
        else:
            number = len(plan['saved']) + 1
            if number > len(plan['goals']) or item['prompt_sha256'] != plan['prompt']:
                raise ValueError('Invalid chat checkpoint')
            if key == PREFIX+'before:'+str(number) and not plan['pending']:
                plan['pending'] = item['note']
            elif key == PREFIX+'step:'+str(number) and item['note'].strip():
                plan['saved'].append(item['note'])
                plan['pending'] = None
            else:
                raise ValueError('Check missing or reordered receipts before continuing')
        if item['input_sha256'] != plan['scope']:
            raise ValueError('Chat plan changed')
    if records:
        raise ValueError('Receipt history changed')
    if plan and plan['prompt'] != recovery.digest(row['prompt'].encode()):
        raise ValueError('Task changed. Review prior results before continuing.')
    return plan


def write(db, row, scope, key, stage, note, now, record, **extra):
    payload = dict(stage=stage, note=note, artifacts=[], side_effects='none',
                   input_sha256=scope, prompt_sha256=recovery.digest(row['prompt'].encode()), **extra)
    db.execute(recovery.SCHEMA)
    db.execute('INSERT INTO checkpoints(task_id,checkpoint_key,payload,created) VALUES(?,?,?,?)',
               (row['id'], PREFIX+key, recovery.pack(payload), now()))
    record(db, row['id'], 'checkpoint:'+PREFIX+key)


def answered(db, row, prompt, record):
    """Bind the new context without obscuring an unresolved side effect."""
    if read(db, row):
        record(db, row['id'], 'chat-answer:'+recovery.digest(prompt.encode()))


def require_complete(db, row):
    plan = read(db, row)
    if plan and db.execute("SELECT 1 FROM settings WHERE key IN ('paused','drain_only') AND value='true'").fetchone():
        raise ValueError('Queue paused or draining')
    if plan and (plan['pending'] or len(plan['saved']) != len(plan['goals'])):
        raise ValueError('Check every planned step before completing the task')


def view(row, plan):
    index = len(plan['saved'])
    goal = plan['goals'][index] if index < len(plan['goals']) else None
    token = fingerprint([row['lease'], plan['scope'], plan['prompt'], index, plan['pending']]) if goal else None
    return dict(action='verify' if plan['pending'] else ('continue' if goal else 'final_check'),
                saved=plan['saved'], next_goal=goal, verify_first=plan['pending'], token=token)


def progress(q, tid, lease, *, goals=None, token=None, evidence=None, before=None):
    """Initialize or resume, mark an irreversible operation, or save one receipt."""
    if evidence is not None and before is not None:
        raise ValueError('Supply either evidence or an operation to check')
    changed = False
    with q.db() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM tasks WHERE id=?', (tid,)).fetchone()
        if not row or row['kind']!='task' or row['status']!='running' or not lease or row['lease']!=lease:
            raise ValueError('Original active task lease required')
        if db.execute("SELECT 1 FROM settings WHERE key IN ('paused','drain_only') AND value='true'").fetchone():
            raise ValueError('Queue paused or draining')
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
            request = db.execute('SELECT metadata FROM runner_requests WHERE task=?',(tid,)).fetchone()
            if request and json.loads(request[0]).get('adapter'):
                raise ValueError('Keep the designated runner')
        intake_review.require_review(db, tid, lease)
        if recovery.unresolved(db, tid):
            raise ValueError('Resolve uncertain effects first')
        plan = read(db, row)
        if goals is not None:
            if not isinstance(goals, list) or not 1 <= len(goals) <= 32:
                raise ValueError('Expected 1 to 32 steps')
            goals = [text(g) for g in goals]
            if len(set(goals)) != len(goals) or sum(map(len,goals)) > 12000:
                raise ValueError('Use distinct, concise goals')
            if plan and goals != plan['goals']:
                raise ValueError('Plan already exists. Check saved work.')
            if not plan:
                scope = fingerprint([tid,row['title'],row['depends_on'],recovery.digest(row['prompt'].encode()),goals])
                write(db,row,scope,'plan','Chat plan','\n'.join(goals),q.now,q.record,goals=goals)
                plan = read(db, row)
                changed = True
        if not plan:
            raise ValueError('Plan the authorized work first')
        if before is not None or evidence is not None:
            current = view(row,plan)
            if not token or token != current['token']:
                raise ValueError('Stale step. Reload progress before acting.')
            n = str(len(plan['saved'])+1)
            if before is not None:
                if plan['pending']:
                    raise ValueError('Verify the original operation first')
                write(db,row,plan['scope'],'before:'+n,'Verify step '+n,text(before),q.now,q.record)
            else:
                note = text(evidence)
                if (note in plan['saved'] or note in plan['goals'] or
                        note.casefold() in ('done','ok','pass','已完成','完成','通过')):
                    raise ValueError('Provide distinct verification evidence')
                write(db,row,plan['scope'],'step:'+n,'Verified '+n+'/'+str(len(plan['goals'])),note,q.now,q.record)
            plan = read(db, row)
            changed = True
        if changed:
            db.execute('UPDATE tasks SET updated=? WHERE id=?',(q.now(),tid))
        result = view(row,plan)
    if changed:
        recovery.refresh(q.recovery_api(),tid)
    return result


if __name__ == '__main__':
    # Use stdin for the active lease, never process arguments or shell expansion.
    import queue_store
    try:
        raw = sys.stdin.buffer.read(100001)
        if len(raw)>100000:raise ValueError('Request too large')
        data = json.loads(raw)
        if not isinstance(data,dict) or set(data)-{'id','lease','goals','token','evidence','before'}:
            raise ValueError('Invalid checkpoint request')
        print(json.dumps(progress(queue_store,data.pop('id'),data.pop('lease'),**data)))
    except (KeyError,TypeError,json.JSONDecodeError,UnicodeDecodeError):
        raise SystemExit('Invalid checkpoint request') from None
    except ValueError as error:
        raise SystemExit('Check the original task and receipt. '+str(error)) from None
