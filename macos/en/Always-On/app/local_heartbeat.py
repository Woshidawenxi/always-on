"""Hourly, read-only desktop inspection. No leases, prompts, network or model."""
import datetime, json, os, sqlite3, tempfile, threading, time
from pathlib import Path
from contextlib import closing

def status(folder, now=None):
    now=time.time() if now is None else now
    try:
        data=json.loads((folder/'status.json').read_bytes())
        at=datetime.datetime.fromisoformat(data['at'])
        if not 0<=now-at.timestamp()<3900:return 'stale'
        return 'error' if data['state']=='error' else at.strftime('%H:%M')
    except (OSError,ValueError,OverflowError,TypeError,KeyError):return 'unknown'

def label(folder,english=False):
    value=status(folder)
    names={'unknown':'待检查','error':'检查异常','stale':'已超时'}
    return ('Local pulse '+value if english else '本地心跳 '+names.get(value,value))

def worker_interrupted(db, data):
    """Read-only hint. Dispatch takes an exclusive lock and rechecks before acting."""
    if not db.execute("""SELECT 1 FROM desktop_attempts a
            JOIN execution_history h ON h.run=a.run AND h.task=a.task
            JOIN tasks t ON a.task=t.id WHERE t.status='running' AND h.ended IS NULL
            AND h.kind='task' AND h.state='running'""").fetchone():
        return False
    try:
        import fcntl
        fd=os.open(data/'desktop-run.lock',os.O_RDONLY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd,fcntl.LOCK_SH | fcntl.LOCK_NB)
            return True
        finally:
            os.close(fd)
    except (ImportError,OSError):
        return False


def inspect(data,folder,now=None):
    now=time.time() if now is None else now
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    at=datetime.datetime.fromtimestamp(now).astimezone().isoformat(timespec='seconds')
    result=dict(at=at,interval_minutes=60,origin='scheduled',state='error')
    try:
        with closing(sqlite3.connect((data/'queue.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as c:
            c.execute('BEGIN')
            mode=dict(c.execute("select key,value from settings where key in ('paused','drain_only')"))
            counts=dict(c.execute('select status,count(*) from tasks group by status'))
            running=counts.get('running',0)
            if c.execute("select 1 from sqlite_master where name='work_phases'").fetchone():
                phases=dict(c.execute('select status,count(*) from work_phases group by status'))
                running+=phases.get('running',0)
            else:
                phases={}
            if c.execute("select 1 from sqlite_master where name='desktop_attempts'").fetchone():
                result['interrupted']=bool(running and worker_interrupted(c,data))
                result['recovery_pending']=c.execute('''select count(*) from desktop_attempts a
                    join tasks t on t.id=a.task where a.stage='review' and t.status='waiting_user' ''').fetchone()[0]
            pending=counts.get('queued',0)
            review=sum(counts.get(k,0) for k in ('needs_review','blocked','held','waiting_quota','waiting_user'))
            queued_phases=phases.get('queued',0)
            review_phases=sum(n for k,n in phases.items() if k not in ('running','queued','implemented','done','cancelled','archived'))
            state=('paused' if mode.get('paused','false')!='false' else
                   'draining' if mode.get('drain_only','false')!='false' else 'busy' if running else
                   'review_required' if review or review_phases else 'queued' if pending or queued_phases else 'idle')
            import portable
            c.row_factory=sqlite3.Row
            action,eligible=portable.inspect_next(c,at,state,counts,queued_phases,review_phases)
            if action=='eligible':state='queued'
            if state=='busy' and result.get('interrupted'):
                state,action='review_required','interrupted'
            result.update(state=state,running=running,queued=pending,review=review,
                          decision=action,eligible=eligible,
                          queued_phases=queued_phases,review_phases=review_phases)
    except (sqlite3.Error,OSError,ValueError,TypeError,KeyError) as error:result['fault']=type(error).__name__
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        body=json.dumps(result).encode()
        f.write(body)
    os.replace(f.name,folder/'status.json')
    with (folder/'ticks.jsonl').open('ab') as f:f.write(body+b'\n')
    return result

def start(data,folder=None,interval=3600,clock=time.time):
    """One inspection at launch. Use wall time for sleep gaps, never replay missed ticks."""
    folder=folder or data/'hourly'
    stop=threading.Event()
    lock=threading.Lock()
    last=None
    delay=interval
    worker=None

    def inspect_once():
        nonlocal delay
        try:
            result=inspect(data,folder)
            delay=60 if result['state']=='error' else interval
        except Exception as exc:
            # Errors must not silently kill later checks or expose file names.
            print('Local inspection failed',type(exc).__name__,flush=True)
            delay=60

    def ensure():
        nonlocal last,worker
        with lock:
            if stop.is_set() or (worker and worker.is_alive()):return
            now=clock()
            if last is not None and 0<=now-last<delay:return
            worker=threading.Thread(target=inspect_once,name='local-inspection',daemon=True)
            worker.start()
            last=now

    def loop():
        while not stop.wait(min(15,interval)):
            ensure()
    ensure()
    timer=threading.Thread(target=loop,name='inspection-clock',daemon=True)
    timer.start()
    def close():
        stop.set()
        timer.join(2)
        with lock:
            if worker:worker.join(4)
    close.ensure=ensure
    return close


def desktop_report(data, now=None):
    """No model, no claims, no check-in side effects. Read a single atomic snapshot."""
    stamp=time.time() if now is None else now
    result=dict(source='desktop', interval_minutes=60, invokes_model=False,
                posts_to_chat=False, freshness='unknown', at=None, state='unknown',
                worker_signal='unknown')
    try:
        age=stamp-(data/'desktop-heartbeat').stat().st_mtime
        result['worker_signal']='recent' if 0<=age<12 else 'stale'
    except OSError:
        pass
    try:
        doc=json.loads((data/'hourly/status.json').read_bytes())
        at=datetime.datetime.fromisoformat(doc['at'])
        if at.tzinfo is None or doc['origin']!='scheduled' or doc['interval_minutes']!=60:
            return result
        state=doc['state']
        if state not in ('busy','queued','paused','draining','review_required','idle','error'):
            return result
        age=stamp-at.timestamp()
        if age<0:return result
        if doc.get('interrupted') is True:result['interrupted']=True
        if type(doc.get('recovery_pending')) is int and doc['recovery_pending']>=0:
            result['recovery_pending']=doc['recovery_pending']
        decision=doc.get('decision')
        if decision in ('paused','draining','busy','interrupted','eligible','no_admission','gated','phase_review','await_answer','blocked','idle'):
            result['decision']=decision
            if type(doc.get('eligible')) is int and doc['eligible']>=0:result['eligible']=doc['eligible']
        result.update(at=at.isoformat(timespec='seconds'),state=state,
                      freshness='stale' if age>=3900 else 'error' if state=='error' else 'fresh')
    except (OSError,ValueError,KeyError,OverflowError,TypeError):
        pass
    return result
