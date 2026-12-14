"""Local execution journal. No replayed actions, credentials or private reasoning."""
from contextlib import closing
from contextvars import ContextVar
from pathlib import Path
import datetime, json, re, sqlite3, uuid, hashlib, time

active=ContextVar('journal',default=None)

def clean(s):
    if not isinstance(s,str):
        return s
    s=re.sub(r'(?i)(bearer\s+|(?:api[_-]?key|password|secret|access_token|lease)["\x27 ]*[:=]\s*["\x27]?|--lease\s+)[^\s",\x27}]+',r'\1[redacted]',s)
    return re.sub(r'\b(?:sk-|ghp_|github_pat_)[\w-]{12,}|\b[a-f0-9]{32}\b','[redacted]',s)

def safe(obj):
    if isinstance(obj,dict):
        return {k:safe(v) for k,v in obj.items() if k.lower() not in ('reasoning','encrypted_content','lease','api_key','access_token','authorization','env','headers','hidden_reasoning')}
    if isinstance(obj,list):return [safe(v) for v in obj]
    return clean(obj)

def database(root):
    p=Path(root)
    p.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(p/'executions.sqlite3',timeout=8)
    db.execute('create table if not exists runs(id text primary key, at real, body text)')
    return db

def write(root,row):
    with closing(database(root)) as db,db:
        db.execute('insert or replace into runs values(?,?,?)',(row['id'],row['at'],json.dumps(safe(row),ensure_ascii=False)))

def read(root):
    if not (Path(root)/'executions.sqlite3').exists():return []
    with closing(database(root)) as db:
        return [json.loads(r[0]) for r in db.execute('select body from runs order by at desc')]

def start(root,task,prompt,agent,**meta):
    row=dict(id=str(uuid.uuid4()),at=time.time(),task=str(task),agent=agent,prompt=prompt,
             state='running',events=[],files=[],tools=[],**meta)
    write(root,row)
    return row

def event(row,ev):
    kind=ev.get('type','')
    data=ev.get('item') or {}
    if kind=='turn.completed':
        row['usage']=ev.get('usage')
    if kind in ('error','turn.failed'):
        row['error']=ev.get('message') or ev.get('error')
    if kind not in ('item.started','item.completed','item.updated'):return
    typ=data.get('type')
    if typ not in ('agent_message','command_execution','mcp_tool_call','file_change','web_search','collab_tool_call','todo_list'):return
    if typ=='file_change' and kind=='item.completed':
        row['files'].extend(data.get('changes',[]))
    if typ=='agent_message' and kind=='item.completed':
        row['output']=data.get('text','')
    row['events'].append(dict(kind=kind,at=ev.get('timestamp'),data=safe(data)))

def record_stdout(text):
    context=active.get()
    if not context:return
    root,row=context
    for line in text.splitlines():
        try:ev=json.loads(line)
        except ValueError:continue
        if isinstance(ev,dict):event(row,ev)
    write(root,row)

def finish(root,row,state,result=None,tokens=None,error=None,acceptance=None):
    row.update(state=state,seconds=round(time.time()-row['at'],3),tokens=tokens,acceptance=acceptance)
    if result is not None:row['output']=result
    if error:row['error']=str(error)
    write(root,row)

def preserve(root,row,base,name,why):
    base=Path(base).resolve()
    path=(base/name).resolve(strict=True)
    rel=path.relative_to(base)
    if path.suffix.lower() not in ('.py','.js','.ts','.ps1','.sh','.cjs','.mjs','.sql','.rb','.rs','.go','.html') or any(x.startswith('.') for x in rel.parts):
        raise ValueError('Only project tool source files allowed')
    raw=path.read_bytes()
    src=raw.decode('utf8')
    checked=re.sub(r'lease[=] *[?]', 'parameter',src)
    if clean(checked)!=checked or re.search(r'(?m)^\s*-----BEGIN [^\n]*PRIVATE KEY-----',src) or not why.strip():
        raise ValueError('Review tool content or purpose')
    digest=hashlib.sha256(raw).hexdigest()
    directory=Path(root)/'tools'/digest
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/(path.name+'.txt')
    if not target.exists():target.write_bytes(raw)
    if hashlib.sha256(target.read_bytes()).hexdigest()!=digest:raise ValueError('Corrupt tool copy')
    note=dict(file=rel.as_posix(),purpose=clean(why),sha256=digest,run=row['id'],task=row['task'],project=row.get('project'),state='candidate')
    if note not in row['tools']:row['tools'].append(note)
    write(root,row)
    return note

