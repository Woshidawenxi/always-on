"""Optional, read-only context for a separately authorized host model turn."""
import collections,datetime,json,sqlite3
from contextlib import closing
from pathlib import Path

def packet(data,policy,thread=None,after=0):
    import dispatch_control as dc
    db=Path(data)/'queue.sqlite3'
    if not db.is_file() or db.is_symlink():raise ValueError('unbound')
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with closing(sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True,timeout=1)) as c:
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA query_only=ON')
        c.execute('BEGIN')
        flags=dict(c.execute("SELECT key,value FROM settings WHERE key IN ('paused','drain_only')"))
        gates=dc.current(c,now)
        busy=bool(c.execute("SELECT 1 FROM tasks WHERE status='running' UNION ALL SELECT 1 FROM work_phases WHERE status='running' LIMIT 1").fetchone())
        paused=flags.get('paused','false')!='false'
        draining=flags.get('drain_only','false')!='false'
        mode='paused' if paused else 'draining' if draining else 'busy' if busy else 'open'
        if thread is None:
            import portable
            permitted=portable.local_candidates(c,now)
            gates['ready']=[k for k in gates['ready'] if k in permitted]
        reasons=collections.Counter()
        changes=[]
        scoped=set()
        event_id=0
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
            rows=c.execute("""SELECT t.id,t.status,r.metadata,min(e.id) AS seq,max(e.id) AS revision
                 FROM tasks t JOIN runner_requests r ON t.id=r.task JOIN events e ON e.task=t.id
                 GROUP BY t.id HAVING min(e.id)>? ORDER BY t.position""",(after,))
            for key,status,raw,num,rev in rows:
                try:meta=json.loads(raw)
                except (ValueError,TypeError):continue
                if thread is not None:
                    if meta!={'adapter':'codex-thread','thread':thread}:continue
                elif not isinstance(meta,dict) or meta.get('adapter')!='desktop':continue
                event_id=max(event_id,rev)
                scoped.add(key)
                if status in ('done','cancelled','archived'):continue
                if status=='waiting_user':reason='await_answer'
                elif status in ('held','waiting_quota','needs_review','failed','blocked','running'):reason=status
                elif status=='queued' and key in gates['ready'] and mode=='open':reason='candidate'
                elif status=='queued':reason='gated' if key in gates['blocked'] else 'deferred'
                else:reason='review'
                reasons[reason]+=1
                changes.append(dict(ref=num,revision=rev,reason=reason))
        phases=[(x[0],x[1],x[2]) for x in c.execute("SELECT id,task_id,status FROM work_phases WHERE status NOT IN ('implemented','cancelled','archived')") if x[1] in scoped]
        for pid,_,s in phases:
            reasons['phase_running' if s=='running' else 'phase_candidate' if mode=='open' and pid in gates['development'] else 'phase_review']+=1
        first=next((k for k in gates['ready'] if k in scoped),None) if mode=='open' else None
        ref=None if first is None else c.execute('SELECT min(id) FROM events WHERE task=?',(first,)).fetchone()[0]
    return dict(mode=mode,read_only=True,counts=dict(reasons),first_candidate_ref=ref,
                latest_event=event_id,items=changes[:16],more=max(0,len(changes)-16),
                rules=policy.read_text('utf-8'))
