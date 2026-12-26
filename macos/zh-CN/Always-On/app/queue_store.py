"""Local durable queue. No inference, shell execution or network model calls."""
from pathlib import Path
import sqlite3,json,uuid,datetime,argparse,os,tempfile
from contextlib import contextmanager
from queue_config import load
import queue_recovery as recovery
import queue_phases as phases
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];DATA=load()['data_dir'];DATA.mkdir(parents=True,exist_ok=True)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
@contextmanager
def db():
 c=sqlite3.connect(DATA/'queue.sqlite3',timeout=15);c.row_factory=sqlite3.Row
 if os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')=='1':
  c.execute('PRAGMA synchronous=FULL')
  c.execute('PRAGMA fullfsync=ON')
 c.executescript('CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,title TEXT,prompt TEXT,status TEXT,position INTEGER,created TEXT,updated TEXT,lease TEXT,result TEXT,not_before TEXT); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,task TEXT,at TEXT,event TEXT);')
 cols={x[1] for x in c.execute('PRAGMA table_info(tasks)')}
 for col,definition in [('source_rank','INTEGER DEFAULT 2'),('kind',"TEXT DEFAULT 'task'"),('parent_id','TEXT'),('depends_on',"TEXT DEFAULT '[]'")]:
  if col not in cols:c.execute('ALTER TABLE tasks ADD COLUMN '+col+' '+definition)
 c.execute('CREATE TABLE IF NOT EXISTS questions(id TEXT PRIMARY KEY,task_id TEXT,question TEXT,options TEXT,status TEXT,recipient TEXT,thread_id TEXT,message_id TEXT,answer TEXT,created TEXT,updated TEXT)')
 c.execute(phases.SCHEMA)
 # Older desktop servers omit the source field when inserting a direct request.
 c.execute("""CREATE TRIGGER IF NOT EXISTS direct_request_source AFTER INSERT ON tasks
 WHEN NEW.parent_id IS NULL BEGIN UPDATE tasks SET source_rank=0 WHERE id=NEW.id; END""")
 c.execute("""CREATE TRIGGER IF NOT EXISTS rank_legacy_desktop_position AFTER INSERT ON events
 WHEN NEW.event='created' AND (SELECT source_rank FROM tasks WHERE id=NEW.task)=0
 AND EXISTS(SELECT 1 FROM tasks WHERE source_rank>0 AND status IN ('queued','waiting_quota')
 AND position<(SELECT position FROM tasks WHERE id=NEW.task))
 BEGIN
 UPDATE tasks SET position=position+1 WHERE position >=
 (SELECT min(position) FROM tasks WHERE source_rank>0 AND status IN ('queued','waiting_quota'));
 UPDATE tasks SET position=(SELECT min(position)-1 FROM tasks WHERE source_rank>0 AND status IN ('queued','waiting_quota')) WHERE id=NEW.task;
 END""")
 c.execute('CREATE TABLE IF NOT EXISTS phase_task_scope(phase_id TEXT NOT NULL, task_id TEXT NOT NULL, PRIMARY KEY(phase_id,task_id))')
 phases.install_execution_locks(c)
 recovery.install(c)
 c.commit()
 try:
  before=c.total_changes
  with c:
   yield c
   if c.total_changes!=before and os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')!='1':
    recovery.record_impacts(c,record)
    if c.execute("SELECT 1 FROM sqlite_master WHERE name='dispatch_outbox'").fetchone():
     tickets=c.execute("SELECT id FROM dispatch_outbox WHERE state='pending' AND (id LIKE 'phase:%' OR id LIKE 'ready:%')").fetchall()
     if tickets:
      from dispatch_control import current
      blocked=set(current(c,now())['blocked'])
      for ticket, in tickets:
       kind,key,version=ticket.split(':',2)
       table='work_phases' if kind=='phase' else 'tasks'
       if key in blocked or not c.execute("select 1 from "+table+" where id=? and updated=? and status in ('queued','waiting_quota')",(key,version)).fetchone():
        c.execute("UPDATE dispatch_outbox SET state='superseded' WHERE id=? AND state='pending'",(ticket,))
  if c.total_changes!=before and os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')!='1':
   from event_scheduler import notify
   notify()
 finally:c.close()
def snapshot():
 with db() as c:
  c.execute('BEGIN')
  settings=dict(c.execute('SELECT key,value FROM settings'))
  paused=settings.get('paused')=='true'
  drain_only=settings.get('drain_only')=='true'
  tasks=[dict(x) for x in c.execute('SELECT * FROM tasks ORDER BY source_rank,position,id')]
  items=recovery.enrich(c,tasks,paused);phase_rows=phases.list_phases(c)
  graph=recovery.Graph(items,phase_rows)
  for p in phase_rows:
   graph.annotate(p)
   p['scope']=[r[0] for r in c.execute('SELECT task_id FROM phase_task_scope WHERE phase_id=?',(p['id'],))]
  for t in items:
   if t['status']=='cancelled':t['affected']=recovery.impacted(c,t['id'])
   t['implementation_phases']=[p for p in phase_rows if p['task_id']==t['id']]
   if any(p['status']=='running' for p in t['implementation_phases']):t['execution_state']='development_running'
   elif any(p['status']=='implemented' for p in t['implementation_phases']) and t['status']=='queued' and t['execution_state'] in ('queued','waiting_dependency'):t['execution_state']='implemented_waiting_acceptance'
  if os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')=='1':
   import desktop_resume
   desktop_resume.annotate(c,items)
  return {'tasks':items,'phases':phase_rows,'reserved_task_ids':sorted(phases.active_task_ids(c)),'questions':[dict(x) for x in c.execute('SELECT * FROM questions ORDER BY created')],'paused':paused,'drain_only':drain_only}
def record(c,tid,event):
 c.execute('INSERT INTO events(task,at,event) VALUES(?,?,?)',(tid,now(),event))
def md(row):
 p=DATA/'tasks';p.mkdir(exist_ok=True)
 title=''.join(x if x not in '<>:"/\\|?*\r\n' else '_' for x in row['title'])[:70] or '未命名'
 target=p/(row['id']+'.md')
 if target.parent!=p or ':' in row['id']:raise ValueError('Invalid record name')
 content='# '+row['title']+'\n\n状态：'+row['status']+'\n\n## Prompt\n\n'+row['prompt']+'\n\n## 执行记录\n\n'+(row['result'] or '尚未执行')+'\n'
 if row.get('dependency_reasons') or row.get('affected'):
  content+='\n## 依赖核对\n\n'
  for why in row.get('dependency_reasons',[]):
   tag,_,key=why.partition(':')
   content+='- '+dict(held='前置挂起',cancelled='前置已取消，需复核替代或撤销范围',pending='等待前置完成',needs_review='前置待核对').get(tag,tag)+' '+key+'\n'
  for item in row.get('affected',[]):content+='- '+('直接' if item['direct'] else '间接')+'影响 '+item['id']+'\n'
 if row.get('checkpoint'):content+='\n## Checkpoint\n\n```json\n'+json.dumps(row['checkpoint'],ensure_ascii=False,indent=2)+'\n```\n'
 fd,tmp=tempfile.mkstemp(dir=p,suffix='.tmp');os.close(fd)
 try:
  import time
  Path(tmp).write_text(content,encoding='utf-8')
  for n in range(7):
   try:
    os.replace(tmp,target)
    break
   except PermissionError:
    if n==6:raise
    time.sleep(.01*2**n)
 finally:Path(tmp).unlink(missing_ok=True)
def add(title,prompt,kind='task',*,source_rank=0,external_id=None,depends_on=None,not_before=None,runner_request=None):
 import re
 if external_id is not None and (not isinstance(external_id,str) or not re.fullmatch(r'[\w-][\w.-]{0,149}',external_id)):raise ValueError('Invalid external ID')
 if not isinstance(title,str) or not isinstance(prompt,str) or type(source_rank)!=int:raise ValueError('Invalid task')
 deps=[] if depends_on is None else depends_on
 if not isinstance(deps,list) or any(not isinstance(i,str) for i in deps) or len(set(deps))!=len(deps):raise ValueError('Invalid dependencies')
 if not_before is not None:
  from event_scheduler import timestamp
  if not isinstance(not_before,str):raise ValueError('Invalid time')
  timestamp(not_before)
 if not title.strip() or not prompt.strip():raise ValueError('请填写任务名称和Prompt')
 if kind not in ('task','intake'):raise ValueError('未知任务类型')
 tid=external_id or uuid.uuid4().hex[:16]
 if isinstance(runner_request,dict) and 'repo' in runner_request:
  import task_worktree
  if kind!='task' or runner_request.get('adapter') not in ('desktop',):raise ValueError('Unsupported repository task')
  runner_request=dict(runner_request,repo=task_worktree.repository(runner_request['repo']))
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if runner_request is not None:
   c.execute('CREATE TABLE IF NOT EXISTS runner_requests(task TEXT PRIMARY KEY,metadata TEXT NOT NULL)')
   metadata=json.dumps(runner_request,sort_keys=True)
  if external_id:
   prior=c.execute("SELECT title,prompt,kind,depends_on,not_before FROM tasks WHERE id=?",(tid,)).fetchone()
   if prior:
    if tuple(prior)[:3]!=(title.strip(),prompt.strip(),kind) or (depends_on is not None and json.loads(prior[3])!=deps) or (runner_request is None and not_before is not None and prior[4]!=not_before):raise ValueError('External ID conflict; retain input for review')
    if runner_request is not None:
     stored=c.execute('SELECT metadata FROM runner_requests WHERE task=?',(tid,)).fetchone()
     if not stored or stored[0]!=metadata:raise ValueError('Runner request conflict')
    return tid
  if any(not c.execute('SELECT 1 FROM tasks WHERE id=?',(i,)).fetchone() for i in deps):raise ValueError('Unknown dependency')
  next_tier=c.execute('SELECT min(position) FROM tasks WHERE source_rank>? AND status IN (\'queued\',\'waiting_quota\')',(source_rank,)).fetchone()[0]
  pos=c.execute('SELECT coalesce(max(position),0)+1 FROM tasks').fetchone()[0]
  if next_tier is not None:
   pos=next_tier
   c.execute('UPDATE tasks SET position=position+1 WHERE position>=?',(pos,))
  c.execute('INSERT INTO tasks(id,title,prompt,status,position,created,updated,lease,result,not_before,kind) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(tid,title.strip(),prompt,'queued',pos,now(),now(),None,'',not_before,kind));c.execute('UPDATE tasks SET source_rank=?,depends_on=? WHERE id=?',(source_rank,json.dumps(deps),tid));record(c,tid,'created')
  if runner_request is not None:c.execute('INSERT INTO runner_requests VALUES(?,?)',(tid,metadata))
  if isinstance(runner_request,dict) and 'repo' in runner_request:
   task_worktree.pin(c,DATA,tid,runner_request['repo'])
 md(next(x for x in snapshot()['tasks'] if x['id']==tid));return tid
def mutate(action,payload):
 tid=payload.get('id');stamp=now()
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if action in ('edit','archive','hold','resume') and tid in phases.active_task_ids(c):raise ValueError('该任务开发阶段正在执行，请先在聊天中停止，避免覆盖接续状态')
  if action=='pause':c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',('paused','true' if payload['paused'] else 'false'))
  elif action=='edit':
   row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
   if not row or row['status'] in ('running','done','planned','waiting_user','cancelled'):raise ValueError('运行中、已拆分、等待答复或已完成任务不能修改，请复制为新任务')
   if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
    runner=c.execute('SELECT metadata FROM runner_requests WHERE task=?',(tid,)).fetchone()
    if runner and json.loads(runner[0]).get('adapter') in ('codex','external','desktop'):
     raise ValueError('Cancel and resubmit to change a runner task. / 请取消并重新提交执行器任务。')
   if not payload['title'].strip() or not payload['prompt'].strip():raise ValueError('内容不能为空')
   c.execute('UPDATE tasks SET title=?,prompt=?,updated=? WHERE id=?',(payload['title'],payload['prompt'],stamp,tid));record(c,tid,'edited')
  elif action=='reorder':
   row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone();direction=payload['direction'];assert direction in ('up','down')
   if not row:raise ValueError('任务不存在')
   op='<' if direction=='up' else '>';order='DESC' if direction=='up' else 'ASC'
   other=c.execute(f'SELECT * FROM tasks WHERE position {op} ? ORDER BY position {order} LIMIT 1',(row['position'],)).fetchone()
   if other:c.execute('UPDATE tasks SET position=? WHERE id=?',(other['position'],tid));c.execute('UPDATE tasks SET position=? WHERE id=?',(row['position'],other['id']))
  elif action=='reschedule_quota':
   row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
   if not row or row['status']!='waiting_quota' or not payload.get('reason'):raise ValueError('Only a waiting quota task can be explicitly rescheduled')
   datetime.datetime.fromisoformat(payload['not_before'])
   c.execute('UPDATE tasks SET not_before=?,updated=? WHERE id=?',(payload['not_before'],stamp,tid));record(c,tid,'quota_rescheduled:'+payload['reason'])
  elif action in ('archive','hold','resume'):
   row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
   if not row or row['status'] in ('running','waiting_user','planned','cancelled'):raise ValueError('运行中、等待答复或已拆分的任务请在聊天里处理，避免丢失接续关系')
   if row['status'] in ('done','archived') or (action=='hold' and row['status'] in ('failed','needs_review')):raise ValueError('已完成或已归档任务不能重置，待核对任务须走恢复核验')
   if action=='resume' and row['status'] not in ('held','waiting_quota'):raise ValueError('只有暂缓或等待额度的任务可恢复；不确定的任务需先核对结果')
   status={'archive':'archived','hold':'held','resume':'queued'}[action];c.execute('UPDATE tasks SET status=?,updated=?,not_before=NULL WHERE id=?',(status,stamp,tid));record(c,tid,status)
  else:raise ValueError('未知操作')
 for row in snapshot()['tasks']:md(row)
def resume_dispatch():
 """Reopen dependency-ready work without changing task holds or leases."""
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  changed=c.execute("UPDATE settings SET value='false' WHERE key='drain_only' AND value='true'").rowcount
  if changed:
   record(c,None,'dispatch_resumed')
 return bool(changed)

def claim(task_id=None,*,guard=None,on_claim=None):
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  settings=dict(c.execute('SELECT key,value FROM settings'))
  if settings.get('paused')=='true':return {'state':'paused'}
  if settings.get('drain_only')=='true':return {'state':'draining'}
  if c.execute("SELECT 1 FROM tasks WHERE status='running'").fetchone() or c.execute("SELECT 1 FROM work_phases WHERE status='running' AND executor='codex'").fetchone():return {'state':'busy','note':'Codex已有执行中的任务或开发阶段；沿原凭证接续，不重复领取。'}
  stamp=now()
  rows=[r for r in c.execute("SELECT * FROM tasks WHERE status IN ('queued','waiting_quota') ORDER BY source_rank,position,id") if phases.due(r['not_before'],stamp) and (r['status']!='waiting_quota' or r['not_before'] or recovery.unresolved(c,r['id']))]
  graph=recovery.Graph.read(c)
  scoped={r[0] for r in c.execute("select s.task_id from phase_task_scope s join work_phases p on s.phase_id=p.id where p.status in ('queued','failed','needs_review')")}
  active_tasks=scoped|phases.active_task_ids(c)|{r[0] for r in c.execute("SELECT task_id FROM work_phases WHERE status IN ('queued','failed','needs_review')")}
  if task_id:
   target=next((x for x in rows if x['id']==task_id),None)
   if target and any(x['source_rank']<target['source_rank'] and x['id'] not in active_tasks and graph.ready(x) and recovery.admit(c,x,record,now) for x in rows):
    return {'state':'higher_priority_ready'}
  row=next((x for x in rows if (task_id is None or x['id']==task_id) and x['id'] not in active_tasks and graph.ready(x) and recovery.admit(c,x,record,now)),None)
  if not row:return {'state':'empty'}
  if guard is not None and not guard(c,row):return {'state':'changed'}
  token=uuid.uuid4().hex;c.execute("UPDATE tasks SET status='running',lease=?,updated=? WHERE id=?",(token,now(),row['id']));record(c,row['id'],'claimed');out=dict(row);out.update(status='running',lease=token)
  if on_claim:
   try:on_claim(c,row["id"])
   except (KeyError,TypeError,ValueError):
    reason='Check the task and saved receipts before retrying. / 执行信息或回执不一致，请核对。'
    c.execute("UPDATE tasks SET status='needs_review',lease=NULL,updated=?,result=result||? WHERE id=?",(now(),'\n'+reason,row['id']))
    record(c,row['id'],'desktop_checkpoint_conflict')
    return {'state':'needs_review'}
  import intake_review
  context=intake_review.prepare(c,c.execute('SELECT * FROM tasks WHERE id=?',(row['id'],)).fetchone(),token)
  if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dispatch_outbox'").fetchone():
   c.execute("UPDATE dispatch_outbox SET state='execution_started' WHERE id=? AND state IN ('pending','superseded','submitting','transport_review','delivered')",('ready:'+row['id']+':'+row['updated'],))
 out=next(x for x in snapshot()['tasks'] if x['id']==out['id']);md(out);return {'state':'claimed','task':out,**({'intake_review':context} if context else {})}
def intake_context(tid,lease):
 """Recheck candidates in the same execution, including after a queue edit."""
 import intake_review as review
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  task=review.current(c,tid,lease)
  return review.review(c,task) or {'revision':review.digest([tid,task['updated'],'empty']),'candidates':[],'instruction':'候选已移除，按新 revision 提交空 items 后再继续。'}

def relate(tid,lease,decision):
 import intake_review as review
 with db() as c:
  c.execute('BEGIN IMMEDIATE')
  if recovery.unresolved(c,tid):raise ValueError('先核对未决副作用')
  result=review.decide(c,tid,lease,decision,now(),record)
 if result['state']=='held':md(next(x for x in snapshot()['tasks'] if x['id']==tid))
 return result

def finish(tid,lease,status,result,not_before=None):
 if status not in ('done','failed','needs_review','waiting_quota'):raise ValueError('Invalid task state')
 if status=='done' and (not isinstance(result,str) or not result.strip()):raise ValueError('Completion requires a verification result')
 if status=='waiting_quota':
  from event_scheduler import timestamp
  if not isinstance(not_before,str) or timestamp(not_before)<=timestamp(now()):raise ValueError('A future quota probe time with timezone is required')
 with db() as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if not row or row['status']!='running' or row['lease']!=lease:raise ValueError('执行凭证失效，拒绝重复结算')
  if status=='done':
   import intake_review
   intake_review.require_review(c,tid,lease)
   import chat_steps
   chat_steps.require_complete(c,row)
  if status in ('done','waiting_quota') and recovery.unresolved(c,tid):raise ValueError('Resolve uncertain side effects before completion or automatic retry')
  c.execute('UPDATE tasks SET status=?,result=?,not_before=?,lease=NULL,updated=? WHERE id=?',(status,result,not_before,now(),tid));record(c,tid,status)
 recovery.refresh_related(recovery_api(),tid)

def plan(tid,lease,items):
 """Atomically split a claimed intake; keys may depend only on earlier keys."""
 if not isinstance(items,list) or not 1<=len(items)<=50:raise ValueError('拆分需要1至50项任务')
 mapped={};prepared=[]
 for item in items:
  key=item['key'];deps=item.get('depends_on',[])
  if not isinstance(key,str) or not key or key in mapped or not isinstance(deps,list) or any(x not in mapped for x in deps):raise ValueError('任务key重复，或依赖不是前面的任务')
  if not item['title'].strip() or not item['prompt'].strip():raise ValueError('拆分任务内容不能为空')
  child=uuid.uuid4().hex[:16];prepared.append((child,item['title'],item['prompt'],[mapped[x] for x in deps]));mapped[key]=child
 with db() as c:
  c.execute('BEGIN IMMEDIATE');parent=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if not parent or parent['kind']!='intake' or parent['status']!='running' or parent['lease']!=lease:raise ValueError('只有已领取的自然语言需求可以拆分一次')
  import intake_review
  intake_review.require_review(c,tid,lease)
  pos=c.execute('SELECT coalesce(max(position),0) FROM tasks').fetchone()[0]
  for n,(cid,title,prompt,deps) in enumerate(prepared,1):
   c.execute('INSERT INTO tasks(id,title,prompt,status,position,created,updated,result,kind,parent_id,depends_on) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(cid,title,prompt,'queued',pos+n,now(),now(),'','task',tid,json.dumps(deps)));c.execute('UPDATE tasks SET source_rank=? WHERE id=?',(parent['source_rank'],cid));record(c,cid,'split_from:'+tid)
  c.execute("UPDATE tasks SET status='planned',lease=NULL,result=?,updated=? WHERE id=?",('已拆分，尚未全部执行。子任务：'+json.dumps(mapped,ensure_ascii=False),now(),tid));record(c,tid,'planned')
 for row in snapshot()['tasks']:md(row)
 return mapped

def ask(tid,lease,question,options,progress=''):
 if not question.strip() or not isinstance(options,list) or len(options)>5:raise ValueError('问题不能为空，选项不超过5个')
 qid='Q-'+uuid.uuid4().hex[:12]
 with db() as c:
  c.execute('BEGIN IMMEDIATE');row=c.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
  if not row or row['status']!='running' or row['lease']!=lease:raise ValueError('执行凭证失效')
  c.execute('INSERT INTO questions VALUES(?,?,?,?,?,?,?,?,?,?,?)',(qid,tid,question,json.dumps(options,ensure_ascii=False),'pending','me',None,None,'',now(),now()))
  c.execute("UPDATE tasks SET status='waiting_user',lease=NULL,result=?,updated=? WHERE id=?",(row['result']+('\n已有进展：'+progress if progress else '')+'\n等待选择 '+qid+'：'+question,now(),tid));record(c,tid,'question:'+qid)
 md(next(x for x in snapshot()['tasks'] if x['id']==tid));return qid

def question_update(qid,values):
 with db() as c:
  c.execute('BEGIN IMMEDIATE');q=c.execute('SELECT * FROM questions WHERE id=?',(qid,)).fetchone()
  if not q or q['status'] in ('answered','cancelled'):raise ValueError('问题不存在或已经回答')
  status=values['status']
  if status not in ('sending','sent','send_uncertain'):raise ValueError('未知邮件状态')
  if status=='sending' and q['status']!='pending':raise ValueError('问题已处理，拒绝重复发送')
  if q['status']=='sent':raise ValueError('已发送回执不可重写')
  if status=='sent' and (not values.get('thread_id') or not values.get('message_id')):raise ValueError('已发送必须有邮件消息与会话ID')
  c.execute('UPDATE questions SET status=?,recipient=?,thread_id=?,message_id=?,updated=? WHERE id=?',(status,values.get('recipient',q['recipient']),values.get('thread_id',q['thread_id']),values.get('message_id',q['message_id']),now(),qid))

def answer(qid,reply):
 if not reply.strip():raise ValueError('答复不能为空')
 with db() as c:
  c.execute('BEGIN IMMEDIATE');q=c.execute('SELECT * FROM questions WHERE id=?',(qid,)).fetchone()
  if not q or q['status'] in ('answered','cancelled'):raise ValueError('问题不存在或已回答，拒绝重复接续')
  row=c.execute('SELECT * FROM tasks WHERE id=?',(q['task_id'],)).fetchone()
  if row['status']!='waiting_user':raise ValueError('任务不是等待答复状态')
  c.execute("UPDATE questions SET status='answered',answer=?,updated=? WHERE id=?",(reply,now(),qid))
  if qid.startswith('Q-resume-'):
   import desktop_resume
   desktop_resume.answer(recovery_api(),c,row,q,reply)
  else:
   prompt=row['prompt']+'\n\n## 用户对 '+qid+' 的答复\n问题：'+q['question']+'\n答复：'+reply+'\n接续要求：先核对已有产物与执行记录，从未完成处继续，不重复执行已经完成的操作。'
   import chat_steps
   chat_steps.answered(c,row,prompt,record)
   c.execute("UPDATE tasks SET status='queued',prompt=?,updated=? WHERE id=?",(prompt,now(),q['task_id']));record(c,q['task_id'],'answered:'+qid)
 md(next(x for x in snapshot()['tasks'] if x['id']==q['task_id']))
def recovery_api():return SimpleNamespace(db=db,snapshot=snapshot,md=md,now=now,record=record)
def checkpoint(tid,lease,value):return recovery.checkpoint(recovery_api(),tid,lease,value)
def recover(tid,value,lease=None):return recovery.recover(recovery_api(),tid,value,lease)
def cancel(tid,reason,lease=None):return recovery.cancel(recovery_api(),tid,reason,lease)
def repair_markdown():return recovery.repair_markdown(recovery_api())

def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['list','claim','relate','intake-context','add','finish','plan','ask','question-update','answer','checkpoint','recover','cancel','repair-md']);p.add_argument('--file');p.add_argument('--id');p.add_argument('--lease');p.add_argument('--status');p.add_argument('--not-before');a=p.parse_args()
 if a.action=='checkpoint':out=checkpoint(a.id,a.lease,json.loads(Path(a.file).read_text(encoding='utf-8')))
 elif a.action=='recover':out=recover(a.id,json.loads(Path(a.file).read_text(encoding='utf-8')),a.lease)
 elif a.action=='cancel':out=cancel(a.id,Path(a.file).read_text(encoding='utf-8'),a.lease)
 elif a.action=='repair-md':out=repair_markdown()
 elif a.action=='list':out=snapshot()
 elif a.action=='relate':out=relate(a.id,a.lease,json.loads(Path(a.file).read_text(encoding='utf-8')))
 elif a.action=='intake-context':out=intake_context(a.id,a.lease)
 elif a.action=='claim':
  out=claim(a.id)
  if out['state']=='claimed':
   out['progress_in_chat']=('在当前聊天用简短进度消息报告实际动作：领取后说明任务和第一步；'
    '每个有意义的步骤完成时说明做了什么、观察到什么和下一步；'
    '外部 CLI 工作按实际可见事件转述，遇阻或重试时说明原因；最后给出产物和验证结果。'
    '合并重复输出，只展示可公开的操作和结果，省略凭据、私有输入与内部推理。')
 elif a.action=='add':v=json.loads(Path(a.file).read_text(encoding='utf-8'));out={'id':add(v.get('title') or v['prompt'][:40],v['prompt'],v.get('kind','intake'))}
 elif a.action=='plan':out={'children':plan(a.id,a.lease,json.loads(Path(a.file).read_text(encoding='utf-8')))}
 elif a.action=='ask':v=json.loads(Path(a.file).read_text(encoding='utf-8'));out={'question_id':ask(a.id,a.lease,v['question'],v.get('options',[]),v.get('progress',''))}
 elif a.action=='question-update':question_update(a.id,json.loads(Path(a.file).read_text(encoding='utf-8')));out={'ok':True}
 elif a.action=='answer':answer(a.id,Path(a.file).read_text(encoding='utf-8'));out={'ok':True}
 else:finish(a.id,a.lease,a.status,Path(a.file).read_text(encoding='utf-8'),a.not_before);out={'state':a.status}
 print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
