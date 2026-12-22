"""Per-queue setup. No credential storage, historical catch-up or implicit channel tests."""
import imaplib, json, os, re, secrets, shutil, smtplib, sqlite3, ssl, threading, time
from contextlib import closing, contextmanager
from email.message import EmailMessage
from pathlib import Path

TOOLS = {'codex':'codex','claude':'claude','workbuddy':'codebuddy','cursor':'cursor-agent',
         'antigravity':'agy','kimi':'kimi','deepseek':'dsh'}
CHANNELS = ('feishu','gmail','wechat')
GROUPS = {'done':'done','failed':'blocked','needs_review':'blocked','waiting_quota':'blocked',
          'question':'question','claimed':'started'}
DEFAULT = dict(view='new',profile='',mail='',channels=[],events=['question','blocked','done'])
LOCK = threading.Lock()
# Extra PATH entries may be supplied by the packaged desktop launcher.
RUNNER_DIRS = ()


@contextmanager
def store(root):
    file=Path(root)/'setup.sqlite3'
    if file.is_symlink():
        raise ValueError('Unsafe setup file')
    with closing(sqlite3.connect(file, timeout=4)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, revision INTEGER, prefs TEXT, cursor INTEGER)')
        db.execute('CREATE TABLE IF NOT EXISTS tests(channel TEXT PRIMARY KEY, target TEXT, identity TEXT, at INTEGER)')
        db.execute('CREATE TABLE IF NOT EXISTS bindings(channel TEXT PRIMARY KEY, target TEXT, identity TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS deliveries(event INTEGER,channel TEXT,state TEXT,PRIMARY KEY(event,channel))')
        db.execute('BEGIN IMMEDIATE')
        yield db

def read(db):
    row=db.execute('SELECT revision,prefs,cursor FROM config WHERE id=1').fetchone()
    return (row[0],json.loads(row[1]),row[2]) if row else (0,dict(DEFAULT,channels=[],events=list(DEFAULT["events"])),0)

def first(root):
    if not (Path(root)/'setup.sqlite3').exists():
        return True
    try:
        with store(root) as db:
            return not read(db)[0]
    except (sqlite3.Error,OSError,ValueError):
        return False

def events(root,after=None):
    f=Path(root)/'queue.sqlite3'
    if not f.is_file():
        return 0 if after is None else []
    with closing(sqlite3.connect(f.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        if after is None:
            return db.execute('select coalesce(max(id),0) from events').fetchone()[0]
        return db.execute('select id,event from events where id>? order by id limit 100',(after,)).fetchall()

def detected(name):
    import connect
    return bool(connect.find(name,RUNNER_DIRS))

def executable(name):
    return bool(shutil.which(name) or (os.name=='nt' and shutil.which(name+'.cmd')))

def target(name,p):
    if name=='feishu':
        import feishu_binding
        feishu_binding.check_name(p['profile'])
        return p['profile']
    if name=='gmail':
        addr=p['mail']
        if not re.fullmatch(r'[a-zA-Z0-9._+-]{1,64}@gmail\.com',addr):
            raise ValueError('Gmail')
        return addr
    if name=='wechat':
        import wechat_notices as wx
        if not wx.WECHAT:
            raise ValueError('Gateway off')
        return wx.owner_key()
    raise ValueError('Channel')

def ready(name):
    if name=='feishu':
        return bool(executable('lark-cli') or Path(os.getenv('ALWAYS_ON_LARK_CLI','')).is_file())
    if name=='gmail':
        return bool(os.environ.get('ALWAYS_ON_GMAIL_APP_PASSWORD','').strip())
    try:
        return bool(target('wechat',{}))
    except Exception:
        return False

def inspect(root):
    import connect
    with store(root) as db:
        rev,p,_=read(db)
        tests={n:t for n,t in db.execute('SELECT channel,target FROM tests')}
        uncertain=[n for n, in db.execute("SELECT DISTINCT channel FROM deliveries WHERE state!='accepted'")]
    return dict(revision=rev,prefs=p,tools={a:detected(b) for a,b in TOOLS.items()},
                ready={a:ready(a) for a in CHANNELS},tested=tests,uncertain=uncertain,jobs=connect.snapshot(root),oauth=connect.pc.oauth_ready(),
                dependencies={n:bool(connect.find(n)) for n in ('node','npm','lark-cli')})

def gmail(address,body,key,test):
    password=os.getenv('ALWAYS_ON_GMAIL_APP_PASSWORD','').replace(' ','')
    if not password:
        raise ValueError('No app password')
    msg=EmailMessage()
    msg['Subject']='Always On · '+('Test' if test else 'Queue status')
    msg['From']=msg['To']=address
    msg['Message-ID']=f'<ao-{key}@gmail.com>'
    msg.set_content(body)
    context=ssl.create_default_context()
    with smtplib.SMTP_SSL('smtp.gmail.com',465,context=context,timeout=12) as client:
        client.login(address,password)
        if client.send_message(msg):
            raise ValueError('Not accepted')
    if test:
        with imaplib.IMAP4_SSL('imap.gmail.com',993,ssl_context=context,timeout=12) as box:
            box.login(address,password)
            for i in range(4):
                if i: time.sleep(2)
                if box.select('INBOX',readonly=True)[0]=='OK':
                    status,hits=box.search(None,'HEADER','Message-ID',str(msg['Message-ID']))
                    if status=='OK' and hits and hits[0]:
                        return
            raise ValueError('Receipt not verified')

def deliver(name,to,identity,body,test=False):
    key=secrets.token_hex(16)
    if name=='feishu':
        import feishu_binding as fs
        dest=fs.identify(to)
        if identity and dest.fingerprint!=identity:
            raise ValueError('Changed owner')
        fs.deliver(dest,key,body)
        return dest.fingerprint
    if name=='gmail':
        gmail(to,body,key,test)
    elif name=='wechat':
        import wechat_notices as wx
        wx.transmit('reply:setup-'+key,body,'',expected_owner=to)
    else:
        raise ValueError('Channel')
    return to

def clean(data):
    if not isinstance(data,dict) or set(data)!=set(DEFAULT)-{'view'}:
        raise ValueError('Invalid fields')
    for k,n in [('profile',40),('mail',80)]:
        if type(data[k])!=str or len(data[k])>n:
            raise ValueError(k)
    for k,choices in [('channels',CHANNELS),('events',set(GROUPS.values()))]:
        if type(data[k])!=list or len(data[k])!=len(set(data[k])) or not set(data[k])<=set(choices):
            raise ValueError(k)
    return dict(data,view='saved')

def update(root,data):
    action=data['action']
    if action in ('connect','install'):
        import connect
        with store(root) as db:
            if data['revision']!=read(db)[0]:return {'error':'stale'}
        return connect.start(root,data)
    if action not in ('skip','test','save'):
        raise ValueError('Action')
    if action!='skip':
        p=clean(data['prefs'])
    with store(root) as db:
        rev,prior,cursor=read(db)
        if data['revision']!=rev:
            return {'error':'stale'}
        if action=='test':
            name=data['channel']
            to=target(name,p)
            if data.get('confirm') is not True or not ready(name):
                return {'error':'unavailable'}
        else:
            if action=='skip':
                if rev: return {'error':'stale'}
                p=dict(DEFAULT,view='skipped')
            if p['channels'] and not p['events']:
                return {'error':'events'}
            for name in p['channels']:
                if native(root,name,p,db):continue
                to=target(name,p)
                if not ready(name) or not db.execute('SELECT 1 FROM tests WHERE channel=? AND target=?',(name,to)).fetchone():
                    return {'error':'test'}
            if 'feishu' not in p['channels']:p['profile']=''
            if 'gmail' not in p['channels']:p['mail']=''
            # Testing a replacement must never retarget existing deliveries until Save.
            bindings={n:(t,h) for n,t,h in db.execute('SELECT channel,target,identity FROM tests') if n in p['channels']}
            old={n:(t,h) for n,t,h in db.execute('SELECT channel,target,identity FROM bindings')}
            if p!=prior or bindings!=old:
                db.execute('DELETE FROM bindings')
                db.executemany('INSERT INTO bindings VALUES(?,?,?)',[(n,*v) for n,v in bindings.items()])
                db.execute('INSERT OR REPLACE INTO config VALUES(1,?,?,?)',
                           (rev+1,json.dumps(p),events(root)))
            return {'ok':True}
    # Never hold a database transaction while contacting a provider.
    try:
        proof=deliver(name,to,None,'Always On · Test / 本人通道测试。无任务内容，无需回复。',True)
    except Exception:
        return {'error':'receipt'}
    with store(root) as db:
        if rev!=read(db)[0]:return {'error':'stale'}
        db.execute('INSERT OR REPLACE INTO tests VALUES(?,?,?,?)',(name,to,proof,int(time.time())))
    return {'ok':True,'channel':name,'target':to}

def native(root,name,p,db):
    import personal_channels as pc
    if name=='feishu' and p['profile']=='ao-personal':
        import connect
        return bool(db.execute('SELECT 1 FROM tests WHERE channel=? AND target=?',(name,p['profile'])).fetchone()
                    and (connect.find('lark-cli') or ready(name)))
    if name not in ('wechat','gmail'):return False
    to='ilink' if name=='wechat' else 'google-oauth'
    if name=='gmail' and p['mail']!=to:return False
    row=db.execute('SELECT identity FROM tests WHERE channel=? AND target=?',(name,to)).fetchone()
    if not row:return False
    if pc.read(root,name)['identity']!=row[0]:raise ValueError('account')
    return True

def notify(root,name,p,binding,text):
    import personal_channels as pc
    to,proof=binding
    if (name,to) in (('wechat','ilink'),('gmail','google-oauth')):
        a=pc.read(root,name)
        if a['identity']!=proof:raise ValueError('identity')
        if name=='wechat':
            if not pc.send_wx(a,text):raise ValueError('receipt')
        else:pc.google_send(a,text)
    else:
        if name=='feishu' and to=='ao-personal':
            import connect
            connect.lark()
        if target(name,p)!=to:raise ValueError('identity')
        deliver(name,to,proof,text)

def tick(root):
    if not (Path(root)/'setup.sqlite3').is_file():return
    with store(root) as db:
        revision,p,cursor=read(db)
        if not p['channels']:return
    for event,raw in events(root,cursor):
        group=GROUPS.get(raw.split(':',1)[0])
        if group in p['events']:
            for name in p['channels']:
                with store(root) as db:
                    if read(db)[0]!=revision:return
                    if not db.execute("INSERT OR IGNORE INTO deliveries VALUES(?,?,'reserved')",(event,name)).rowcount:continue
                    binding=db.execute('SELECT target,identity FROM bindings WHERE channel=?',(name,)).fetchone()
                state='uncertain'
                try:
                    if binding:
                        label={'done':'完成','blocked':'阻塞或待核对','question':'需要答复','started':'开始执行'}[group]
                        notify(root,name,p,binding,f'Always On · #{event} · {label} / {group}. 请在本机查看。')
                        state='accepted'
                except Exception:
                    pass
                with store(root) as db:
                    db.execute('UPDATE deliveries SET state=? WHERE event=? AND channel=?',(state,event,name))
        with store(root) as db:
            db.execute('UPDATE config SET cursor=max(cursor,?) WHERE id=1 AND revision=?',(event,revision))

def attach(server,root):
    """Bound to the HTTP server lifetime. No task claims or subprocess schedulers."""
    with LOCK:
        if hasattr(server,'setup_stop'):return
        stop=server.setup_stop=threading.Event()
        close=server.server_close
        def shutdown():
            stop.set()
            close()
        server.server_close=shutdown
        def watch():
            while not stop.wait(10):
                try:tick(root)
                except Exception:continue
        threading.Thread(target=watch,daemon=True,name='queue-notices').start()
