"""Shared desktop binding and dispatch. Only explicit plugin submissions qualify."""
import hashlib, sqlite3, json, os, sys, threading, time
from pathlib import Path

def configure():
    if sys.platform == 'darwin':
        parent=Path.home()/'Library/Application Support'
    elif sys.platform == 'win32':
        parent=Path(os.environ['LOCALAPPDATA'])
    else:
        raise RuntimeError('Desktop requires macOS or Windows')
    board=parent/'Always On'/'Desktop'
    board.mkdir(mode=0o700,parents=True,exist_ok=True)
    os.environ.pop('CODEX_QUEUE_CONFIG',None)
    os.environ['ALWAYS_ON_DESKTOP_LOCAL']='1'
    os.environ['ALWAYS_ON_DATA_DIR']=str(board/'data')
    os.environ['ALWAYS_ON_CONFIG']=str(board/'config.local.json')
    return board

def digest(title,prompt,agent):
    return hashlib.sha256(json.dumps([title.strip(),prompt,agent]).encode()).hexdigest()

def submit(q,agent,job):
    from first_run import TOOLS
    import connect
    if agent not in TOOLS or not connect.find(TOOLS[agent]):
        raise ValueError('CLI unavailable. Offer installation in chat.')
    if not isinstance(job,dict) or set(job)-{'title','prompt','after','id'}:
        raise ValueError('Invalid task')
    title,prompt=job['title'],job['prompt']
    if not isinstance(prompt,str) or len(prompt)>12000 or '\0' in prompt:
        raise ValueError('Invalid prompt')
    meta=dict(adapter='desktop',runner=agent,project='',group='',delay=0,
              digest=digest(title,prompt,agent))
    return q.add(title,prompt,depends_on=job.get('after'),external_id=job.get('id'),runner_request=meta)

def approved(db):
    from first_run import TOOLS
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
        return {}
    result={}
    for key,title,prompt,raw in db.execute("""SELECT id,title,prompt,metadata FROM tasks JOIN runner_requests
            ON task=id WHERE status='queued' AND kind='task'"""):
        m=json.loads(raw)
        if m.get('adapter')=='desktop' and m.get('runner') in TOOLS and m.get('digest')==digest(title,prompt,m['runner']):
            result[key]=(title,prompt)
    return result

def start(q):
    import cli
    if (q.DATA/'desktop-dispatch.json').exists():
        raise RuntimeError('Existing dispatch configuration')
    stop=threading.Event()
    stamp=q.DATA/'desktop-heartbeat'
    def poll():
        while not stop.is_set():
            stamp.touch()
            stop.wait(3)
    def loop():
        while not stop.wait(1):
            try:
                with q.db() as db:
                    jobs=approved(db)
                if jobs and not stop.is_set():
                    cli.run_one('desktop',admitted=jobs)
            except sqlite3.OperationalError as exc:
                if getattr(exc,'sqlite_errorcode',None) not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):raise
    def guarded():
        try:loop()
        finally:stop.set()
    worker=threading.Thread(target=guarded,name='desktop-queue')
    worker.start()
    threading.Thread(target=poll,daemon=True).start()
    def close():
        stop.set()
        worker.join()
        stamp.unlink(missing_ok=True)
    close.alive=worker.is_alive
    return close
