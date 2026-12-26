from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json,secrets
import queue_outputs
import automation_health
import product_board
import development_list
import board_bigbang
import queue_store as q
from queue_config import load
from queue_profile import UDP,SITE
CODEX_ENABLED=False
FOREGROUND_APPROVALS=None
CONFIG=load();TOKEN=secrets.token_urlsafe(32);PORT=CONFIG['port'];ORIGIN=f'http://127.0.0.1:{PORT}'
import first_run
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def reply(self,status,body,kind='application/json; charset=utf-8'):
  if kind.startswith('text/html') and isinstance(body,bytes):
   context=b'yes' if Path(__file__).with_name('CONTEXT.html').is_file() else b'no'
   body=body.replace(b'data-context="auto"',b'data-context="'+context+b'"',1)

  data=body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
 def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{PORT}'
 def do_GET(self):
  if not self.allowed():return self.reply(403,{'error':'仅本地访问'})
  if self.path in ('/logo.svg','/graph.js','/projects','/github'):
   name,kind={'/logo.svg':('logo.svg','image/svg+xml'),'/graph.js':('graph.js','text/javascript; charset=utf-8'),'/projects':('projects.html','text/html; charset=utf-8'),'/github':('projects.html','text/html; charset=utf-8')}[self.path]
   return self.reply(200,Path(__file__).with_name(name).read_bytes(),kind)
  if self.path in ('/api/projects','/api/projects?activity=1'):
   if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.reply(403,{})
   try:
    import workspace_view
    snap=q.snapshot()
    board=product_board.build(snap,CONFIG.get('memory_workbench_dir'))
    result={'tasks':workspace_view.project_rows(snap,board)}
    if self.path.endswith('?activity=1'):result.update(workspace_view.activity(q.DATA,SITE))
    return self.reply(200,result)
   except Exception:return self.reply(503,{'error':'请检查本地项目配置与记录'})
  if self.path=='/records':return self.reply(200,Path(__file__).with_name('records.html').read_bytes(),'text/html; charset=utf-8')
  if self.path=='/journal':
   if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.reply(403,{})
   import execution_service
   execution_service.scan()
   return self.reply(200,execution_service.journal())
  if self.path.startswith('/dev-files/'):
   try:
    data,kind=development_list.asset(self.path)
    if self.path=="/dev-files/docs/index.html":data=data.replace(b'id="pbb-portable-v1"',f'id="pbb-portable-v1" data-images-only="1" data-port="{PORT}" data-key="{board_bigbang.KEY}"'.encode(),1)
    return self.reply(200,data,kind)
   except FileNotFoundError:return self.reply(404,{'error':'未归档'})
  if self.path in ('/','/manage'):
   html=Path(__file__).with_name('board.html' if self.path=='/' else 'index.html').read_text('utf-8').replace('__POLL_MINUTES__',str(CONFIG['poll_minutes']))
   if not Path(__file__).with_name('CONTEXT.html').is_file():html=html.replace('<a href="/context">上下文</a>','')
   if self.path=='/':html=board_bigbang.attach(html.replace('__DEVELOPMENT_LIST__',development_list.render()),PORT)
   html=html.replace('<!--codex-option-->', '<option value="codex">Codex CLI · 只读执行，发送给模型</option>' if CODEX_ENABLED else '')
   return self.reply(200,html.replace('__TOKEN__',TOKEN).encode(),'text/html; charset=utf-8')
  if self.path=='/context' and Path(__file__).with_name('CONTEXT.html').is_file():return self.reply(200,Path(__file__).with_name('CONTEXT.html').read_bytes(),'text/html; charset=utf-8')
  if self.path in ('/workbench.js','/diagnostics.js','/diagnostics.css','/board.js','/board.css','/board-views.js','/board-views.css'):return self.reply(200,Path(__file__).with_name(self.path[1:]).read_bytes(),'text/javascript; charset=utf-8' if self.path.endswith('.js') else 'text/css; charset=utf-8')
  if self.path.startswith('/api/output?'):
   try:
    data,kind=queue_outputs.output(q,self.path);return self.reply(200,data,kind)
   except (ValueError,OSError,KeyError) as e:return self.reply(404,{'error':str(e)})
  if self.path=='/api/tasks':
   snapshot=q.snapshot()
   try:
    import board_diagnostics
    diagnostics=board_diagnostics.collect(q,snapshot)
   except Exception as exc:
    diagnostics={'error':type(exc).__name__}
   return self.reply(200,{**snapshot,'diagnostics':diagnostics,'feedback_portal_url':CONFIG.get('feedback_portal_url',''),'product_board':product_board.build(snapshot,CONFIG.get('memory_workbench_dir'))})
  if self.path=='/api/automation-health':
   import os
   if os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')=='1':
    import local_heartbeat
    if self.headers.get('Sec-Fetch-Site')=='cross-site':return self.reply(403,{})
    return self.reply(200,dict(configuration_status='local_desktop',interval_minutes=60,
        timer_owner='always_on',local_inspection=local_heartbeat.desktop_report(q.DATA),
        gmail=first_run.gmail_report(q.DATA)))
   if not SITE.get('automation'):return self.reply(200,{'configuration_status':'未绑定宿主定时任务','interval_minutes':None})
   try:return self.reply(200,automation_health.collect())
   except (OSError,ValueError) as e:return self.reply(200,{'configuration_status':'unknown','error':str(e)})
  if self.path=='/api/health':return self.reply(200,{'app':'codex-message-queue','version':'0.5.0','distribution':'always-on 0.3.1'})
  self.reply(404,{'error':'不存在'})
 def do_POST(self):
  if self.path in ("/review","/images"):return board_bigbang.review(self,ORIGIN) if SITE.get("annotations") else self.reply(404,{})
  if not self.allowed() or self.headers.get('Origin')!=ORIGIN or self.headers.get('X-Queue-Token')!=TOKEN:return self.reply(403,{'error':'请求未授权，请刷新任务台'})
  try:
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<=1000000:raise ValueError('内容过大或为空')
   data=json.loads(self.rfile.read(size));action=self.path.removeprefix('/api/')
   if action=='add':
    if 'repo' in data:raise ValueError('Use the desktop plugin to assign repository work')
    kind=data.get('kind','intake')
    request=None
    if kind=='codex':
     if not CODEX_ENABLED or data.get('confirm_codex') is not True:
      raise ValueError('Codex requires an enabled runner and explicit confirmation.')
     kind='task'
     request=dict(adapter='codex',runner='',project='',group='',delay=0)
    out={'id':q.add(data.get('title') or data['prompt'][:40],data['prompt'],kind,depends_on=data.get('depends_on'),not_before=data.get('not_before'),runner_request=request)}
    if request and FOREGROUND_APPROVALS is not None:
     FOREGROUND_APPROVALS[out['id']]=((data.get('title') or data['prompt'][:40]).strip(),data['prompt'])
   elif action in ('worktree','remove-clean'):
    import task_worktree
    if action=='remove-clean' and data.get('confirm_remove') is not True:raise ValueError('Confirm worktree removal')
    try:
     out=(task_worktree.inspect if action=='worktree' else task_worktree.remove_clean)(q,data['id'])
    except (OSError,RuntimeError) as exc:
     raise ValueError('Check the local Git worktree and permissions.') from exc
   elif action=='review-legacy':
    import os,desktop_resume
    if os.environ.get('ALWAYS_ON_DESKTOP_LOCAL')!='1' or data.get('confirmed_stopped') is not True:
     raise ValueError('Check that the original worker has stopped first')
    desktop_resume.review_legacy(q,data['id'],data['run'])
    out={'ok':True}
   elif action=='cancel':out=q.cancel(data['id'],data['reason'])
   elif action=='answer':q.answer(data['id'],data['answer']);out={'ok':True}
   else:q.mutate(action,data);out={'ok':True}
   self.reply(200,out)
  except (ValueError,KeyError,AssertionError,TypeError,AttributeError) as e:self.reply(400,{'error':str(e)})
class LocalQueueServer(ThreadingHTTPServer):
 def server_activate(self):
  super().server_activate()
  first_run.attach(self,q.DATA)
 # Explicit per-install opt-in. A read-only check of the exclusive loopback
 # bindings. Never claim a lease, kill a live process, or infer a healthy bridge.
 next_check=0
 def service_actions(self):
  import time,sqlite3,socket,sys,subprocess
  now=time.monotonic()
  if now<self.next_check:return
  self.next_check=now+30
  config=q.DATA/'supervised-services.json'
  if not config.is_file() or sys.platform!='win32':return
  try:
   enabled=json.loads(config.read_bytes())
   from contextlib import closing
   with closing(sqlite3.connect((q.DATA/'queue.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=.15)) as db:
    flags=dict(db.execute("select key,value from settings where key in ('paused','drain_only')"))
   if any(v=='true' for v in flags.values()):return
   for name,port,args in [('event_scheduler',UDP,['serve']),('wechat_notices',UDP+1,[]),('wechat_intake',UDP+2,[])]:
    if enabled.get(name) is not True:continue
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
     try:sock.bind(('127.0.0.1',port))
     except OSError:continue
    last=getattr(self,'last_'+name,None)
    if last is not None and now-last<300:continue
    setattr(self,'last_'+name,now)
    root=Path(__file__).resolve().parent
    subprocess.Popen([sys.executable,str(root/(name+'.py')),*args],cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,
                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  except (OSError,sqlite3.Error,ValueError,AttributeError):
   self.next_check=now+60

if __name__=='__main__':
 from event_scheduler import Broker
 import watchdog
 q.snapshot()
 watchdog.init(Broker(q.DATA/'queue.sqlite3'))
 LocalQueueServer(('127.0.0.1',PORT),Handler).serve_forever()
