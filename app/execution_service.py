"""Loopback-only journal. Imports explicitly configured queue turns, never arbitrary chats."""
import argparse,datetime,hashlib,json,os,re,sqlite3,sys,threading,time,subprocess,shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from contextlib import closing
from queue_config import load
import execution_log as log

BASE=Path(__file__).resolve().parent
CONFIG=load()
DATA=CONFIG['data_dir']
WORK=CONFIG.get('memory_workbench_dir')
ROOT=DATA/'journal'
from queue_profile import UDP
PORT=UDP+3

def stamp(s):
    return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()

def history():
    with closing(sqlite3.connect((DATA/'queue.sqlite3').as_uri()+'?mode=ro',uri=True)) as c:
        c.row_factory=sqlite3.Row
        tasks={t['id']:dict(t) for t in c.execute('select id,title,parent_id,prompt,result,status,updated from tasks')}
        records=[]
        seen=set()
        for r in c.execute("select * from execution_history"):
            t=tasks.get(r['task'],{})
            seen.add(r['task'])
            at=stamp(r['started'])
            records.append(dict(id='local-'+r['run'],task=r['task'],title=t.get('title'),agent=r['agent']+' / '+r['kind'],
             project='本机队列',requirement=r['requirement'],owner=r['owner'],at=at,state=r['state'],prompt=r['input'],
             output=r['output'],acceptance=r['output'],seconds=round(stamp(r['ended'])-at,2) if r['ended'] else None))
        for k,t in tasks.items():
            if k not in seen:
                records.append(dict(id='snapshot-'+k,task=k,title=t['title'],agent='历史快照 · 非调用回放',project='本机队列',
                 requirement=t['parent_id'],at=stamp(t['updated']),state=t['status'],prompt=t['prompt'],output=t['result'],acceptance=t['result'] or None))
    return tasks,records

def register(row,base,name,purpose):
    note=log.preserve(ROOT,row,base,name,purpose)
    if WORK:
        folder=Path(WORK)/'registry'/'agent-tools'/note['sha256']
        folder.mkdir(parents=True,exist_ok=True)
        source=ROOT/'tools'/note['sha256']/(Path(name).name+'.txt')
        target=folder/source.name
        if not target.exists():shutil.copyfile(source,target)
        key=hashlib.sha256(json.dumps(note,sort_keys=True).encode()).hexdigest()
        (folder/(key+'.json')).write_text(json.dumps(dict(note,source_copy=target.name),ensure_ascii=False,indent=2),'utf8')
        index=Path(WORK)/'registry'/'agent-tools'/'工具候选.md'
        entries=['# Agent 自建工具候选','', '脚本独立存档，不自动执行。点击文件名查看本地副本。','']
        for record in sorted(index.parent.glob('*/*.json')):
            info=json.loads(record.read_bytes())
            entries += ['## ['+info['file']+']('+record.parent.name+'/'+info['source_copy']+')','',info['purpose'],'','来源任务 '+info['task']+' · 版本 '+info['sha256'][:12],'']
        index.write_text('\n'.join(entries),'utf8')
    return note

def import_turns(path,task=None,project=None,tail=False):
    """Only task-linked public events. Explicit CLI import may select an entire file."""
    tasks,_=history()
    turn=None
    collected=0
    with Path(path).open('rb') as stream:
        if tail and path.stat().st_size>16000000:
            stream.seek(-16000000,2);stream.readline()
        for line in stream:
            try:a=json.loads(line)
            except ValueError:continue
            p=a.get('payload') or {}
            if not isinstance(p,dict):continue
            k=p.get('type')
            if a['type']=='event_msg' and k=='task_started':
                turn=dict(id='turn-'+p['turn_id'],task=task,at=stamp(a['timestamp']),project=project or '本机队列',
                          state='observed',agent='Codex',events=[],tools=[],files=[],prompt='')
                continue
            if not turn:continue
            if a['type']=='turn_context':
                turn.update(model=p.get('model'),effort=p.get('effort') or p.get('reasoning_effort'))
            elif a['type']=='response_item' and k=='message' and p.get('role')=='user':
                text=''.join(x.get('text','') for x in p.get('content',[]) if x.get('type')=='input_text')
                if text.startswith(('# AGENTS.md','<environment_context>')):continue
                m=re.match(r'^Queue (?:ready:([\w.-]+):|development phase ([\w.-]+) in )',text)
                if m and not task:turn['task']=m[1] or m[2]
                if turn['task']:turn['prompt']+=text+'\n'
            elif not turn['task']:continue
            elif a['type']=='response_item' and k=='message' and p.get('role')=='assistant' and p.get('phase') in ('final_answer','commentary'):
                v=''.join(x.get('text','') for x in p.get('content',[]) if x.get('type')=='output_text')
                turn['events'].append(dict(kind=p['phase'],at=a['timestamp'],data=v))
                if p['phase']=='final_answer':turn['output']=v
            elif a['type']=='response_item' and k in ('function_call','function_call_output','custom_tool_call','custom_tool_call_output'):
                ev={x:p[x] for x in ('name','arguments','input','output','call_id') if x in p}
                turn['events'].append(dict(kind=k,at=a['timestamp'],data=ev))
                if p.get('name')=='apply_patch':
                    turn['files'].extend(re.findall(r'^\*\*\* (?:Add|Update|Delete) File: (.+)$',p.get('input',''),re.M))
            elif a['type']=='token_usage_record':
                turn['events'].append(dict(kind='模型调用 · 用量',at=a['timestamp'],data=dict(response=p.get('response_id'),usage=p.get('usage'))))
                u=p.get('turn_token_usage') or {}
                turn.update(usage=u,tokens=u.get('total_tokens'))
            elif a['type']=='event_msg' and k in ('turn_aborted','task_complete'):
                if turn['task']:
                    if k=='turn_aborted':turn.update(state='review',error=p.get('reason','aborted'))
                    if p.get('last_agent_message'):turn['output']=p['last_agent_message']
                    turn['seconds']=round(stamp(a['timestamp'])-turn['at'],2)
                    t=tasks.get(turn['task'],{})
                    turn.update(title=t.get('title'),requirement=t.get('parent_id'))
                    with closing(log.database(ROOT)) as db:
                        if not db.execute('select 1 from runs where id=?',(turn['id'],)).fetchone():
                            log.write(ROOT,turn);collected+=1
                turn=None
    return collected

def journal():
    tasks,rows=history()
    settled={r['id'][6:]:r['state'] for r in rows if r['id'].startswith('local-')}
    receipts={}
    with closing(sqlite3.connect((DATA/'queue.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='desktop_receipts'").fetchone():
            receipts={(run,step):output for run,step,output in db.execute(
                "SELECT run,step,output FROM desktop_receipts")}
    for row in log.read(ROOT):
        if row.get('desktop_run') and row['state']=='running':
            run=row['desktop_run'].replace('-','')
            key=(run,row['desktop_step'])
            if key in receipts:
                row.update(state='done',output=receipts[key])
            elif settled.get(run,'running')!='running':
                row['state']='review'
        if row['task'] in tasks:row['title']=tasks[row['task']]['title']
        rows.append(row)
    rows.sort(key=lambda x:x['at'],reverse=True)
    return log.safe(rows)

def scan():
    if not WORK:return
    bridge=DATA/'desktop-dispatch.json'
    if bridge.is_file():
        from desktop_dispatch import current_history
        src=current_history(json.loads(bridge.read_bytes()))
        if src.is_file():import_turns(src,tail=True)
        return
    cfg=Path(WORK)/'state/ingestion-config.json'
    for src in json.loads(cfg.read_bytes())['sources']:
        p=Path(src['path'])
        if p.suffix=='.jsonl' and p.is_file():import_turns(p,tail=True)

def follow():
    while True:
        try:scan()
        except Exception as e:(ROOT/'scan-error.txt').write_text(type(e).__name__,'utf8')
        time.sleep(90)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get('Host')!=f'127.0.0.1:{PORT}' or (self.path=='/journal' and self.headers.get('Sec-Fetch-Site')=='cross-site'):
            return self.send_error(403)
        if self.path=='/journal':
            body=json.dumps(journal(),ensure_ascii=False).encode();mime='application/json'
        elif self.path=='/':
            body=(BASE/'records.html').read_bytes();mime='text/html'
        else:return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers();self.wfile.write(body)

def export():
    ROOT.mkdir(exist_ok=True)
    scan()
    rows=journal()
    payload=json.dumps(rows,ensure_ascii=False).replace('<',chr(92)+'u003c').replace(chr(8232),chr(92)+'u2028').replace(chr(8233),chr(92)+'u2029')
    page=(BASE/'records.html').read_text('utf8').replace("await (await fetch('/journal',{cache:'no-store'})).json()",payload)
    page=page.replace('本机私有','本机私有快照 '+datetime.datetime.now().strftime('%m-%d %H:%M')).replace('>刷新</button>','>重读快照</button>')
    out=ROOT/'index.html'
    tmp=ROOT/('index-'+str(os.getpid())+'.tmp')
    tmp.write_text(page,'utf8')
    os.replace(tmp,out)
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['serve','import','tool','exec','scan','export'])
    p.add_argument('--task');p.add_argument('--project');p.add_argument('--file');p.add_argument('--why')
    p.add_argument('--run');p.add_argument('--model');p.add_argument('--effort')
    a=p.parse_args()
    ROOT.mkdir(exist_ok=True)
    if a.command=='serve':
        server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
        threading.Thread(target=follow,daemon=True).start()
        return server.serve_forever()
    if a.command=='scan':return scan()
    if a.command=='export':print(export());return
    if a.command=='tool':
        if a.run:
            row=next(r for r in log.read(ROOT) if r['id']==a.run)
        else:
            if not a.task:p.error('--task or --run required')
            row=dict(id='tool-'+hashlib.sha256((a.task+'|'+str(Path.cwd())).encode()).hexdigest()[:20],
                     task=a.task,at=time.time(),project=a.project,agent='工具归档',state='observed',tools=[],events=[],files=[])
            row=next((r for r in log.read(ROOT) if r['id']==row['id']),row)
        print(register(row,Path.cwd(),a.file,a.why)['sha256']);return
    if not a.task:p.error('--task required')
    if a.command=='import':
        print(import_turns(Path(a.file),a.task,a.project));return
    if a.task in history()[0]:
        p.error('Never redispatch an existing queue task. Import its receipt instead.')
    if a.effort and a.effort not in ('minimal','low','medium','high','xhigh'):p.error('unknown effort')
    text=sys.stdin.read()
    row=log.start(ROOT,a.task,text,'Codex CLI',project=a.project,model=a.model,effort=a.effort)
    cli=[shutil.which('codex') or 'codex','exec','--json']
    if a.model:cli.extend(['--model',a.model])
    if a.effort:
        cli.extend(['-c','model_reasoning_effort="'+a.effort+'"'])
    token=log.active.set((ROOT,row))
    try:
        r=subprocess.run(cli+['-'],input=text,capture_output=True,encoding='utf8',errors='replace')
        log.record_stdout(r.stdout)
        if r.returncode or not row.get('output') or row.get('error'):raise RuntimeError(r.stderr or row.get('error') or 'missing output')
        usage=row.get('usage') or {}
        total=usage['input_tokens']+usage['output_tokens'] if all(k in usage for k in ('input_tokens','output_tokens')) else None
        log.finish(ROOT,row,'observed',tokens=total)
        print(row['output'])
    except Exception as exc:
        log.finish(ROOT,row,'review',error=exc);raise
    finally:log.active.reset(token)

if __name__=='__main__':main()

