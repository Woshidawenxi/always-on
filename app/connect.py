"""User-selected, fixed catalogue only. No commands or URLs from HTTP callers."""
import json, os, platform, re, shlex, shutil, subprocess, sys, tempfile, threading, time, webbrowser
from pathlib import Path
import personal_channels as pc

HOME=pc.HOME
PACKAGES={'codex':'@openai/codex','claude':'@anthropic-ai/claude-code',
          'deepseek':'@deepseek-ai/dsh','workbuddy':'@tencent-ai/codebuddy-code',
          'feishu':'@larksuite/cli@1.0.101','wechat':'qrcode-terminal@0.12.0'}
SCRIPTS={'antigravity':'https://antigravity.google/cli/install',
         'kimi':'https://code.kimi.ai/kimi-code/install','cursor':'https://cursor.com/install'}
PROFILE='ao-personal'
LOCK=threading.Lock()
INSTALL=threading.Lock()
JOBS={}
WIN=os.name=='nt'
DIRS=(HOME/'node_modules/.bin',HOME/'node',HOME/'node/bin',Path.home()/'.local/bin',
      Path.home()/'.kimi-code/bin',Path.home()/'.cursor/bin',Path.home()/'.antigravity/bin',
      Path.home()/'.npm-global/bin',Path.home()/'.local/share/pnpm')
if sys.platform=='darwin':
    DIRS+=(Path('/opt/homebrew/bin'),Path('/usr/local/bin'),
           Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS'),
           Path('/Applications/Codex.app/Contents/Resources'),
           Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin')
if WIN and os.getenv('APPDATA'):
    DIRS+=(Path(os.environ['APPDATA'])/'npm',)
def paths(extra=()):
    return os.pathsep.join([p for p in os.environ.get('PATH','').split(os.pathsep) if p]+[str(p) for p in (*DIRS,*extra) if p.is_dir()])

def find(name,extra=()):
    if name=='cursor-agent' and WIN and os.getenv('LOCALAPPDATA'):
        local=Path(os.environ['LOCALAPPDATA'])/'cursor-agent'
        return shutil.which(name,path=paths(extra)) or shutil.which('agent',path=str(local)) or shutil.which('agent.ps1',path=str(local))
    return shutil.which(name,path=paths(extra))

def node():
    import hashlib,tarfile,zipfile
    if find('node') and find('npm'):return
    system={'Darwin':'darwin','Windows':'win','Linux':'linux'}[platform.system()]
    arch={'amd64':'x64','x86_64':'x64','arm64':'arm64','aarch64':'arm64'}[platform.machine().lower()]
    base='https://nodejs.org/dist/latest-v24.x/'
    checks=pc.request.urlopen(base+'SHASUMS256.txt',timeout=25).read().decode()
    ext='zip' if WIN else 'tar.gz'
    digest,name=re.search(r'(?m)^([a-f0-9]{64})\s+(node-v24\.\d+\.\d+-'+system+'-'+arch+r'\.'+re.escape(ext)+')$',checks).groups()
    with tempfile.TemporaryDirectory(dir=HOME) as td:
        f=Path(td)/name
        with pc.request.urlopen(base+name,timeout=90) as stream,f.open('wb') as out:
            shutil.copyfileobj(stream,out)
        if hashlib.sha256(f.read_bytes()).hexdigest()!=digest:raise ValueError('checksum')
        if WIN:
            with zipfile.ZipFile(f) as archive:archive.extractall(td)
        else:
            with tarfile.open(f) as archive:archive.extractall(td,filter='data')
        (Path(td)/name.removesuffix('.'+ext)).rename(HOME/'node')

def install(key):
    with INSTALL:
        HOME.mkdir(exist_ok=True,parents=True,mode=0o700)
        if key in PACKAGES:
            node()
            cmd=[find('npm'),'install','--prefix',str(HOME),'--no-audit','--no-fund',PACKAGES[key]]
        else:
            suffix=('?win32=true' if WIN else '') if key=='cursor' else ('.ps1' if WIN else '.sh')
            url=SCRIPTS[key]+suffix
            with pc.request.urlopen(url,timeout=30) as response:
                if not response.url.startswith('https://'):raise ValueError('https')
                script=response.read(1000000)
            if not script or len(script)>=1000000 or b'<html' in script.lower() or b'<!doctype html' in script.lower():raise ValueError('script')
            cmd=['powershell.exe','-NoProfile','-NonInteractive','-Command','-'] if WIN else ['bash','-s']
        subprocess.run(cmd,input=None if key in PACKAGES else script,timeout=420,check=True,
            cwd=HOME,env=dict(os.environ,PATH=paths()),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def login(key,path):
    args={'claude':['auth','login'],'workbuddy':[],'deepseek':['--profile','web','--host','127.0.0.1','--port','0']}.get(key,['login'])
    tmp=tempfile.mkdtemp(prefix='ao-login-')
    if WIN:
        cmd=['powershell.exe','-NoProfile','-File',path,*args] if path.lower().endswith('.ps1') else [path,*args]
        subprocess.Popen(cmd,cwd=tmp,env=dict(os.environ,PATH=paths()),creationflags=subprocess.CREATE_NEW_CONSOLE)
    elif sys.platform=='darwin':
        file=Path(tmp)/'login.command'
        file.write_text('#!/bin/sh\ncd '+shlex.quote(tmp)+'\nexport PATH='+shlex.quote(paths())+'\nexec '+shlex.join([path,*args])+'\n')
        file.chmod(0o700)
        subprocess.run(['open','-a','Terminal',str(file)],check=True)
    else:subprocess.Popen(['x-terminal-emulator','-e',path,*args],cwd=tmp)

def lark():
    import feishu_binding as fs
    exe=HOME/'node_modules/@larksuite/cli/bin'/('lark-cli.exe' if WIN else 'lark-cli')
    if not (exe.is_file() or find('lark-cli') or os.getenv('ALWAYS_ON_LARK_CLI')):install('feishu')
    if exe.is_file() and not os.getenv('ALWAYS_ON_LARK_CLI'):os.environ['ALWAYS_ON_LARK_CLI']=str(exe)
    return fs

def feishu(status):
    fs=lark()
    profiles=fs.run(['profile','list'])
    if not any(p.get('name')==PROFILE for p in profiles):
        status('authorize')
        with subprocess.Popen([fs.executable(),'config','init','--new','--name',PROFILE,'--brand','feishu','--lang','zh_cn'],
                stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf8') as proc:
            timer=threading.Timer(310,proc.kill)
            timer.start()
            try:
                opened=False
                for line in proc.stdout:
                    for url in re.findall(r'https://[^\s"<>\x1b]+',line):
                        if pc.parse.urlsplit(url).hostname=='open.feishu.cn' and not opened:
                            opened=webbrowser.open(url)
                if proc.wait():raise ValueError('authorization')
            finally:timer.cancel()
    status('testing')
    dest=fs.identify(PROFILE)
    key=pc.secrets.token_hex(16)
    mid=fs.deliver(dest,key,'Always On · 本人收发测试 '+key[:8])
    if not re.fullmatch('om_[A-Za-z0-9_-]+',mid):raise ValueError('id')
    result=fs.run(['--profile',PROFILE,'api','GET','/open-apis/im/v1/messages/'+mid,'--as','bot'])
    if not any(i.get('message_id')==mid and key[:8] in str(i.get('body')) for i in result.get('items',[])):
        raise ValueError('receipt')
    return dest.fingerprint

def snapshot(root):
    with LOCK:
        return {k:v for (r,k),v in JOBS.items() if r==str(root)}

def start(root,data):
    import first_run as f
    key=data['key']
    if key not in (*f.TOOLS,*f.CHANNELS) or data.get('confirm') is not True:raise ValueError('choice')
    action=data['action']
    if action=='install' and key not in f.TOOLS:raise ValueError('cli')
    slot=(str(root),key)
    def status(state,**details):
        with LOCK:JOBS[slot]=dict(state=state,busy=state in ('working','authorize','scan','challenge','testing'),**details)
    def work():
        try:
            if key in f.TOOLS:
                path=find(f.TOOLS[key],f.RUNNER_DIRS)
                if not path:
                    status('working')
                    install(key)
                    path=find(f.TOOLS[key],f.RUNNER_DIRS)
                if not path:raise ValueError('installation')
                if action=='connect':login(key,path)
                status('opened' if action=='connect' else 'installed')
                return
            if key=='feishu':identity,to=feishu(status),PROFILE
            elif key=='wechat':
                if not (HOME/'node_modules/qrcode-terminal/vendor/QRCode/index.js').is_file():install(key)
                identity,to=pc.wechat(root,status),'ilink'
            else:
                if not pc.oauth_ready():
                    status('host')
                    return
                status('authorize')
                identity,to=pc.authorize(root),'google-oauth'
            if not identity:return
            with f.store(root) as db:
                db.execute('INSERT OR REPLACE INTO tests VALUES(?,?,?,?)',(key,to,identity,int(time.time())))
            status('verified')
        except Exception:
            status('failed')
    with LOCK:
        if JOBS.get(slot,{}).get('busy'):return {'error':'busy'}
        JOBS[slot]=dict(state='working',busy=True)
    threading.Thread(target=work,daemon=True).start()
    return {'ok':True}
