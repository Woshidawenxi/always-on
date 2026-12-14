"""Read native scheduler metadata without invoking a model or changing automations."""
from pathlib import Path
from queue_config import load
from queue_profile import SITE
import os,json,tomllib,re,datetime,argparse
UTC=datetime.timezone.utc
def parse_log(line,automation_id,thread_id):
 if '[automations]' not in line:return None
 try:at=datetime.datetime.fromisoformat(line.split(' ',1)[0].replace('Z','+00:00')).astimezone(UTC)
 except ValueError:return None
 if 'Scheduled run failed' in line and re.search(r'automationId='+re.escape(automation_id)+r'(?:\s|$)',line):
  code='usage_limit_reached' if 'errorCode=usage_limit_reached' in line else 'heartbeat_incomplete' if 'Heartbeat automation did not complete' in line else 'other_failure'
  reset=re.search(r'resets_at=(\d+)',line)
  return {'at':at.isoformat(),'event':'execution_failed','error_code':code,'reset_at':datetime.datetime.fromtimestamp(int(reset[1]),UTC).isoformat() if reset else None}
 if 'source=heartbeat' in line and ('conversationId='+thread_id) in line:return {'at':at.isoformat(),'event':'scheduler_attempt'}
 return None
def collect(automation_id='codex',codex_home=None,log_roots=None,workbench=None,at=None):
 if codex_home is None and not SITE.get('automation'):return {'configuration_status':'unbound','interval_minutes':None}
 home=Path(codex_home or Path.home()/'.codex');now=at or datetime.datetime.now(UTC);path=home/'automations'/automation_id/'automation.toml'
 cfg=tomllib.loads(path.read_text(encoding='utf-8')) if path.exists() else {};thread=cfg.get('target_thread_id','');rule=cfg.get('rrule','');interval=re.search(r'INTERVAL=(\d+)',rule);events=[];files_read=0
 if log_roots is None:
  packages=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'AppData/Local')))/'Packages';log_roots=[p/'LocalCache/Local/Codex/Logs' for p in packages.glob('OpenAI.Codex_*')]
 for root in map(Path,log_roots):
  # Today and yesterday only; detailed stacks, chat text and credentials never enter the report.
  for day in [now,now-datetime.timedelta(days=1)]:
   folder=root/f'{day.year:04d}'/f'{day.month:02d}'/f'{day.day:02d}'
   for file in folder.glob('*.log'):
    files_read+=1
    with file.open(encoding='utf-8',errors='replace') as f:
     for line in f:
      event=parse_log(line,automation_id,thread)
      if event:events.append(event)
 events=sorted({(e['at'],e['event']):e for e in events}.values(),key=lambda e:e['at']);attempts=[e for e in events if e['event']=='scheduler_attempt'];failures=[e for e in events if e['event']=='execution_failed'];workbench=Path(workbench or load().get('memory_workbench_dir') or load()['data_dir']);checkins=[]
 p=workbench/'state/巡检记录.jsonl'
 if p.exists():
  for line in p.read_text(encoding='utf-8').splitlines():
   try:e=json.loads(line)
   except ValueError:continue
   if e.get('automation_id')==automation_id:checkins.append(e)
 usage_path=workbench/'state/codex-usage-current.json';usage=json.loads(usage_path.read_text(encoding='utf-8')) if usage_path.exists() else None
 return {'observed_at':now.isoformat(),'automation_id':automation_id,'configuration_status':cfg.get('status','unknown'),'interval_minutes':int(interval[1]) if interval else None,'native_log_files_read':files_read,'last_scheduler_attempt':attempts[-1] if attempts else None,'last_native_failure':failures[-1] if failures else None,'last_agent_checkin':checkins[-1].get('at') if checkins else None,'current_usage_observation':usage,'scheduler_attempts_observed':len(attempts),'execution_failures_observed':len(failures),'recent_events':events[-100:],'limits':['Timer attempts, model execution and worker progress are different stages.','No recent log is unknown; it does not prove the timer stopped.','A failed model turn cannot execute Skill logging or send a notification; native logs can be backfilled after recovery.','This read-only observer does not bypass quota, dispatch tasks or start a second scheduler.']}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args();v=collect()
 if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({k:v[k] for k in ['configuration_status','interval_minutes','last_scheduler_attempt','last_native_failure','last_agent_checkin','execution_failures_observed']},ensure_ascii=False))
