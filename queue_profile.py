"""Optional installation settings. Never contains per-user values."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
# A site may bind an existing deployment. Never auto-discover other installations.
_site=ROOT/'site.local.json'
SITE=json.loads(_site.read_text('utf-8-sig')) if _site.is_file() else {}
UDP=SITE.get('udp',48766)
if type(UDP)!=int or not 1024<=UDP<=65532:raise ValueError('Invalid service port base')
EXECUTOR=SITE.get('executor','external')
JOB=SITE.get('job','external_phase')
WECHAT=SITE.get('wechat') is True
