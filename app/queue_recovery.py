"""Durable, explicit recovery operations. No automatic stale-lease expiry."""
import hashlib,json
from pathlib import Path

SCHEMA='''CREATE TABLE IF NOT EXISTS checkpoints(id INTEGER PRIMARY KEY,task_id TEXT NOT NULL,checkpoint_key TEXT NOT NULL,payload TEXT NOT NULL,created TEXT NOT NULL,UNIQUE(task_id,checkpoint_key))'''
def digest(data):return hashlib.sha256(data).hexdigest()
def pack(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def artifact(path):
 p=Path(path).resolve()
 if not p.is_file():raise ValueError('Checkpoint artifact is not a local file')
 raw=p.read_bytes();return {'path':str(p),'bytes':len(raw),'sha256':digest(raw)}
def refresh(q,tid):q.md(next(t for t in q.snapshot()['tasks'] if t['id']==tid))

def unresolved(c,tid):
 if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='checkpoints'").fetchone():return False
 cp=c.execute('SELECT payload,created FROM checkpoints WHERE task_id=? ORDER BY id DESC LIMIT 1',(tid,)).fetchone()
 if not cp or json.loads(cp['payload'])['side_effects']!='uncertain':return False
 return not c.execute("SELECT 1 FROM events WHERE task=? AND event LIKE 'recovery_verified:%' AND at>?",(tid,cp['created'])).fetchone()

def admit(c,row,record,now):
 if unresolved(c,row['id']):
  c.execute("UPDATE tasks SET status='needs_review',updated=?,result=result||? WHERE id=?",(now(),'\nCheckpoint has unresolved side effects; review before retry.',row['id']))
  record(c,row['id'],'blocked_uncertain_effects');return False
 return True

# Read the same dependency graph for recovery, scheduling and atomic claims.
def deps(row):
    try:
        value=json.loads(row.get('depends_on','[]'))
        if isinstance(value,list) and all(isinstance(x,str) and x.strip() for x in value):
            return value
    except (ValueError,TypeError):
        pass
    return ['']  # invalid metadata fails closed for this item only

class Graph:
    def __init__(self,tasks,phases):
        self.tasks={r['id']:dict(r) for r in tasks}
        self.phases={r['id']:dict(r) for r in phases}
    @classmethod
    def read(cls,c):
        return cls(c.execute('SELECT id,status,depends_on FROM tasks'),
                   c.execute('SELECT id,status,depends_on,task_id FROM work_phases'))
    def status(self,key,phase=False):
        if phase and key.startswith('phase:'):
            row=self.phases.get(key[6:])
            return (row or {}).get('status','missing'),row,'implemented'
        row=self.tasks.get(key)
        return (row or {}).get('status','missing'),row,'done'
    def ready(self,row):
        row=dict(row)
        for key in deps(row):
            state,_,required=self.status(key,'task_id' in row)
            if state!=required:return False
        return True
    def inspect(self,row):
        row=dict(row)
        isphase='task_id' in row
        # Traverse unfinished edges only. Memoization bounds shared DAGs.
        cached={}; visiting=set()
        def visit(key,phase):
            state,target,required=self.status(key,phase)
            node=(required,key)
            if not key:return {'invalid_dependency'}
            if state==required:return set()
            if node in visiting:return {'cycle:'+key}
            if node in cached:return cached[node]
            if target is None:return {'missing:'+key}
            visiting.add(node)
            reasons=set() if state=='queued' else {state+':'+key}
            if state not in ('cancelled','archived'):
                for dep in deps(target):reasons.update(visit(dep,'task_id' in target))
            visiting.remove(node)
            cached[node]=reasons or {'pending:'+key}
            return cached[node]
        visiting.add(('implemented','phase:'+row['id']) if isphase else ('done',row['id']))
        reasons=set()
        for dep in deps(row):reasons.update(visit(dep,isphase))
        return sorted(reasons)
    def annotate(self,row):
        phase='task_id' in row
        row.update(blocked_by=[],blocking_ancestors=[],dependency_reasons=[])
        if row['status'] in ('done','implemented','archived','cancelled','planned'):return
        for dep in deps(row):
            state,_,required=self.status(dep,phase)
            if state!=required:row['blocked_by'].append(dict(id=dep,status=state))
        if row['blocked_by']:
            row['dependency_reasons']=self.inspect(row)
            for cause in row['dependency_reasons']:
                status,_,key=cause.partition(':')
                if status not in ('pending','running','waiting_quota'):
                    row['blocking_ancestors'].append(dict(id=key,status=status))

def install(c):
    # Live SQL projections for read-only tools and old clients. UNION terminates cycles.
    c.execute("""CREATE VIEW IF NOT EXISTS dependency_edges_v1 AS
      SELECT t.id owner, d.value prerequisite, p.status state FROM tasks t
      JOIN json_each(CASE WHEN json_valid(t.depends_on) THEN t.depends_on ELSE '[null]' END) d
      LEFT JOIN tasks p ON p.id=d.value
      WHERE t.status NOT IN ('done','planned','cancelled','archived')""")
    c.execute("""CREATE VIEW IF NOT EXISTS dependency_cancel_review AS
      WITH RECURSIVE impacted(task_id,cancelled_id) AS (
        SELECT owner, prerequisite FROM dependency_edges_v1 WHERE state='cancelled'
        UNION SELECT e.owner,i.cancelled_id FROM dependency_edges_v1 e
        JOIN impacted i ON i.task_id=e.prerequisite)
      SELECT task_id,cancelled_id,EXISTS(SELECT 1 FROM dependency_edges_v1 e
        WHERE e.owner=task_id AND e.prerequisite=cancelled_id) AS direct FROM impacted""")
    for operation,when in [('INSERT','1'),('UPDATE',"OLD.status!='running'")]:
        c.execute(f"""CREATE TRIGGER IF NOT EXISTS phase_parent_guard_{operation}
          BEFORE {operation} ON work_phases WHEN NEW.status='running' AND ({when}) AND
          (NOT EXISTS(SELECT 1 FROM tasks WHERE id=NEW.task_id AND status='queued')
           OR EXISTS(SELECT 1 FROM phase_task_scope s WHERE s.phase_id=NEW.id
             AND NOT EXISTS(SELECT 1 FROM tasks WHERE id=s.task_id AND status='queued')))
          BEGIN SELECT RAISE(ABORT,'phase parent not eligible'); END""")
    # Guard other writers even if they missed a refresh between a dispatch and a claim.
    for table,end in [('tasks','done'),('work_phases','implemented')]:
        condition="NOT EXISTS(SELECT 1 FROM tasks WHERE id=d.value AND status='done')"
        if table=='work_phases':
            condition="""CASE WHEN substr(d.value,1,6)='phase:' THEN
              NOT EXISTS(SELECT 1 FROM work_phases WHERE id=substr(d.value,7) AND status='implemented')
              ELSE """+condition+' END'
        for op,when in [('INSERT','1'),('UPDATE','NEW.status IS NOT OLD.status')]:
            c.execute(f"""CREATE TRIGGER IF NOT EXISTS dependency_guard_{table}_{op}
              BEFORE {op} ON {table} WHEN NEW.status IN ('running','{end}') AND ({when})
              AND (json_type(NEW.depends_on) IS NOT 'array' OR EXISTS(
                SELECT 1 FROM json_each(NEW.depends_on) d WHERE d.type!='text' OR trim(d.value)='' OR {condition}))
              BEGIN SELECT RAISE(ABORT,'unmet prerequisite'); END""")

def impacted(c,tid):
    return [dict(id=r[0],direct=bool(r[1])) for r in c.execute(
        'SELECT task_id,direct FROM dependency_cancel_review WHERE cancelled_id=? ORDER BY direct DESC,task_id',(tid,))]

def record_impacts(c,record):
    for child,source,direct in c.execute('SELECT * FROM dependency_cancel_review').fetchall():
        event='dependency_review:'+('direct:' if direct else 'indirect:')+source
        if not c.execute('SELECT 1 FROM events WHERE task=? AND event=?',(child,event)).fetchone():
            record(c,child,event)


def enrich(c,tasks,paused):
 c.execute(SCHEMA);graph=Graph(tasks,[])
 for t in tasks:
  rows=c.execute('SELECT checkpoint_key,payload,created FROM checkpoints WHERE task_id=? ORDER BY id',(t['id'],)).fetchall()
  t['checkpoint_count']=len(rows);t['checkpoint']=dict(rows[-1]) if rows else None
  if t['checkpoint']:t['checkpoint']['payload']=json.loads(t['checkpoint']['payload'])
  t['attempts']=c.execute("SELECT count(*) FROM events WHERE task=? AND event='claimed'",(t['id'],)).fetchone()[0]
  t['execution_state']=t['status'];graph.annotate(t)
  if t['status'] in ('queued','waiting_quota'):
   t['uncertain_effects']=unresolved(c,t['id'])
   if t['blocked_by']:
    t['execution_state']='dependency_blocked' if t['blocking_ancestors'] else 'waiting_dependency'
   elif paused:t['execution_state']='paused'
   elif t['uncertain_effects']:t['execution_state']='needs_review'
 return tasks

def checkpoint(q,tid,lease,value):
 if not isinstance(value,dict) or not str(value.get('stage','')).strip():raise ValueError('A stage is required')
 source_hash=value.get('input_sha256','')
 if len(source_hash)!=64 or any(c not in '0123456789abcdef' for c in source_hash):raise ValueError('Expected lowercase input SHA256')
 effects=value.get('side_effects','none')
 if effects not in ('none','confirmed','uncertain'):raise ValueError('Unknown side-effect state')
 refs=[artifact(p) for p in value.get('artifacts',[])]
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE');c.execute(SCHEMA);row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if not row or row['status']!='running' or row['lease']!=lease:raise ValueError('Invalid running lease')
  payload={'stage':value['stage'],'input_sha256':source_hash,'prompt_sha256':digest(row['prompt'].encode('utf-8')),'artifacts':refs,'side_effects':effects,'note':str(value.get('note',''))}
  data=pack(payload);key=value.get('key') or digest(data.encode())
  prior=c.execute('SELECT payload FROM checkpoints WHERE task_id=? AND checkpoint_key=?',(tid,key)).fetchone()
  if prior and prior['payload']!=data:raise ValueError('Checkpoint key conflict')
  if not prior:
   c.execute('INSERT INTO checkpoints(task_id,checkpoint_key,payload,created) VALUES(?,?,?,?)',(tid,key,data,q.now()));q.record(c,tid,'checkpoint:'+key)
 refresh(q,tid);return {'key':key,'payload':payload,'reused':bool(prior)}

def recover(q,tid,value,lease=None):
 """An executor must actually inspect side effects before calling this operation."""
 if value.get('decision')!='verified_continue' or not str(value.get('reason','')).strip():raise ValueError('Explicit verified_continue decision and reason required')
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE');c.execute(SCHEMA);row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if not row or row['status'] not in ('running','failed','needs_review'):raise ValueError('Only interrupted or reviewed tasks can recover')
  if row['status']=='running' and row['lease']!=lease:raise ValueError('Original running lease required')
  cp=c.execute('SELECT payload FROM checkpoints WHERE task_id=? ORDER BY id DESC LIMIT 1',(tid,)).fetchone()
  if cp:
   cp=json.loads(cp['payload'])
   if cp['input_sha256']!=value.get('input_sha256'):raise ValueError('Input changed; create a new task or checkpoint after review')
   if cp['prompt_sha256']!=digest(row['prompt'].encode('utf-8')):raise ValueError('Prompt changed; recovery requires review as a new version')
   for ref in cp['artifacts']:
    if artifact(ref['path'])!=ref:raise ValueError('Artifact changed since checkpoint')
  elif not value.get('no_checkpoint_reviewed'):raise ValueError('No checkpoint; explicitly confirm prior work was reviewed')
  q.record(c,tid,'recovery_verified:'+pack(value))
  # Retain a live running lease. A failed/reviewed task becomes queued and receives a fresh lease on claim.
  if row['status']!='running':c.execute("UPDATE tasks SET status='queued',lease=NULL,not_before=NULL,updated=?,result=result||? WHERE id=?",(q.now(),'\nRecovery verified: '+value['reason'],tid))
 refresh_related(q,tid);return {'state':'running' if row['status']=='running' else 'queued','checkpoint':cp}

def refresh_related(q,tid):
 rows=q.snapshot()['tasks']
 affected={tid}
 for key in rows:
  if key['id']==tid:affected.update(r['id'] for r in key.get('affected',[]))
 while True:
  children={r['id'] for r in rows if affected.intersection(deps(r))}
  if children<=affected:break
  affected.update(children)
 for r in rows:
  if r['id'] in affected:q.md(r)

def cancel(q,tid,reason,lease=None):
 if not str(reason).strip():raise ValueError('Cancellation reason required')
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if c.execute("SELECT 1 FROM execution_locks WHERE task=? AND kind!='task'",(tid,)).fetchone():raise ValueError('Stop the running implementation phase with its original lease before cancelling its parent')
  if not row or row['status'] in ('done','cancelled','archived'):raise ValueError('Task already terminal or absent')
  if row['status']=='planned':raise ValueError('Cancel specific children; planned parent is a retained requirement')
  if row['status']=='running' and row['lease']!=lease:raise ValueError('Running cancellation requires lease and verified stopped executor')
  c.execute("UPDATE tasks SET status='cancelled',lease=NULL,not_before=NULL,updated=?,result=result||? WHERE id=?",(q.now(),'\nCancelled: '+reason,tid))
  c.execute("UPDATE questions SET status='cancelled',updated=? WHERE task_id=? AND status!='answered'",(q.now(),tid));q.record(c,tid,'cancelled:'+reason)
  affected=impacted(c,tid)
 refresh_related(q,tid);return {'state':'cancelled','affected':affected,'note':'Dependents remain blocked; no automatic skip or retry'}

def repair_markdown(q):
 for row in q.snapshot()['tasks']:q.md(row)
 return {'repaired':len(q.snapshot()['tasks'])}
