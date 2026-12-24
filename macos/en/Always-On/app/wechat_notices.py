"""Private WeChat delivery for committed queue transitions. Local timers never invoke an LLM."""
import argparse, datetime as dt, hashlib, json, os, re, shutil, socket, sqlite3, subprocess, time
from pathlib import Path
from queue_config import load

DATA=load()['data_dir']
from queue_profile import UDP,SITE,WECHAT
BOT=Path(SITE.get("wechat_dir",str(Path(os.environ.get("LOCALAPPDATA",Path.home()))/"CodexWeChatBot")))
STATE=DATA/'wechat-notices.sqlite3'
PORT=UDP+1
ALLOWED={'.md','.png','.jpg','.jpeg','.webp','.html','.htm','.gif','.pdf','.txt','.csv','.xlsx','.docx','.zip','.svg'}
QUOTA='剩余 token：平台未提供余额。'

def quota_summary():
    if not SITE.get("session_usage"):return QUOTA
    sessions=Path.home()/'.codex/sessions'
    try:
        thread=json.loads((DATA/'desktop-dispatch.json').read_bytes()).get('thread','')
        if not re.fullmatch(r'[a-fA-F0-9-]{32,36}',thread):return QUOTA
        source=max(sessions.rglob('*'+thread+'*.jsonl'),key=lambda p:p.stat().st_mtime)
        with source.open('rb') as handle:
            handle.seek(max(0,source.stat().st_size-2500000))
            lines=handle.read().splitlines()
        for line in reversed(lines):
            if b'"rate_limits"' not in line or b'"token_count"' not in line:continue
            try: record=json.loads(line)
            except ValueError:continue
            limits=record.get('payload',{}).get('rate_limits') or {}
            if limits.get('limit_id')!='codex':continue
            stamp=dt.datetime.fromisoformat(record['timestamp']).astimezone()
            parts=[]
            for name in ('primary','secondary'):
                w=limits.get(name) or {}
                if not isinstance(w.get('used_percent'),(float,int)) or not w.get('window_minutes') or (w.get('resets_at') or 0)<=time.time():continue
                hours=w['window_minutes']/60
                label='周' if hours==168 else f'{hours:g}小时'
                parts.append(f'{label}额度余{100-w["used_percent"]:g}%')
            if parts:return 'Codex '+ '、'.join(parts)+stamp.strftime('（%m-%d %H:%M 上报）。剩余 token 数未知。')
    except (OSError,ValueError,TypeError,KeyError):pass
    return QUOTA

def collect(q, db, now):
    cursor=db.execute('select last_id from cursor').fetchone()[0]
    def put(key, message, path='', digest=''):
        db.execute('insert or ignore into notices(key,message,path,digest,state) values(?,?,?,?,?)',
                   (key,message,path,digest,'pending'))
    for eid,tid,event in q.execute('select id,task,event from events where id>? order by id',(cursor,)):
        row=q.execute('select title,result from tasks where id=?',(tid,)).fetchone()
        phase=event.partition(':')[2]
        if row and (event in ('done','claimed','failed','waiting_quota','needs_review') or
                    event.startswith(('implementation_phase_implemented:','implementation_phase_claimed:','implementation_phase_failed:','implementation_phase_needs_review:'))):
            title,result=row
            is_phase=event.startswith('implementation_phase_')
            done=event=='done' or event.startswith('implementation_phase_implemented:')
            status=('阶段已实现，整项待验收' if is_phase and done else '已完成' if done else
                    {'failed':'未完成','waiting_quota':'未完成，等待额度','needs_review':'待复核'}.get(event.removeprefix('implementation_phase_').split(':')[0],'已领取'))
            conclusion=''
            if result and not is_phase and event in ('done','failed','needs_review'):
                for line in result.splitlines():
                    if line.strip() and not any(x in line for x in ('://',':\\',':/','{','交付：','sha256')):
                        conclusion=line.strip()[:90]+'。'
                        break
            if event=='claimed' and q.execute("SELECT 1 FROM dispatch_outbox WHERE id LIKE ? AND state='execution_started' LIMIT 1",('ready:'+tid+':%',)).fetchone():
                status='队列触发后已实际领取'
            put(str(eid),f'{status}：{title}'+(f'（{phase}）' if is_phase else '')+'。'+conclusion+QUOTA)
            paths={}
            if done and not is_phase:
                for (payload,) in q.execute('select payload from checkpoints where task_id=? order by id',(tid,)):
                    for a in json.loads(payload).get('artifacts',[]):paths[a['path']]=a['sha256']
                for path in re.findall(r'交付[：:]\s*([A-Za-z]:[^\r\n]+?\.md)(?=\s|$)',result or ''):paths.setdefault(path,'')
            if done and is_phase:
                record=q.execute('select result from work_phases where id=?',(phase,)).fetchone()
                try: details=json.loads(record[0])
                except (TypeError,ValueError,IndexError):details={}
                if isinstance(details,dict):
                    delivery=details.get('delivery')
                    if isinstance(delivery,str):paths[delivery]=''
                    for artifact in details.get('artifacts') or []:
                        if isinstance(artifact,dict) and isinstance(artifact.get('path'),str):
                            paths[artifact['path']]=artifact.get('sha256') or ''
            for path,digest in paths.items():
                p=Path(path)
                if p.is_absolute() and p.suffix.lower() in ALLOWED:
                    if not digest and p.is_file():digest=hashlib.sha256(p.read_bytes()).hexdigest()
                    put(f'{eid}:{path}',p.name+' · '+QUOTA,path,digest)
        cursor=eid
    db.execute('update cursor set last_id=?',(cursor,))
    # Silence is expected while the queue is idle. Do not send hourly pseudo-tasks.
    db.execute("update notices set state='stale' where key like 'idle:%' and state='pending' and held_reason=''")

def final_reply(item):
    msg=item.get('payload',{})
    if (item.get('type')!='response_item' or msg.get('type')!='message'
            or msg.get('role')!='assistant' or msg.get('phase')!='final_answer'):
        return None
    body=''.join(c.get('text','') for c in msg.get('content',[]) if c.get('type')=='output_text')
    if not body.strip() or re.search(r'<decision>\s*DONT_NOTIFY\s*</decision>',body):
        return None
    return msg.get('id'),body


def reply_history(settings):
    original=Path(settings['history'])
    thread=settings['thread'].lower()
    sessions=Path.home()/'.codex/sessions'
    # Codex keeps the original transcript and appends to a new branch file
    # after continuation. Only the configured thread is eligible.
    return sorted({original,*sessions.glob(f'*/*/*/*-{thread}_*.jsonl')},
                  key=lambda p: p.name)


def collect_replies(db):
    """Mirror only visible, final responses from the configured chat."""
    settings=DATA/'desktop-dispatch.json'
    if not settings.is_file():
        return
    histories=[p for p in reply_history(json.loads(settings.read_text('utf8'))) if p.is_file()]
    db.execute("CREATE TABLE IF NOT EXISTS reply_offsets(source TEXT PRIMARY KEY, offset INTEGER NOT NULL)")
    old=db.execute("SELECT offset, source FROM reply_cursor").fetchone()
    if not db.execute("SELECT 1 FROM reply_offsets").fetchone():
        # Import the existing cursor. On rollout, skip old history; an explicit
        # backfill selects the few recent results that the owner requested.
        db.executemany("INSERT INTO reply_offsets VALUES(?,?)",
                       [(str(p),old[0] if old and old[1]==str(p) else p.stat().st_size) for p in histories])
    for history in histories:
        row=db.execute("SELECT offset FROM reply_offsets WHERE source=?",(str(history),)).fetchone()
        offset=row[0] if row else 0
        end=history.stat().st_size
        if offset==end:
            continue
        with history.open('rb') as stream:
            stream.seek(offset if offset<=end else 0)
            while line:=stream.readline():
                if not line.endswith(b'\n'):
                    offset=stream.tell()-len(line)
                    break
                offset=stream.tell()
                try:
                    reply=final_reply(json.loads(line))
                except ValueError:
                    continue
                if reply:
                    marker,body=reply
                    # A reviewed task summary already has its own WeChat outbox row.
                    from owner_channels import enabled, CODE
                    if enabled(db) and any(db.execute(
                        "SELECT 1 FROM owner_delivery WHERE code=?",(code,)).fetchone()
                        for code in CODE.findall(body)):
                        continue
                    queue_reply(db,'reply:'+(marker or hashlib.sha256(line).hexdigest()),body)
        db.execute("INSERT OR REPLACE INTO reply_offsets VALUES(?,?)",(str(history),offset))


def queue_reply(db,key,body):
    # The gateway CLI receives arguments on Windows. Keep each packet safely below
    # its command-line ceiling even for non-ASCII text. Preserve original whitespace.
    def enqueue(ref,msg,path='',digest=''):
        db.execute("INSERT OR IGNORE INTO notices(key,message,path,digest,state) VALUES(?,?,?,?,'pending')",
                   (ref,msg,path,digest))
    for i,start in enumerate(range(0,len(body),650),1):
        enqueue(f'{key}:text:{i}',body[start:start+650])
    seen=set()
    for path in re.findall(r'\]\(<?((?:[A-Za-z]:[/\\]|/)[^>\n]+?)>?\)',body):
        p=Path(path)
        if not p.exists():
            p=Path(re.sub(r':\d+$','',path))
        if not p.is_absolute() or not p.is_file() or p.suffix.lower() not in ALLOWED:
            continue
        p=p.resolve()
        roots=[Path.home()/'Documents',Path.home()/'.codex/visualizations']
        if p in seen or not any(p.is_relative_to(root) for root in roots):
            continue
        if any(part.lower() in ('raw','nodes','state','.git','.env') for part in p.parts):
            continue
        seen.add(p)
        enqueue(f'{key}:attachment:{len(seen)}',p.name,str(p),hashlib.sha256(p.read_bytes()).hexdigest())


def collect_triggers(q,db):
    for key,note,state,signature in q.execute("SELECT id,note,state,signature FROM progress_watch WHERE state IN ('needs_review','complete','operator_stopped')"):
        db.execute("INSERT OR IGNORE INTO notices(key,message,path,digest,state) VALUES(?,?,'','','pending')",
                   (f'watch:{key}:{state}'+ (':'+signature if state=='operator_stopped' else ''),f'巡检：{key} '+('已完成' if state=='complete' else '待核对')+'。'+note))


def owner_details():
    if not WECHAT:raise ValueError("WeChat is not configured")
    state=BOT/'state'
    accounts=[p for p in (state/'openclaw-weixin/accounts').glob('*.json') if json.loads(p.read_bytes()).get('userId')]
    if len(accounts)!=1:raise ValueError('绑定账号不唯一或尚未绑定')
    account=accounts[0]; target=json.loads(account.read_bytes())['userId']
    env=dict(os.environ,OPENCLAW_STATE_DIR=str(state),OPENCLAW_CONFIG_PATH=str(state/'openclaw.json'))
    node=BOT.parent/'WeChatBotRuntime/node_modules/node/bin/node.exe'
    if not node.is_file():
        node=Path(shutil.which('node') or 'missing-node')
    if not node.is_file() or not (BOT/'app/node_modules/openclaw/openclaw.mjs').is_file():
        raise ValueError('Missing local gateway runtime')
    tokens=account.with_name(account.stem+'.context-tokens.json')
    if not tokens.is_file() or not json.loads(tokens.read_bytes()).get(target):
        raise ValueError('等待机主给机器人发第一条微信消息')
    return state,account,target,env,node

def owner_key():
    _,account,target,_,_=owner_details()
    return hashlib.sha256((account.stem+'|'+target).encode()).hexdigest()

def transmit(key,message,path,*,expected_owner=None):
    state,account,target,env,node=owner_details()
    if expected_owner is not None and hashlib.sha256((account.stem+'|'+target).encode()).hexdigest()!=expected_owner:
        raise ValueError('WeChat binding changed')
    params={'channel':'openclaw-weixin','accountId':account.stem,'to':target,'message':message if key.startswith('reply:') else message.replace(QUOTA,quota_summary()),
            'idempotencyKey':'queue-notice-'+hashlib.sha256(key.encode()).hexdigest()}
    if path:
        source=Path(path).resolve(strict=True)
        folder=state/'media'/'queue-outbox'/hashlib.sha256(key.encode()).hexdigest()[:16]
        folder.mkdir(parents=True,exist_ok=True)
        staged=folder/source.name
        if source!=staged:
            shutil.copyfile(source,staged)
        params['mediaUrl']=str(staged)
    args=[str(node),str(BOT/'app/node_modules/openclaw/openclaw.mjs'),'gateway','call','send','--params',json.dumps(params,ensure_ascii=True),'--json','--timeout','80000']
    run=subprocess.run(args,env=env,capture_output=True,timeout=100)
    out=run.stdout.decode('utf8','replace')
    if run.returncode:
        err=(run.stderr.decode('utf8','replace')+out).lower()
        if 'econnrefused' in err or 'gateway not reachable' in err:
            raise ValueError('gateway refused')
        if 'ret=-2' in err and 'prepare failed' in err:raise ValueError('WeChat ret=-2 prepare failed')
        for reason in ('context token','context_token','gateway closed','not configured','not allowed','ret=','gateway connect','media path'):
            if reason in err:raise ValueError('微信投递失败：'+reason)
        raise RuntimeError('微信 CLI 无确认回执 '+str(run.returncode))
    match=re.search(r'"messageId"\s*:\s*"([^"]+)"',out)
    if not match:
        raise RuntimeError('未取得回执，待人工核对')
    return match[1]

from notice_guard import guard,route,failure,suspend,fallback,reconcile_mail

def tick():
    from contextlib import closing
    with closing(sqlite3.connect((DATA/'queue.sqlite3').resolve().as_uri()+'?mode=ro',uri=True,timeout=.5)) as q,closing(sqlite3.connect(STATE)) as db,db:
        db.executescript("create table if not exists cursor(last_id integer);create table if not exists notices(key text primary key,message text,path text,digest text,state text,error text default '',retry real default 0);")
        db.execute('create table if not exists reply_cursor(offset integer,source text)')
        if 'receipt' not in {r[1] for r in db.execute('pragma table_info(notices)')}:
            db.execute("alter table notices add column receipt text default ''")
        guard(db)
        if WECHAT:collect_replies(db)
        db.commit()
        if not db.execute('select 1 from cursor').fetchone():
            db.execute('insert into cursor values(?)',(q.execute('select coalesce(max(id),0) from events').fetchone()[0],))
        paused=q.execute("select value from settings where key='paused'").fetchone()
        if paused and paused[0]=='true':return
        collect(q,db,time.time())
        collect_triggers(q,db)
        db.commit()
        import owner_channels
        if owner_channels.enabled(db):
            owner_channels.collect(db,q,load().get('memory_workbench_dir'))
        if not WECHAT:return
        if not route(db,BOT,owner_only=True):
            fallback(db,q,load()['email_enabled'])
            return
        reconcile_mail(db,q)
        pending=db.execute("select key,message,path,digest from notices where state='pending' and held_reason='' and retry<=? "
                           "order by case when key like 'sync:%' then -1 when key like 'resume:%' then 0 when key like 'reply:%' then 1 else 2 end,rowid limit 3",(time.time(),)).fetchall()
        for key,msg,path,digest in pending:
            if key.startswith('sync:') and not owner_channels.source(db,q,key[5:]):
                db.execute("update notices set held_reason='任务已变化' where key=?",(key,))
                db.commit()
                continue
            if path and (not Path(path).is_file() or not digest or hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest):
                path='';msg='附件未发送，文件已变更或缺失：'+Path(db.execute('select path from notices where key=?',(key,)).fetchone()[0]).name+'。'+QUOTA
            db.execute("update notices set state='sending' where key=?",(key,));db.commit()
            try:receipt=transmit(key,msg,path)
            except (ValueError,RuntimeError,OSError,subprocess.TimeoutExpired) as ex:
                uncertain=not isinstance(ex,ValueError) or 'gateway closed' in str(ex)
                reason=str(ex)[:90] if isinstance(ex,(ValueError,RuntimeError)) else type(ex).__name__
                db.execute("update notices set state=?,error=? where key=?",('needs_review' if uncertain else 'pending',reason,key))
                if reason=='WeChat ret=-2 prepare failed':suspend(db,BOT)
                else:failure(db,reason,uncertain)
                fallback(db,q,load()['email_enabled'])
                return
            else:
                db.execute("update notices set state='accepted',error='',receipt=? where key=?",(receipt,key))
                db.execute("update relay_guard set failures=0,last_error='',next_try=0")
            db.commit()

def serve(once):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        try:s.bind(('127.0.0.1',PORT))
        except OSError:return
        s.settimeout(10)
        while True:
            try:tick()
            except Exception as exc:
                if once:raise
                try:
                    with sqlite3.connect(STATE) as db:failure(db,type(exc).__name__)
                except Exception:pass
            if once:return
            try:s.recvfrom(64)
            except socket.timeout:pass

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--once',action='store_true');serve(parser.parse_args().once)
