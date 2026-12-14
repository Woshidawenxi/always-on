from pathlib import Path
import base64, secrets, threading, json, importlib.util
from functools import lru_cache

from queue_profile import SITE
HOME = Path.home()/'.codex/skills/pagebigbang'
KEY = secrets.token_urlsafe(32)
LOCK = threading.Lock()

def module(name):
    spec = importlib.util.spec_from_file_location('board_pbb_'+name, HOME/'scripts'/(name+'.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def attach(html, port):
    if not SITE.get("annotations") or not (HOME/"assets/runtime.js").is_file():return html
    return _attach(html, port, (HOME/'assets/runtime.js').stat().st_mtime_ns)

@lru_cache(maxsize=2)
def _attach(html, port, version):
    _, mapped, _ = module('source_map').build(html)
    source = mapped.replace('__TOKEN__','')
    js = (HOME/'assets/runtime.js').read_text('utf8')
    tag = f'<script id="pbb-portable-v1" data-port="{port}" data-key="{KEY}" data-source="{base64.b64encode(source.encode()).decode()}">{js}</script>'
    return mapped.replace('</html>',tag+'</html>')

def review(h, origin):
    if not h.allowed() or h.headers.get('Origin') != origin or not secrets.compare_digest(h.headers.get('X-PBB-Key',''),KEY):
        return h.reply(403,{'error':'Unauthorized'})
    if not LOCK.acquire(False):
        return h.reply(409,{'error':'Busy'})
    try:
        n=int(h.headers.get('Content-Length',0))
        if not 0<n<=32*1024*1024: raise ValueError('Invalid request size')
        payload=json.loads(h.rfile.read(n))
        if h.path=='/images':return h.reply(200,{'path':module('bridge').persist(payload['image'])})
        rows=payload['blocks']
        if not isinstance(rows,list) or not rows: raise ValueError('Empty batch')
        h.reply(200,{'edits':module('bridge').review(rows)})
    except Exception as e:
        h.reply(400,{'error':str(e)[:180]})
    finally:
        LOCK.release()
