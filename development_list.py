from pathlib import Path
from html import escape
from urllib.parse import unquote,quote
import json
ROOT=Path(__file__).resolve().parent
from queue_profile import SITE
ARCH=ROOT/SITE.get('archive','assets')
LINKS=SITE.get('links',{})
def render():
 import queue_store as q
 state={t['id']:t['status'] for t in q.snapshot()['tasks']}
 path=q.DATA/'dispatch-health.json'
 diag=json.loads(path.read_bytes()) if path.exists() else {}
 out=['<section id="development-list"><h2>开发 List · 项目与点子</h2><p>仅导入本机配置已核准的条目。归档和人工验收项保留。</p>']
 if diag.get('notice') or diag.get('import_error'):out.append('<p role=alert>'+escape(diag.get('import_error') or diag['notice'])+' · 连续空闲 '+str(diag.get('idle',0))+' 次</p>')
 path=ROOT/'development-list.json'
 for key,title,status,tasks in (json.loads(path.read_text('utf-8-sig')) if path.is_file() else []):
  enrolled=[i for i in range(1,len(tasks)+1) if f'dev-{key}-{i}' in state]
  if enrolled:
   done=sum(state.get(f'dev-{key}-{i}')=='done' for i in enrolled)
   status=f'开发任务已完成 {done}/{len(enrolled)}'
  out.append(f'<details data-card open class="extra" style="display:block" id="{key}"><summary><b>{escape(title)}</b>　{escape(status)}</summary><p>')
  out.append(' · '.join(f'<a href="/dev-files/{quote(path)}">{label}</a>' for label,path in LINKS.get(key,[]))+'</p><ol>')
  for i,(title,status,scope) in enumerate(tasks,1):
   tid=f'dev-{key}-{i}'
   if tid in state:status=state[tid]+(' · 待领取' if tid in diag.get('ready',[]) else '')
   out.append(f'<li><b>{key}-{i}　{escape(title)}</b>　<span class="pill">{escape(status)}</span><div>{escape(scope)}</div></li>')
  out.append('</ol></details>')
 return ''.join(out)+'</section>'
def asset(url):
 name=unquote(url.removeprefix('/dev-files/'))
 if name not in SITE.get('assets',[]):raise FileNotFoundError
 p=ARCH/name;return p.read_bytes(),{'.html':'text/html; charset=utf-8','.png':'image/png','.md':'text/plain; charset=utf-8','.zip':'application/zip'}[p.suffix]

