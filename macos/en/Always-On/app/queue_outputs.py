"""Expose only task-registered outputs, never an arbitrary request path."""
import json,re,hashlib
from pathlib import Path
from urllib.parse import urlparse,parse_qs
def output(q,url):
 args=parse_qs(urlparse(url).query);tid=args.get('task',[''])[0]
 row=next((t for t in q.snapshot()['tasks'] if t['id']==tid),None)
 if not row:raise ValueError('Unknown task')
 if 'phase' in args:
  phase=next((p for p in q.snapshot().get('phases',[]) if p['id']==args['phase'][0] and p['task_id']==tid),None)
  if not phase:raise ValueError('Unknown task implementation phase')
  result=json.loads(phase['result'] or '{}');registered=result.get('delivery') if isinstance(result,dict) else None
  if not registered:raise ValueError('Phase has no registered delivery')
  path=Path(registered);data=path.read_bytes()
 elif 'artifact' in args:
  idx=int(args['artifact'][0]);cp=row.get('checkpoint')
  if not cp or not 0<=idx<len(cp['payload']['artifacts']):raise ValueError('Unknown artifact')
  ref=cp['payload']['artifacts'][idx];path=Path(ref['path']);data=path.read_bytes()
  if hashlib.sha256(data).hexdigest()!=ref['sha256']:raise ValueError('Artifact changed; needs review')
 elif 'delivery' in args:
  matches=re.findall(r'交付[：:]\s*([A-Za-z]:[^\r\n]+?\.md)(?=\s|$)',row['result'] or '')
  if not matches:raise ValueError('No registered delivery document')
  path=Path(matches[-1]);data=path.read_bytes()
 else:path=q.DATA/'tasks'/(row['id']+'.md');data=path.read_bytes()
 if path.suffix.lower() in ('.md','.txt','.json','.py','.log'):return data,'text/plain; charset=utf-8'
 return data,'application/octet-stream'
