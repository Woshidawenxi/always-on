"""Shared desktop binding and dispatch. Only explicit plugin submissions qualify."""
import hashlib, sqlite3, json, os, sys, threading, time
from pathlib import Path

def configure():
    if sys.platform == 'darwin':
        parent=Path.home()/'Library/Application Support'
    else:
        raise RuntimeError('Desktop requires macOS')
    board=parent/'Always On'/'Desktop'
    board.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.environ.pop('CODEX_QUEUE_CONFIG',None)
    os.environ['ALWAYS_ON_DESKTOP_LOCAL']='1'
    os.environ['ALWAYS_ON_DATA_DIR']=str(board/'data')
    os.environ['ALWAYS_ON_CONFIG']=str(board/'config.local.json')
    return board

def digest(title,prompt,agent):
    return hashlib.sha256(json.dumps([title.strip(),prompt,agent]).encode()).hexdigest()

def outline(steps):
    return '\n'.join(f'{i}. {s}' for i,s in enumerate(steps,1))


def submit(q,agent,job):
    from first_run import TOOLS
    import connect
    if agent not in TOOLS or not connect.find(TOOLS[agent]):
        raise ValueError('CLI unavailable. Offer installation in chat.')
    if not isinstance(job,dict) or set(job)-{'title','prompt','after','id','steps','repo'}:
        raise ValueError('Invalid task')
    if 'steps' in job:
        steps=job['steps']
        if ('prompt' in job or not isinstance(steps,list) or not 1<=len(steps)<=32
                or not all(isinstance(s,str) and s.strip() for s in steps)):
            raise ValueError('Use one prompt or a list of 1–32 independent step prompts')
        prompt=outline(steps)
    else:
        prompt=job['prompt']
    title=job['title']
    if not isinstance(prompt,str) or len(prompt)>12000 or '\0' in prompt:
        raise ValueError('Invalid prompt')
    meta=dict(adapter='desktop',runner=agent,project='',group='',delay=0,
              digest=digest(title,prompt,agent))
    if "steps" in job:meta["steps"]=steps
    if "repo" in job:meta["repo"]=job["repo"]
    return q.add(title,prompt,depends_on=job.get('after'),external_id=job.get('id'),runner_request=meta)

def approved(db):
    from first_run import TOOLS
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
        return {}
    result={}
    for key,title,prompt,raw in db.execute("""SELECT id,title,prompt,metadata FROM tasks JOIN runner_requests
            ON task=id WHERE status='queued' AND kind='task'"""):
        try:m=json.loads(raw)
        except (ValueError,TypeError):continue
        if not isinstance(m,dict) or not isinstance(title,str) or not isinstance(prompt,str):continue
        if m.get('adapter')=='desktop' and m.get('runner') in TOOLS and m.get('digest')==digest(title,prompt,m['runner']):
            result[key]=(title,prompt)
    return result

def run_ready_batch(q, stop, jobs):
    import cli, desktop_resume
    if not jobs or stop.is_set():
        return
    with desktop_resume.awake_batch():
        while jobs and not stop.is_set():
            outcome=cli.run_one('desktop',admitted=jobs)
            if outcome not in ('done','needs_review'):
                return
            with q.db() as db:
                db.execute('BEGIN')
                jobs=local_candidates(db,q.now())
            if jobs and stop.wait(1):
                return


def start(q):
    if (q.DATA/'desktop-dispatch.json').exists():
        raise RuntimeError('Existing dispatch configuration')
    import desktop_resume
    desktop_resume.reconcile(q)
    stop=threading.Event()
    stamp=q.DATA/'desktop-heartbeat'
    def poll():
        while not stop.is_set():
            stop_inspection.ensure()
            stamp.touch()
            stop.wait(3)
    def loop():
        while not stop.wait(1):
            try:
                with q.db() as db:
                    db.execute('BEGIN')
                    jobs=local_candidates(db,q.now())
                    running=db.execute("SELECT 1 FROM tasks WHERE status='running'").fetchone()
                if running:
                    desktop_resume.reconcile(q)
                    continue
                if jobs and not stop.is_set():
                    run_ready_batch(q,stop,jobs)
            except (OSError,sqlite3.Error,ValueError) as exc:
                # Recheck durable state before any new invocation.
                print('Desktop dispatch check failed',type(exc).__name__,flush=True)
                stop.wait(3)
    def guarded():
        try:loop()
        finally:stop.set()
    worker=threading.Thread(target=guarded,name='desktop-queue')
    import local_heartbeat
    stop_inspection=local_heartbeat.start(q.DATA)
    worker.start()
    threading.Thread(target=poll,daemon=True).start()
    def close():
        stop.set()
        stop_inspection()
        worker.join()
        stamp.unlink(missing_ok=True)
    close.alive=worker.is_alive
    return close


def local_candidates(db,stamp):
    """Read current admission + eligibility. The worker must still verify in q.claim."""
    import dispatch_control
    flags=dict(db.execute("SELECT key,value FROM settings WHERE key in ('paused','drain_only')"))
    if any(value!='false' for value in flags.values()):return {}
    if db.execute("SELECT 1 FROM tasks WHERE status='running' UNION ALL SELECT 1 FROM work_phases WHERE status='running' LIMIT 1").fetchone():
        return {}
    jobs=approved(db)
    if not jobs:return {}
    gates=dispatch_control.current(db,stamp)
    return {key:jobs[key] for key in gates['ready'] if key in jobs}


def inspect_next(db,stamp,state,counts,queued_phases,review_phases):
    if state in ('paused','draining','busy'):return state,0
    if counts.get('queued',0):
        tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'work_phases' not in tables or 'runner_requests' not in tables:return 'no_admission',0
        ready=local_candidates(db,stamp)
        if ready:return 'eligible',len(ready)
        if approved(db):return 'gated',0
        return 'no_admission',0
    if queued_phases or review_phases:return 'phase_review',0
    if counts.get('waiting_user',0):return 'await_answer',0
    if any(counts.get(k,0) for k in ('failed','needs_review','held','blocked','waiting_quota')):return 'blocked',0
    return 'idle',0
