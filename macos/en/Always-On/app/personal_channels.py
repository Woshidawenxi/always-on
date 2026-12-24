"""Private, owner-only notification transports. Never treat inbound text as a command."""
import base64, hashlib, json, os, re, secrets, shutil, subprocess, tempfile, time
from pathlib import Path
from urllib import request, parse

HOME = Path.home()/'.always-on'/'connect'
WX = 'ilinkai.weixin.qq.com'

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError('redirect')

def fetch(url,body=None,headers=None,timeout=40):
    req=request.Request(url,body,headers or {})
    with request.build_opener(NoRedirect()).open(req,timeout=timeout) as r:
        return json.loads(r.read(2_000_000))

def fingerprint(*ids):
    return hashlib.sha256(json.dumps(ids).encode()).hexdigest()

def account(root,name):
    return HOME/'private'/(fingerprint(str(Path(root).resolve()))+'-'+name+'.json')

def save(root,name,data):
    p=account(root,name)
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,mode='w',delete=False) as f:
        json.dump(data,f)
    os.replace(f.name,p)

def read(root,name):
    return json.loads(account(root,name).read_bytes())

def wx(host,endpoint,data=None,token=None):
    if not re.fullmatch(r'[a-z0-9.-]+\.weixin\.qq\.com',host):
        raise ValueError('host')
    headers={'iLink-App-Id':'bot','iLink-App-ClientVersion':'132106'}
    if data is not None:
        headers.update({'AuthorizationType':'ilink_bot_token','Content-Type':'application/json',
            'X-WECHAT-UIN':base64.b64encode(str(secrets.randbits(32)).encode()).decode()})
        if token:
            headers['Authorization']='Bearer '+token
            data['base_info']={'channel_version':'2.4.10','bot_agent':'AlwaysOn/0.3'}
        data=json.dumps(data).encode()
    result=fetch('https://'+host+'/ilink/bot/'+endpoint,data,headers)
    if result.get('ret',0) or result.get('errcode',0):
        raise ValueError('iLink',result.get('ret'),result.get('errcode'))
    return result

def matrix(content):
    import connect
    js="""const QR=require(process.argv[1]);const qr=new QR(-1,1);
    qr.addData(require('fs').readFileSync(0,'utf8'));qr.make();console.log(JSON.stringify(qr.modules))"""
    return json.loads(subprocess.check_output([connect.find('node'),'-e',js,
        str(HOME/'node_modules/qrcode-terminal/vendor/QRCode')],input=content.encode(),timeout=10))

def send_wx(a,text):
    payload={'from_user_id':'','to_user_id':a['owner'],'client_id':'ao-'+secrets.token_hex(14),
             'message_type':2,'message_state':2,'context_token':a['context'],
             'item_list':[{'type':1,'text_item':{'text':text}}]}
    result=wx(a['host'],'sendmessage',{'msg':payload},a['token'])
    if result.get('ret',0)!=0:
        raise ValueError('receipt')
    return bool(result.get('message_id'))

def wechat(root,status):
    if account(root,'wx-pending').exists():
        pending=read(root,'wx-pending')
        if pending and time.time()-pending['created']<1200:
            return verify_wx(root,status,pending)
    host=WX
    login=wx(host,'get_bot_qrcode?bot_type=3',{'local_token_list':[]})
    status('scan',qr=matrix(login['qrcode_img_content']))
    deadline=time.monotonic()+240
    while time.monotonic()<deadline:
        r=wx(host,'get_qrcode_status?'+parse.urlencode({'qrcode':login['qrcode']}))
        step=r['status']
        if step=='confirmed':break
        if step=='scaned_but_redirect':host=r['redirect_host']
        elif step not in ('wait','scaned'):
            status('expired' if step=='expired' else 'extra_check')
            return
        time.sleep(1)
    else:
        status('expired')
        return
    host=parse.urlsplit(r.get('baseurl') or '').hostname or host
    owner=r['ilink_user_id']
    if not owner or not r['bot_token']:raise ValueError('owner')
    a=dict(owner=owner,token=r['bot_token'],host=host,identity=fingerprint(owner,r['ilink_bot_id']))
    a['created']=int(time.time())
    save(root,'wx-pending',a)
    return verify_wx(root,status,a)

def verify_wx(root,status,a):
    host,owner=a['host'],a['owner']
    try:wx(host,'msg/notifystart',{},a['token'])
    except (OSError,ValueError):pass
    cursor=''
    challenge='AO'+secrets.token_hex(3).upper()
    status('challenge',code=challenge)
    deadline=time.monotonic()+300
    while time.monotonic()<deadline:
        try:result=wx(host,'getupdates',{'get_updates_buf':cursor},a['token'])
        except (OSError,json.JSONDecodeError):
            time.sleep(2)
            continue
        cursor=result.get('get_updates_buf',cursor)
        for msg in (result.get('msgs') or []):
            if (msg.get('from_user_id')!=owner or msg.get('group_id') or msg.get('message_type')!=1
                    or not msg.get('context_token')):continue
            if not any((i.get('text_item') or {}).get('text','').strip().upper()==challenge
                       for i in (msg.get('item_list') or []) if i.get('type')==1):continue
            a['context']=msg['context_token']
            confirmed=send_wx(a,'Always On received '+challenge+' · Self-test')
            if not confirmed:
                status('unconfirmed')
                return
            save(root,'wechat',a)
            save(root,'wx-pending',{})
            return a['identity']
        time.sleep(1)
    status('expired')

# Desktop OAuth registration belongs to the distributor. Users only see consent.
# Issuer configuration is installed separately from the distributable code and user grants.
def issuer_file():
    return HOME/'private'/'google-desktop.json'

def desktop_config(doc):
    cfg=doc.get('installed') if isinstance(doc,dict) and 'web' not in doc else None
    if not isinstance(cfg,dict):raise ValueError('desktop application required')
    cid=cfg.get('client_id')
    secret=cfg.get('client_secret')
    if not isinstance(cid,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{8,160}\.apps\.googleusercontent\.com',cid):
        raise ValueError('invalid desktop registration')
    if not isinstance(secret,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{12,256}',secret):
        raise ValueError('incomplete desktop registration')
    # Ignore all URLs in an imported document. Authorization uses fixed Google endpoints only.
    return dict(client_id=cid,client_secret=secret)

def read_client(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>32768:
        raise ValueError('invalid desktop file')
    return desktop_config(json.loads(path.read_bytes()))

def provision(source):
    values=read_client(Path(source))
    path=issuer_file()
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    if path.parent.is_symlink() or path.is_symlink():raise ValueError('unsafe path')
    if path.exists():
        if read_client(path)!=values:raise ValueError('an existing registration differs')
        return 'unchanged'
    with open(path,'x',encoding='utf8',opener=lambda p,flags:os.open(p,flags,0o600)) as out:
        if os.name=='posix':os.fchmod(out.fileno(),0o600)
        json.dump({'installed':values},out)
    return 'installed'

def client():
    env=dict(client_id=os.getenv('ALWAYS_ON_GOOGLE_CLIENT_ID','').strip(),
             client_secret=os.getenv('ALWAYS_ON_GOOGLE_CLIENT_SECRET','').strip())
    if any(env.values()):return env
    try:
        p=issuer_file()
        if os.name=='posix' and (p.stat().st_uid!=os.getuid() or p.stat().st_mode & 0o077):return env
        return read_client(p)
    except (OSError,ValueError,TypeError):
        return env

def oauth_ready():
    return all(v.strip() for v in client().values())

def exchange(**args):
    return fetch('https://oauth2.googleapis.com/token',parse.urlencode(dict(client(),**args)).encode())

def authorize(root):
    if not oauth_ready():raise ValueError('client_missing')
    import http.server,webbrowser
    verifier=secrets.token_urlsafe(64)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    state=secrets.token_urlsafe(32)
    result={}
    class Callback(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            url=parse.urlsplit(self.path)
            values=parse.parse_qs(url.query)
            if url.path!='/' or values.get('state')!=[state] or self.headers.get('Host')!=address:
                self.send_error(400)
                return
            result['code']=values.get('code',[''])[0]
            self.send_response(200)
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(b'Return to Always On to check the result.')
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),Callback) as server:
        address='127.0.0.1:'+str(server.server_port)
        redirect='http://'+address+'/'
        params=dict(client_id=client()['client_id'],redirect_uri=redirect,state=state,response_type='code',
            access_type='offline',prompt='consent',code_challenge_method='S256',code_challenge=challenge,
            scope='https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/gmail.metadata')
        if not webbrowser.open('https://accounts.google.com/o/oauth2/v2/auth?'+parse.urlencode(params)):raise ValueError('browser')
        server.timeout=1
        end=time.monotonic()+300
        while not result and time.monotonic()<end:server.handle_request()
    if not result.get('code'):raise ValueError('cancelled')
    tokens=exchange(code=result['code'],code_verifier=verifier,redirect_uri=redirect,grant_type='authorization_code')
    a={'refresh':tokens['refresh_token']}
    a['identity']=google_send(a,'Always On · Email self-test '+secrets.token_hex(6),True)
    save(root,'gmail',a)
    return a['identity']

def google_send(a,text,test=False):
    from email.message import EmailMessage
    token=exchange(refresh_token=a['refresh'],grant_type='refresh_token')['access_token']
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    url='https://gmail.googleapis.com/gmail/v1/users/me/'
    email=fetch(url+'profile',headers=headers)['emailAddress']
    identity=fingerprint(email)
    if not test and identity!=a['identity']:raise ValueError('changed')
    msg=EmailMessage()
    msg['To']=msg['From']=email
    msg['Subject']='Always On · '+('Self-test' if test else 'Queue status')
    msg.set_content(text)
    payload=json.dumps({'raw':base64.urlsafe_b64encode(msg.as_bytes()).decode()}).encode()
    mid=fetch(url+'messages/send',payload,headers)['id']
    if test:
        for _ in range(5):
            r=fetch(url+'messages/'+parse.quote(mid,safe='')+'?format=minimal',headers=headers)
            if r['id']==mid and 'INBOX' in r['labelIds']:return identity
            time.sleep(2)
        raise ValueError('inbox')
    return identity

def host_receipt(root,sent,inbox):
    """Host attestation, separate from approval for background notifications."""
    if not re.fullmatch(r'[a-zA-Z0-9_-]{8,100}',sent) or sent!=inbox:
        raise ValueError('unmatched Gmail receipt')
    import first_run
    with first_run.store(root) as db:
        db.execute('INSERT OR REPLACE INTO tests VALUES(?,?,?,?)',
                   ('gmail-host','host',fingerprint(sent),int(time.time())))
