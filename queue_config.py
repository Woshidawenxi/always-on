"""Local-only queue configuration; never reads credentials or starts a model."""
import os,json
from urllib.parse import urlparse
from pathlib import Path

ROOT=Path(__file__).resolve().parent
from queue_profile import SITE,UDP,EXECUTOR,JOB,WECHAT
def load():
    file=Path(os.environ.get('CODEX_QUEUE_CONFIG' if SITE.get('legacy_env') else 'ALWAYS_ON_CONFIG',str(ROOT/'config.local.json'))).resolve()
    raw=json.loads(file.read_text(encoding='utf-8-sig')) if file.exists() else {}
    if not isinstance(raw,dict):raise ValueError('Configuration must be an object')
    unknown=set(raw)-{'data_dir','port','poll_minutes','email_recipient','email_enabled','feedback_portal_url','memory_workbench_dir','codex_bulk_fallback'}
    if unknown:raise ValueError('Unknown configuration keys: '+str(sorted(unknown)))
    port=raw.get('port',SITE.get('http',48765));poll=raw.get('poll_minutes',5)
    if type(port)!=int or not 1024<=port<=65535:raise ValueError('Invalid local port')
    if type(poll)!=int or not 1<=poll<=1440:raise ValueError('Invalid polling interval')
    email=raw.get('email_recipient','');enabled=raw.get('email_enabled',False)
    if not isinstance(email,str) or type(enabled)!=bool:raise ValueError('Invalid email configuration')
    if enabled and ('@' not in email or '\n' in email or '\r' in email):raise ValueError('A verified recipient is required when email is enabled')
    value=os.environ.get('ALWAYS_ON_DATA_DIR',raw.get('data_dir','data'))
    if not isinstance(value,str) or not value.strip():raise ValueError('Invalid data directory')
    data=Path(value)
    if not data.is_absolute():data=file.parent/data
    feedback=raw.get('feedback_portal_url','')
    if not isinstance(feedback,str):raise ValueError('Invalid feedback URL')
    if feedback:
        parsed=urlparse(feedback)
        if parsed.scheme!='http' or parsed.hostname!='127.0.0.1' or not parsed.port or not 1024<=parsed.port<=65535 or parsed.path not in ('','/') or parsed.query or parsed.fragment or parsed.username or parsed.password:raise ValueError('Feedback portal must be an explicit loopback root URL')
    workbench=raw.get('memory_workbench_dir')
    if workbench is not None and (not isinstance(workbench,str) or not Path(workbench).is_dir()):raise ValueError('Memory workbench must be an existing optional local directory')
    fallback=raw.get('codex_bulk_fallback',False)
    if type(fallback)!=bool:raise ValueError('Codex bulk fallback must be an explicit boolean')
    return {'data_dir':data.resolve(),'port':port,'poll_minutes':poll,'email_recipient':email,'email_enabled':enabled,'feedback_portal_url':feedback,'memory_workbench_dir':workbench,'codex_bulk_fallback':fallback}

if __name__=='__main__':
    import sys
    cfg=load()
    if sys.argv[1:]==['--launch']:
        print(json.dumps(dict(port=cfg['port'],wechat=WECHAT,bot=SITE.get('wechat_dir',str(Path(os.environ.get('LOCALAPPDATA',Path.home()))/'CodexWeChatBot')))))
    else:
        print(json.dumps({k:str(v) if isinstance(v,Path) else v for k,v in cfg.items() if k!='email_recipient'},ensure_ascii=True))
