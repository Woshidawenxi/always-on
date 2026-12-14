"""Local metadata only. Never call a model, clear holds or acquire speculative leases."""
import hashlib,json,os,time,tempfile
from pathlib import Path
import queue_phases as phases
from queue_recovery import Graph
from queue_profile import SITE

def bindings(data):
    path=Path(data)/'project-bindings.json'
    if not path.is_file():return {}
    entries=json.loads(path.read_bytes())
    if not isinstance(entries,dict):raise ValueError('Invalid project bindings')
    return entries

def import_range(items,rule):
    if not isinstance(rule,dict):raise ValueError('Invalid import rule')
    first,last=rule.get('first'),rule.get('last')
    if type(first)!=int or type(last)!=int or not 1<=first<=last<=len(items):
        raise ValueError('Invalid approved range')
    approved=items[first-1:last]
    if hashlib.sha256(json.dumps(approved,ensure_ascii=False).encode()).hexdigest()!=rule.get('signature'):
        raise ValueError('清单内容或顺序变化，请复核导入范围')
    return range(first,last+1)

def sync(q,groups):
    added=[]
    with q.db() as c:
        c.execute('BEGIN IMMEDIATE')
        if any(dict(c.execute('SELECT key,value FROM settings')).get(k)=='true' for k in ('paused','drain_only')):
            return []
        rules=bindings(q.DATA).get('development_imports',{})
        if not isinstance(rules,dict):raise ValueError('Invalid import rules')
        for key,project,_,items in groups:
            if key not in rules:continue
            if not isinstance(key,str) or not key or not all(c.isalnum() or c in "_-" for c in key):raise ValueError("Invalid group name")
            approved=import_range(items,rules[key])
            prev=None
            for i in approved:
                title,state,scope=items[i-1]
                tid=f'dev-{key}-{i}'
                if state!='待开发':break
                old=c.execute('SELECT title,prompt,depends_on FROM tasks WHERE id=?',(tid,)).fetchone()
                spec=(f'{key}-{i} · {title}',project+' · '+scope,json.dumps([prev] if prev else []))
                if old:
                    if tuple(old)!=spec:raise ValueError('开发条目已变更，需复核 '+tid)
                else:
                    ts=q.now()
                    c.execute("""INSERT INTO tasks(id,title,prompt,depends_on,status,source_rank,position,created,updated,result,kind)
                    SELECT ?,?,?,?,'queued',3,coalesce(max(position),0)+1,?,?,'','task' FROM tasks""",(tid,*spec,ts,ts))
                    q.record(c,tid,'development_list_import');added.append(tid)
                prev=tid
    if added:
        for row in q.snapshot()['tasks']:
            if row['id'] in added:q.md(row)
    return added

def analyze(s,now,old=None):
    tasks={t['id']:t for t in s['tasks']}
    rows=sorted(tasks.values(),key=lambda t:(t.get('source_rank',2),t.get('position',0),t['id']))+sorted(s['phases'],key=lambda p:(p.get('updated',''),p['id']))
    active=any(t['status']=='running' and t.get('executor','codex')=='codex' for t in rows)
    stop=s['paused'] or s.get('drain_only')
    reserved=set(s.get('reserved_task_ids',[]))
    reserved.update(p['task_id'] for p in s['phases'] if p['status']=='running')
    blocks={};cancel={};ready=[];dev=[]
    graph=Graph(s['tasks'],s['phases'])
    scopes={p['id']:set(p.get('scope',[]))|{p['task_id']} for p in s['phases']}
    for p in s['phases']:
        if p['status']=='running':reserved.update(scopes[p['id']])
    for t in rows:
        key=t['id'];state=t['status']
        if state in ('done','planned','cancelled','implemented','archived','running'):continue
        reasons=[] if state in ('queued','waiting_quota') else [state]
        if 'task_id' not in t:
            reasons.extend('phase:'+p['id'] for p in s['phases'] if key in scopes[p['id']] and p['status'] in ('queued','failed','needs_review'))
        if state=='waiting_quota' and not t.get('not_before'):reasons.append('quota_deadline_missing')
        if t.get('uncertain_effects'):reasons.append('uncertain')
        if not phases.due(t.get('not_before'),now):reasons.append('until:'+t['not_before'])
        if t.get('task_id',key) in reserved:reasons.append('reserved')
        if 'task_id' in t:
            for parent_id in scopes[key]:
                parent=tasks.get(parent_id,{})
                if parent_id in reserved:reasons.append('reserved')
                if parent.get('status')!='queued' or parent.get('uncertain_effects') or not phases.due(parent.get('not_before'),now):reasons.append('parent:'+parent_id)
        reasons.extend(graph.inspect(t))
        if 'task_id' in t and not reasons and t['executor']!='codex':
            reasons.append('provider_probe')
        if reasons:
            blocks[key]=sorted(set(reasons))
            if any(x.startswith('cancelled:') for x in reasons):cancel[key]=blocks[key]
        elif not stop and not active:
            (dev if 'task_id' in t else ready).append(key)
    waiting={k for k in blocks if tasks.get(k,{}).get('status')=='queued'}
    groups=dict(queued=sum(t['status']=='queued' for t in tasks.values()),cancelled_queued=sorted(waiting.intersection(cancel)),
        held_queued=sorted(k for k in waiting if k not in cancel and any(v.startswith('held:') for v in blocks[k])),
        independent_phases=dev)
    idle=bool(blocks or ready or dev) and not active and not stop
    sig=hashlib.sha256(json.dumps([blocks,ready,dev],sort_keys=True).encode()).hexdigest()
    old=old or {}
    count=(old.get('idle',0)+1 if sig==old.get('signature') else 1) if idle else 0
    return dict(summary=groups,idle=count,signature=sig,ready=ready,development=dev,blocked=blocks,cancel_review=cancel,
        notice=('有可领取任务，检查领取回执' if ready or dev else '无可领取任务，请核对阻塞与审核项') if count>=2 else '',
        new_notice=count==2,at=now)

def current(c,at):
    """Revalidate on the writer's transaction, including scopes and clock gates."""
    from queue_recovery import unresolved
    tasks=[dict(x) for x in c.execute("select id,position,source_rank,status,depends_on,not_before,updated from tasks")]
    for t in tasks:
        if t['status'] in ('queued','waiting_quota'):t['uncertain_effects']=unresolved(c,t['id'])
    ps=[dict(x) for x in c.execute("select id,task_id,status,executor,depends_on,updated from work_phases")]
    for p in ps:
        p['scope']=[x[0] for x in c.execute('select task_id from phase_task_scope where phase_id=?',(p['id'],))]
    flags=dict(c.execute('select key,value from settings'))
    return analyze(dict(tasks=tasks,phases=ps,paused=flags.get('paused')=='true',
        drain_only=flags.get('drain_only')=='true'),at)

def valid_delivery(c,key,target,at):
    gates=current(c,at)
    phase=key.startswith('phase:')
    if (gates['ready'] or gates['development'])[:1]!=[target] or phase!=bool(not gates['ready']):return False
    table='work_phases' if phase else 'tasks'
    version=c.execute('select updated from '+table+' where id=?',(target,)).fetchone()
    return bool(version and key==('phase:' if phase else 'ready:')+target+':'+version[0])

def tick(q):
    path=q.DATA/'dispatch-health.json'
    old=json.loads(path.read_bytes()) if path.exists() else {}
    try:
        path_list=q.ROOT/'development-list.json'
        if path_list.is_file():sync(q,json.loads(path_list.read_text('utf-8-sig')))
    except (OSError,ValueError,TypeError) as exc:err=str(exc)[:150]
    else:err=''
    state=q.snapshot()
    result=analyze(state,q.now(),old)
    if result['signature']!=old.get('signature'):
        for t in state['tasks']:
            if t['id'] in result['blocked'] or t['id'] in old.get('blocked',{}):q.md(t)
    result['import_error']=err
    if result['new_notice'] or err and err!=old.get('import_error'):
        with q.db() as c:q.record(c,None,'dispatch_diagnostic:'+result['signature']+':'+(err or result['notice']))
    with tempfile.NamedTemporaryFile(dir=q.DATA,delete=False) as f:
        f.write(json.dumps(result,ensure_ascii=False).encode())
    os.replace(f.name,path)
    return result

def publish(root,state,health,at):
    if not root:return
    folder=Path(root)/'state'
    plan=folder/'product-plan-v1.json'
    path=folder/'current-development.json'
    if not path.exists() or not plan.exists():return
    catalog=json.loads(plan.read_bytes())
    ids=catalog['task_ids']
    by_id={t['id']:t for t in state['tasks']}
    if catalog['parent_id'] not in by_id or not set(ids.values())<=by_id.keys():return
    original=path.read_bytes()
    data=json.loads(original)
    if data['parent_id']!=catalog['parent_id']:raise ValueError('Development parent changed')
    code={v:k for k,v in ids.items()}
    stages=[p for p in state['phases'] if p['task_id'] in code]
    def tasks(status):return [k for k,v in ids.items() if by_id[v]['status']==status]
    def phases(status):return [p['id'] for p in stages if p['status']==status]
    def reason(r):
        tag,sep,target=r.partition(':')
        return tag+sep+code.get(target,target)
    done=tasks('done')
    projection=dict(completed=done,total=len(ids),remaining=len(ids)-len(done),
        paused=state['paused'],drain_only=state.get('drain_only',False),
        waiting_quota=tasks('waiting_quota'),running=tasks('running'),held=tasks('held'),
        needs_review=tasks('needs_review'),cancelled=tasks('cancelled'),
        next_ready=[code[k] for k in health['ready'] if k in code],
        development_ready=[p['id'] for p in stages if p['id'] in health['development']],
        development_running=phases('running'),development_implemented=phases('implemented'),
        development_review=phases('needs_review'),
        blocked={code[k]:[reason(r) for r in v] for k,v in health['blocked'].items() if k in code},
        queue_source='queue.sqlite3 · tasks + work_phases',queue_signature=health['signature'])
    # Move old point-in-time worker details out of the live scheduling fields.
    import re
    previous={k:data.pop(k) for k in list(data) if k==SITE.get('probe_key','next_provider_probe') or re.fullmatch(r'M\d+_(?:runner_(?:pid|state)|batches_.+)',k)}
    if previous:
        archive=data.setdefault('legacy_worker_snapshot',dict(at=data['updated_at']))
        for k,v in previous.items():
            if k in archive and archive[k]!=v:
                archive.setdefault('revisions',[]).append(dict(at=data['updated_at'],field=k,value=v))
            else:archive[k]=v
    if not previous and all(data.get(k)==v for k,v in projection.items()):return
    data.update(projection,updated_at=at)
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
        f.write(json.dumps(data,ensure_ascii=False,indent=2).encode())
        f.flush()
        os.fsync(f.fileno())
    try:
        if path.read_bytes()!=original:raise RuntimeError('Concurrent development update; retry next tick')
        os.replace(f.name,path)
    finally:
        Path(f.name).unlink(missing_ok=True)


if __name__=='__main__':
    import queue_store as q
    print(json.dumps(tick(q),ensure_ascii=False))
