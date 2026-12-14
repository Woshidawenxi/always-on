import json,socket,subprocess,time
from pathlib import Path

def gateway_up(bot):
    config=json.loads((bot/'state/openclaw.json').read_bytes())['gateway']
    if config.get('bind')!='loopback':raise ValueError('仅允许本地网关')
    try:
        with socket.create_connection(('127.0.0.1',int(config['port'])),timeout=2):return True
    except OSError:return False

def guard(db):
    db.execute("CREATE TABLE IF NOT EXISTS relay_guard(id integer primary key,check_at real,launch_at real,next_try real,failures integer,last_error text,alert_at real,alert_status text)")
    db.execute("INSERT OR IGNORE INTO relay_guard VALUES(1,0,0,0,0,'',0,'')")
    if 'held_reason' not in {r[1] for r in db.execute('pragma table_info(notices)')}:
        db.execute("alter table notices add column held_reason text not null default ''")
    # Only the exclusive UDP owner enters here. A crashed send is ambiguous.
    db.execute("update notices set state='needs_review',error='进程中断，回执未知' where state='sending'")
    db.execute("update relay_guard set check_at=?",(time.time(),))
    db.commit()

def failure(db,reason,uncertain=False):
    now=time.time()
    count,alert=db.execute("select failures,alert_at from relay_guard").fetchone()
    wait=min(1800,60*2**min(5,count))
    db.execute("update relay_guard set failures=failures+1,last_error=?,next_try=?",(reason[:96],now+wait))
    db.commit()


def ensure_gateway(db,bot):
    now=time.time()
    launch,retry=db.execute("select launch_at,next_try from relay_guard").fetchone()
    if now<retry:return False
    if gateway_up(bot):return True
    if now-launch>=300:
        db.execute("update relay_guard set launch_at=?",(now,))
        db.commit()
        subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','RemoteSigned','-File',str(bot/'WechatBot.ps1'),'gateway'],
                         cwd=bot,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    failure(db,'gateway unavailable')
    return False


import hashlib
def context_version(bot):
    accounts=bot/'state/openclaw-weixin/accounts'
    versions=[]
    for path in accounts.glob('*.context-tokens.json'):
        versions.append((path.name,path.stat().st_mtime_ns))
    return hashlib.sha256(repr(sorted(versions)).encode()).hexdigest()

def init_mail(db):
    db.execute("create table if not exists problem_mail(id text primary key,task text,reason text,state text,message_id text)")

def reconcile_mail(db,queue):
    init_mail(db)
    if not db.execute("select 1 from sqlite_master where name='fallback_batches'").fetchone():return
    for code, in db.execute("select id from fallback_batches where state='queued'").fetchall():
        if any(c.execute("select 1 from problem_mail where id=? and state='sent' and message_id!=''",(code,)).fetchone() for c in (db,queue) if c.execute("select 1 from sqlite_master where name='problem_mail'").fetchone()):
            db.execute("update fallback_batches set state='sent' where id=?",(code,))
    db.commit()

def fallback(db,queue,enabled):
    # Only committed queue transitions can trigger mail. Never re-mail a chat
    # response to a digest, an attachment, or any private conversation content.
    db.execute("create table if not exists fallback_batches(id text primary key,at real,state text)")
    # A failed recovery notice is tied to exactly one context, never replay it later.
    db.execute("update notices set held_reason='恢复探测已失效' where key like 'resume:%' and state='pending' and held_reason=''")
    reconcile_mail(db,queue)
    db.execute("update notices set held_reason='本地保留，未转发正文或附件' where state='pending' and held_reason='' and (key like 'reply:%' or key like 'idle:%' or path!='')")
    db.commit()
    from owner_channels import enabled as shared
    if shared(db):
        # The same reviewed summary feeds all three channels. Never replay blocked pushes.
        db.execute("""update notices set held_reason='微信不可用，保留本机'
                      where state='pending' and held_reason='' and path=''""")
        db.commit()
        return
    if not enabled:return
    now=time.time()
    last=db.execute("select alert_at from relay_guard").fetchone()[0]
    if now-last<900:return
    items=db.execute("select key from notices where state='pending' and held_reason='' and path='' order by rowid").fetchall()
    from owner_updates import group_events
    groups=group_events(db,queue,items)
    if not groups:
        db.commit()
        return
    # This is a local evidence index. The host checks results before composing owner mail.
    batch=groups[:8]
    keys=[k for group in batch for k,_ in group]
    code='QW-'+hashlib.sha256(json.dumps(keys).encode()).hexdigest()[:16]
    reason='\n'.join(group[-1][1] for group in batch)
    # Persist in the existing owner-only mail outbox before marking local rows.
    db.execute("insert or ignore into problem_mail values(?,?,?,'pending',NULL)",(code,'wechat-digest',reason))
    # Same transaction as the digest markers. Never write into the work queue.
    db.execute("insert or ignore into fallback_batches values(?,?,'queued')",(code,now))
    db.executemany("update notices set held_reason=? where key=? and held_reason=''",[('邮件汇总 '+code,key) for key in keys])
    db.execute("update relay_guard set alert_at=?,alert_status='mail_queued'",(now,))
    db.commit()

def owner_version(bot):
    # A changed directory mtime or a second user's message cannot unblock a send.
    folder=bot/'state/openclaw-weixin/accounts'
    try:
        accounts=[]
        for file in folder.glob('*.json'):
            if file.name.endswith('.context-tokens.json'):continue
            user=json.loads(file.read_bytes()).get('userId')
            if user:accounts.append((file,user))
        if len(accounts)!=1:return None
        file,user=accounts[0]
        token=json.loads(file.with_name(file.stem+'.context-tokens.json').read_bytes()).get(user)
        if not isinstance(token,str) or not token.strip():return None
        return 'owner:'+hashlib.sha256(json.dumps([file.stem,user,token]).encode()).hexdigest()
    except (ValueError,OSError,AttributeError):
        return None

def route(db,bot,*,owner_only=False):
    db.execute("create table if not exists channel_block(id integer primary key,version text)")
    block=db.execute("select version from channel_block").fetchone()
    current=context_version(bot)
    if block and owner_only:
        current=owner_version(bot)
        if not block[0].startswith('owner:') and block[0]==context_version(bot) and current:
            # Upgrade a pre-existing block without treating a restart as an incoming message.
            db.execute("update channel_block set version=? where id=1",(current,))
            db.commit()
            block=(current,)
    if block and current and block[0]!=current:
        db.execute("delete from channel_block")
        db.execute("update relay_guard set next_try=0,failures=0")
        db.execute("insert or ignore into notices(key,message,path,digest,state) values(?,?,'','','pending')",
                   ('resume:'+current,'Codex 队列检测到微信会话更新，正在恢复新通知。历史消息保留在本地。'))
        db.commit()
        block=None
    if not ensure_gateway(db,bot) or block:
        return False
    return True

def suspend(db,bot):
    db.execute("create table if not exists channel_block(id integer primary key,version text)")
    db.execute("insert or replace into channel_block values(1,?)",(owner_version(bot) or context_version(bot),))
    db.execute("update relay_guard set last_error='WeChat ret=-2 prepare failed',failures=max(failures,1)")
    db.commit()

