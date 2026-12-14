"""Separate implementation readiness from whole-task data acceptance. No inference or auto fallback."""
import json,uuid
from queue_config import load
from queue_profile import EXECUTOR
SCHEMA='''CREATE TABLE IF NOT EXISTS work_phases(id TEXT PRIMARY KEY,task_id TEXT NOT NULL,executor TEXT NOT NULL,work_type TEXT NOT NULL,prompt TEXT NOT NULL,depends_on TEXT NOT NULL,status TEXT NOT NULL,lease TEXT,result TEXT NOT NULL,updated TEXT NOT NULL)'''
from queue_recovery import Graph

def due(value,at):
 # Compare instants. A broken date must not disable unrelated work.
 if not value:return True
 from event_scheduler import timestamp
 try:return timestamp(value)<=timestamp(at)
 except (ValueError,TypeError,AttributeError,OverflowError):return False

def list_phases(c):return [dict(x) for x in c.execute('SELECT * FROM work_phases ORDER BY updated,id')]

def active_task_ids(c):
 return {r[0] for r in c.execute("""SELECT task_id FROM work_phases WHERE status='running'
 UNION SELECT s.task_id FROM phase_task_scope s JOIN work_phases p ON p.id=s.phase_id WHERE p.status='running'""")}

def reserve_related_task(q, phase_id, lease, task_id):
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE')
  if not c.execute("SELECT 1 FROM work_phases WHERE id=? AND lease=? AND status='running'",(phase_id,lease)).fetchone():
   raise ValueError('Original running phase required')
  if not c.execute("SELECT 1 FROM tasks WHERE id=? AND status IN ('queued','waiting_quota')",(task_id,)).fetchone() or task_id in active_task_ids(c):
   raise ValueError('Related task must be available for reservation')
  c.execute('INSERT INTO phase_task_scope VALUES(?,?)',(phase_id,task_id))
  q.record(c,task_id,'reserved_for_phase:'+phase_id)
def add(q,value):
 if value['executor'] not in ('codex',EXECUTOR) or value['work_type'] not in ('development','design','verification','repair','labeling','screening','extraction'):raise ValueError('Unknown executor/work type')
 if value['executor']=='codex' and value['work_type'] in ('labeling','screening','extraction') and not load()['codex_bulk_fallback']:raise ValueError('Codex bulk fallback requires explicit local authorization configuration')
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE');task=c.execute('SELECT * FROM tasks WHERE id=?',(value['task_id'],)).fetchone()
  if not task or task['status'] in ('done','cancelled','archived'):raise ValueError('Task cannot accept an implementation phase')
  existing=c.execute('SELECT * FROM work_phases WHERE id=?',(value['id'],)).fetchone()
  if existing:
   if any(existing[k]!=value[k] for k in ('task_id','executor','work_type','prompt')) or json.loads(existing['depends_on'])!=value.get('depends_on',[]):raise ValueError('Immutable phase ID conflict')
   return dict(existing)
  g=Graph.read(c)
  if not isinstance(value.get('depends_on',[]),list) or value['id'] in g.tasks:raise ValueError('Invalid phase or prerequisites')
  for dep in value.get('depends_on',[]):
   if not isinstance(dep,str) or dep==value['task_id'] or g.status(dep,True)[1] is None:raise ValueError('Unknown or circular development prerequisite')
  c.execute('INSERT INTO work_phases VALUES(?,?,?,?,?,?,?,?,?,?)',(value['id'],value['task_id'],value['executor'],value['work_type'],value['prompt'],json.dumps(value.get('depends_on',[])),'queued',None,'',q.now()));q.record(c,value['task_id'],'implementation_phase_created:'+value['id'])
 return next(x for x in q.snapshot()['phases'] if x['id']==value['id'])
def claim(q,executor='codex',*,phase_id=None,guard=None):
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE')
  settings=dict(c.execute('SELECT key,value FROM settings'))
  if settings.get('paused')=='true':return {'state':'paused'}
  if settings.get('drain_only')=='true':return {'state':'draining'}
  if c.execute("SELECT 1 FROM tasks WHERE status='running'").fetchone() or c.execute("SELECT 1 FROM work_phases WHERE status='running' AND executor=?",(executor,)).fetchone():return {'state':'busy'}
  # Provider availability is probed by its controller, not inferred from elapsed cooldown here.
  if executor!='codex':return {'state':'requires_provider_probe'}
  graph=Graph.read(c)
  rows=c.execute("SELECT * FROM work_phases WHERE executor=? AND status='queued' ORDER BY updated,id",(executor,)).fetchall()
  active_tasks=active_task_ids(c)
  stamp=q.now()
  reserved={r[0] for r in c.execute("SELECT phase_id FROM phase_task_scope s JOIN execution_locks l ON l.task=s.task_id")}
  rows=[r for r in rows if r["id"] not in reserved]
  import queue_recovery as recovery
  eligible={r[0] for r in c.execute("SELECT id,not_before FROM tasks WHERE status='queued'") if due(r[1],stamp) and not recovery.unresolved(c,r[0])}
  row=next((x for x in rows if (phase_id is None or phase_id==x['id']) and x['task_id'] not in active_tasks and x['task_id'] in eligible and graph.ready(x) and all(s[0] in eligible for s in c.execute('SELECT task_id FROM phase_task_scope WHERE phase_id=?',(x['id'],)))),None)
  if not row:return {'state':'empty'}
  if guard is not None and not guard(c,row):return {'state':'changed'}
  lease=uuid.uuid4().hex;c.execute("UPDATE work_phases SET status='running',lease=?,updated=? WHERE id=?",(lease,q.now(),row['id']));q.record(c,row['task_id'],'implementation_phase_claimed:'+row['id']);result=dict(row);result.update(status='running',lease=lease)
  if c.execute("select 1 from sqlite_master where type='table' and name='dispatch_outbox'").fetchone():
   c.execute("update dispatch_outbox set state='execution_started' where id=? and state in ('pending','submitting','delivered','transport_review')",('phase:'+row['id']+':'+row['updated'],))
 return {'state':'claimed','phase':result}
def finish(q,phase_id,lease,result,status='implemented'):
 if status=='implemented' and (not isinstance(result,str) or not result.strip()):raise ValueError('Implementation requires a verification result')
 if status not in ('implemented','needs_review','failed','cancelled'):raise ValueError('Implementation status is not whole-task completion')
 with q.db() as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT * FROM work_phases WHERE id=?',(phase_id,)).fetchone()
  if not row or row['status']!='running' or row['lease']!=lease:raise ValueError('Original live phase lease required')
  c.execute('UPDATE work_phases SET status=?,lease=NULL,result=?,updated=? WHERE id=?',(status,result,q.now(),phase_id));q.record(c,row['task_id'],'implementation_phase_'+status+':'+phase_id)
 # Deliberately never mark the parent task done or remove its data acceptance prerequisites.

def handoff_quota_idle_to_provider(q, phase_id, lease):
 raise ValueError("Running phases cannot be reassigned. Settle the original execution first.")

globals()["handoff_quota_idle_to_"+EXECUTOR]=handoff_quota_idle_to_provider

def install_execution_locks(c):
 if c.execute("select 1 from sqlite_master where name='exclusive_tasks_INSERT'").fetchone():
  if not c.execute("select 1 from sqlite_master where name='dispatch_outbox'").fetchone() or c.execute("select 1 from sqlite_master where name='no_locked_dispatch_UPDATE'").fetchone():return
 # A single database serializes task, phase and secondary-scope acquisitions.
 c.execute("""CREATE VIEW IF NOT EXISTS execution_locks AS
 SELECT id task,id owner,'task' kind FROM tasks WHERE status='running'
 UNION ALL SELECT task_id,id,'phase' FROM work_phases WHERE status='running'
 UNION ALL SELECT s.task_id,s.phase_id,'shared' FROM phase_task_scope s
 JOIN work_phases p ON p.id=s.phase_id WHERE p.status='running'""")
 c.execute("""CREATE TABLE IF NOT EXISTS execution_history(
 run TEXT PRIMARY KEY,task TEXT,owner TEXT,kind TEXT,agent TEXT,requirement TEXT,
 input TEXT,started TEXT,ended TEXT,state TEXT,output TEXT)""")
 for table,kind,tid,agent,parent in [('tasks','task','NEW.id',"'codex'",'NEW.parent_id'),('work_phases','phase','NEW.task_id','NEW.executor','NEW.task_id')]:
  conflict=f"EXISTS(SELECT 1 FROM execution_locks WHERE task={tid})"
  if kind=='phase':
   conflict+=" OR EXISTS(SELECT 1 FROM phase_task_scope s JOIN execution_locks l ON l.task=s.task_id WHERE s.phase_id=NEW.id)"
  for op,cond in [('INSERT','1'),('UPDATE',"OLD.status!='running'")]:
   c.execute(f"""CREATE TRIGGER IF NOT EXISTS exclusive_{table}_{op} BEFORE {op} ON {table}
    WHEN NEW.status='running' AND ({cond}) AND (coalesce(NEW.lease,'')='' OR {conflict})
    BEGIN SELECT RAISE(ABORT,'execution locked'); END""")
   c.execute(f"""CREATE TRIGGER IF NOT EXISTS history_{table}_{op} AFTER {op} ON {table}
    WHEN NEW.status='running' AND ({cond}) BEGIN
    INSERT INTO execution_history VALUES(lower(hex(randomblob(16))),{tid},NEW.id,'{kind}',{agent},{parent},NEW.prompt,NEW.updated,NULL,'running',NULL);
    END""")
  extra=" OR NEW.executor IS NOT OLD.executor OR NEW.task_id IS NOT OLD.task_id" if kind=='phase' else ""
  c.execute(f"""CREATE TRIGGER IF NOT EXISTS owner_{table} BEFORE UPDATE ON {table}
    WHEN OLD.status='running' AND NEW.status='running' AND (NEW.lease IS NOT OLD.lease OR NEW.id!=OLD.id {extra})
    BEGIN SELECT RAISE(ABORT,'cannot transfer execution'); END""")
  c.execute(f"""CREATE TRIGGER IF NOT EXISTS settle_{table} AFTER UPDATE ON {table}
    WHEN OLD.status='running' AND NEW.status!='running' BEGIN
    UPDATE execution_history SET state=NEW.status,output=NEW.result,ended=NEW.updated
    WHERE owner=OLD.id AND kind='{kind}' AND ended IS NULL; END""")
 c.execute("""CREATE TRIGGER IF NOT EXISTS exclusive_related BEFORE INSERT ON phase_task_scope
 WHEN EXISTS(SELECT 1 FROM execution_locks WHERE task=NEW.task_id AND owner!=NEW.phase_id)
 BEGIN SELECT RAISE(ABORT,'related task locked'); END""")
 if c.execute("SELECT 1 FROM sqlite_master WHERE name='dispatch_outbox'").fetchone():
  for action,condition in [('INSERT',"NEW.state='pending'"),('UPDATE',"NEW.state='submitting'")]:
   c.execute(f"""CREATE TRIGGER IF NOT EXISTS no_locked_dispatch_{action} BEFORE {action} ON dispatch_outbox
    WHEN {condition} AND (NEW.id LIKE 'resume:%' OR NEW.id LIKE 'recover:%' OR
      ((NEW.id LIKE 'ready:%' OR NEW.id LIKE 'phase:%') AND
       EXISTS(SELECT 1 FROM execution_locks WHERE task=json_extract(NEW.payload,'$.id') OR owner=json_extract(NEW.payload,'$.id')
        OR task=(SELECT task_id FROM work_phases WHERE id=json_extract(NEW.payload,'$.id')))))
    BEGIN SELECT RAISE(IGNORE); END""")
