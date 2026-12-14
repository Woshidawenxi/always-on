"""Product delivery and execution are independent axes. Read-only local progress evidence."""
import json,re,time,datetime
from pathlib import Path
from queue_profile import SITE
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parent
_cache={}
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def has_delivery(phase):
 try:value=json.loads(phase.get('result') or '{}');return isinstance(value,dict) and bool(value.get('delivery'))
 except (ValueError,TypeError):return False
def project_settings(root):
 from queue_config import load
 from dispatch_control import bindings
 cfg=load()
 if not cfg.get('memory_workbench_dir') or Path(cfg['memory_workbench_dir']).resolve()!=root:return {}
 return bindings(cfg['data_dir'])
def progress(workbench):
 if not workbench:return None
 root=Path(workbench).resolve();key=str(root)
 if key in _cache and time.monotonic()-_cache[key][0]<15:return _cache[key][1]
 try:
  sources=read(root/'state/memory-source-map-v1.json')['sessions'];wiki_count=0
  for s in sources:
   p=Path(s['wiki_path'])
   if p.is_file() and 'text_compilation: reviewed' in p.read_text(encoding='utf-8'):wiki_count+=1
  profile=read(root/'memories/profile/profile.json');records=profile.get('records',[]);joint=(root/'runs'/project_settings(root)['joint_adapter']['run']).resolve();joint.relative_to((root/'runs').resolve());manifest=read(joint/'manifest.json');statuses=Counter();received_units=set();all_by_session=defaultdict(set);touched=set()
  for b in manifest['batches']:
   units=set(b['units'])
   for unit in units:all_by_session[unit.split(':public:',1)[0]].add(unit)
   p=joint/'outputs'/b['id']/'receipt.json'
   if not p.exists():statuses['not_submitted']+=1;continue
   receipt=read(p);statuses[receipt['status']]+=1
   if receipt['status']=='source_checked_semantic_pending':received_units.update(units);touched.update(unit.split(':public:',1)[0] for unit in units)
  quota=read(root/'state'/SITE.get('quota','provider-quota-current.json'));value={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sessions':len(sources),'wiki_reviewed_files':wiki_count,'historical_profiles':len(records),'profile_stage_done':None,'joint':{'total_batches':len(manifest['batches']),'received_candidate_batches':statuses['source_checked_semantic_pending'],'quota_batches':statuses['waiting_quota'],'not_submitted_batches':statuses['not_submitted'],'other_review_batches':sum(n for k,n in statuses.items() if k not in ('source_checked_semantic_pending','waiting_quota','not_submitted')),'received_units':len(received_units),'total_units':manifest['units'],'sessions_touched':len(touched),'sessions_all_units_received':sum(bool(u) and u.issubset(received_units) for u in all_by_session.values()),'source_sessions':manifest['session_count'],'semantic_review':'pending','provider_status':quota['status'],'next_probe_at':quota.get('next_probe_at'),'reset_time_source':quota.get('source'),'usage_tokens':None},'note':'Source count is acquired sessions, not turns or proven account total. Candidate receipt is not semantic acceptance or import. Probe time is a policy, not confirmed recovery.'}
 except (OSError,ValueError,KeyError,TypeError) as e:value={'observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'unavailable':True,'note':'本地进度暂不可核验，不推断完成；请检查资料路径与回执。'}
 _cache[key]=(time.monotonic(),value);return value
def build(snapshot,workbench=None):
 catalog=read(ROOT/'product_capabilities.json') if (ROOT/'product_capabilities.json').is_file() else {};phase_by_id={p['id']:p for p in snapshot.get('phases',[])};cards=[]
 registered={}
 if workbench:
  try:
   plan=read(Path(workbench)/'state/product-plan-v1.json')
   registered={tid:code for code,tid in plan['task_ids'].items() if tid and plan['parent_id']}
  except (OSError,ValueError,KeyError,TypeError,AttributeError):registered={}
 for task in snapshot['tasks']:
  match=re.match(r'^(M\d{2})\s*[·:：]',task['title'])
  if workbench:
   if task['id'] not in registered or task.get('parent_id')!=plan['parent_id']:continue
   code=registered[task['id']];meta=catalog.get(code,{})
  else:
   code=match[1] if match else task['id'];meta={}
  phases=[p for p in snapshot.get('phases',[]) if p['task_id']==task['id']];phases+= [phase_by_id[id] for id in meta.get('shared_phases',[]) if id in phase_by_id and phase_by_id[id]['task_id'] in registered and phase_by_id[id] not in phases]
  implemented=[p for p in phases if p['status']=='implemented'];category='accepted' if task['status']=='done' else 'partial' if implemented else 'unshipped'
  ref=SITE.get('project_links',{}).get(code,'')
  cards.append({'ref':ref if ref=='feedback' or ref.startswith('http://127.0.0.1:') else '', 'id':task['id'],'code':code,'title':re.sub(r'^M\d{2}\s*[·:：]\s*','',task['title']),'area':meta.get('area','其他'),'category':category,'ready':meta.get('ready',[]) if category!='unshipped' else [],'missing':meta.get('missing',[]) if category!='accepted' else [],'execution_status':task['status'],'execution_state':task.get('execution_state'),'phases':[{'id':p['id'],'task_id':p['task_id'],'status':p['status'],'has_delivery':has_delivery(p)} for p in phases]})
 cards.sort(key=lambda c:c['code']);counts=Counter(c['category'] for c in cards);p=progress(workbench)
 if p and not p.get('unavailable'):p['profile_stage_done']=any(c['code']==project_settings(Path(workbench).resolve()).get('profile_stage') and c['category']=='accepted' for c in cards)
 return {'cards':cards,'total':len(cards),'counts':{k:counts[k] for k in ('accepted','partial','unshipped')},'running':sum(t['status']=='running' for t in snapshot['tasks'])+sum(p['status']=='running' for p in snapshot.get('phases',[])),'progress':p,'basis':'Whole tasks remain unchanged. Shared phases apply only to registered project tasks. Partial does not mean whole-task acceptance.'}
