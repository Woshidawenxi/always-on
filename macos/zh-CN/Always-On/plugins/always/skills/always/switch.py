"""Bound desktop control for the existing queue."""
import argparse
import datetime
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
if sys.platform != 'darwin':
    raise SystemExit('Always On for macOS only. Use the separate Windows ZIP.')
import time
import webbrowser

import locale
ZH = (os.getenv('ALWAYS_ON_LANG') or 'zh').lower().startswith(('zh','chinese'))
def tr(zh,en):
    return zh if ZH else en

PREF = Path.home()/'.always-on-control'
TITLE = 'Always On'
binding = PREF/'checkout.json'
if sys.argv[1:] in (['bind'], ['bind-mac-board'], ['bind-desktop']):
    mac = sys.argv[1] == 'bind-mac-board'
    if mac and sys.platform != 'darwin':
        raise SystemExit('Mac board binding requires macOS.')
    checkout = Path(__file__).resolve().parents[4]
    if not (checkout/'app/queue_store.py').is_file() or not (checkout/'always_on.py').is_file():
        raise SystemExit('Run bind from the trusted checkout, not the plugin cache.')
    PREF.mkdir(mode=0o700, exist_ok=True)
    target = {'mac_board': str(checkout)} if mac else str(checkout)
    if sys.argv[1]=='bind-desktop':
        target={'desktop':str(checkout)}
    if binding.exists() and json.loads(binding.read_bytes()) != target:
        raise SystemExit('Already bound. Stop the widget and remove the old checkout.json first.')
    if not binding.exists():
        with binding.open('x', encoding='utf8') as stream:
            json.dump(target, stream)
    print(tr('已绑定','Bound'), checkout)
    raise SystemExit(0)
if not binding.is_file():
    raise SystemExit('Run python -I -B plugins/always/skills/always/switch.py bind from the trusted checkout.')
bound = json.loads(binding.read_bytes())
mac_board = isinstance(bound, dict) and set(bound) == {'mac_board'}
desktop = isinstance(bound,dict) and set(bound)=={'desktop'}
ROOT = Path(bound['desktop'] if desktop else bound['mac_board'] if mac_board else bound).resolve(strict=True)
if desktop:
    runtime=ROOT/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if runtime.is_file() and Path(sys.prefix).resolve()!=(ROOT/'.venv').resolve():
        raise SystemExit(subprocess.call([str(runtime),'-IB','-X','utf8',str(Path(__file__).resolve()),*sys.argv[1:]]))
if any(os.getenv(k) for k in ('ALWAYS_ON_DATA_DIR','ALWAYS_ON_CONFIG','CODEX_QUEUE_CONFIG')):
    raise SystemExit('Use the configured checkout without environment overrides.')
if (ROOT/'site.local.json').exists() and json.loads((ROOT/'site.local.json').read_bytes()).get('legacy_env'):
    raise SystemExit('Unsupported deployment.')
if mac_board:
    if sys.platform != 'darwin' or not (ROOT/'app/macos_board.py').is_file():
        raise SystemExit('Missing macOS board.')
    board = Path.home()/'Library'/'Application Support'/'Always On'/'Mac Board'
    os.environ['ALWAYS_ON_DATA_DIR'] = str(board/'data')
    os.environ['ALWAYS_ON_CONFIG'] = str(board/'config.local.json')
sys.path.insert(0, str(ROOT/'app'))
if desktop:
    import portable, local_heartbeat
    board=portable.configure()
import queue_config
cfg=queue_config.load()
DATA=cfg['data_dir']
DB=DATA/'queue.sqlite3'
if not DB.is_file() or DB.resolve()!=DB:
    raise SystemExit(tr('请先启动队列。','Start the queue before opening controls.'))
URL = 'http://127.0.0.1:'+str(cfg['port'])+'/projects#list'


def health():
    try:
        if desktop:
            return 0 <= time.time()-(DATA/'desktop-heartbeat').stat().st_mtime < 12
        report = json.loads((DATA/'event-scheduler-status.json').read_bytes())
        ago = time.time()-datetime.datetime.fromisoformat(report['at']).timestamp()
        return 0 <= ago < 95 and not report.get('dispatch_error') and report.get('mode')=='event_driven'
    except (OSError, ValueError, KeyError, TypeError):
        return False


def state(full=False):
    c = sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=.65)
    c.row_factory=sqlite3.Row
    try:
        c.execute('BEGIN')
        flags = dict(c.execute('SELECT key,value FROM settings'))
        active = [r[0] for r in c.execute("SELECT title FROM tasks WHERE status='running' UNION ALL SELECT t.title FROM work_phases p JOIN tasks t ON t.id=p.task_id WHERE p.status='running'")]
        latest = c.execute("SELECT title FROM tasks WHERE status='done' ORDER BY updated DESC LIMIT 1").fetchone()
        queued = c.execute("SELECT count(*) FROM tasks WHERE status='queued'").fetchone()[0]
        held = c.execute("SELECT count(*) FROM tasks WHERE status='held'").fetchone()[0]
        paused = flags.get('paused')=='true'
        drain = flags.get('drain_only')=='true'
        out = dict(instance='desktop' if desktop else 'mac-board' if mac_board else 'checkout', enabled=not paused and not drain, paused=paused, drain_only=drain,
                   scheduler=health(), running=active, queued=queued, held=held,
                   last_done=latest[0] if latest else None)
        if desktop:
            out['local_heartbeat']=local_heartbeat.status(DATA/'hourly')
            if full:
                import first_run
                out['local_inspection']=local_heartbeat.desktop_report(DATA)
                out['gmail']=first_run.gmail_report(DATA)
        if full:
            import dispatch_control as dc, queue_store as q
            if (ROOT/'app/first_run.py').is_file():
                import first_run
                if first_run.first(DATA):
                    out['setup_available']=True
            result=dc.current(c,q.now())
            out['ready']=[c.execute('SELECT title FROM tasks WHERE id=?',(i,)).fetchone()[0] for i in result['ready']]
            out['development']=len(result['development'])
        return out
    finally:
        c.close()


def set_mode(on):
    import queue_store as q
    import event_scheduler
    s=state()
    if on and (s['drain_only'] or (not mac_board and not s['scheduler'])):
        raise RuntimeError(tr('收尾保护中','Draining') if s['drain_only'] else tr('调度器待检查','Check service'))
    if s['paused']==on:
        q.mutate('pause',{'paused':not on})
    if on and not mac_board and not desktop:
        event_scheduler.notify()
    s=state()
    if s['paused']==on:
        raise RuntimeError(tr('状态已变化，请复查','State changed'))
    return s


def completed_hours(database, now=None):
    """Local calendar, oldest to newest. Count successful whole-task events."""
    now = now or datetime.datetime.now()
    first = now.date() - datetime.timedelta(days=6)
    cells = [[0] * 24 for _ in range(7)]
    start = datetime.datetime.combine(first, datetime.time()).timestamp()
    from contextlib import closing
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro', uri=True, timeout=.15)) as conn:
        entries = conn.execute(
            "SELECT at FROM events WHERE event='done' AND task IS NOT NULL "
            "AND julianday(at) BETWEEN julianday(?, 'unixepoch') AND julianday(?, 'unixepoch')",
            (start, now.timestamp())).fetchall()
    for stamp, in entries:
        dt = datetime.datetime.fromisoformat(stamp).astimezone()
        offset = (dt.date()-first).days
        if 0 <= offset < 7:
            cells[offset][dt.hour] += 1
    return first, cells


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['on','off','status','show','hide','list','submit','receipt','worktree','remove-clean','setup','install','connect','enable','disable','skip','gmail-receipt','review','widget'])
    p.add_argument('keys',nargs='*')
    args=p.parse_args()
    a=args.action
    if a in ('submit','receipt','worktree','remove-clean'):
        if not desktop or len(args.keys)!=1:raise SystemExit('Requires a desktop binding and one key')
        import queue_store as q
        if a in ('worktree','remove-clean'):
            import task_worktree as wt
            try:
                info=(wt.inspect if a=='worktree' else wt.remove_clean)(q,args.keys[0])
            except (OSError,ValueError,RuntimeError) as exc:
                raise SystemExit(str(exc))
            print(json.dumps(info))
            raise SystemExit(0)
        if a=='submit':
            data=json.loads(sys.stdin.buffer.read(100000))
            tid=portable.submit(q,args.keys[0],data)
            print(json.dumps({'id':tid,'scheduler':health()}))
        else:
            with q.db() as conn:
                row=conn.execute('SELECT status,result FROM tasks WHERE id=?',(args.keys[0],)).fetchone()
                if not row:raise SystemExit('Unknown task')
                print(json.dumps(dict(row),ensure_ascii=False))
        raise SystemExit(0)
    if a in ('setup','install','connect','enable','disable','skip'):
        import direct_setup
        print(json.dumps(direct_setup.run(DATA,a,args.keys)))
        raise SystemExit(0)
    if args.keys:p.error('Unexpected arguments')
    if a=='review':
        if not desktop:raise SystemExit('Requires desktop binding')
        import host_review
        try:
            print(json.dumps(host_review.packet(DATA,ROOT/'docs'/'heartbeat.zh-CN.md'),ensure_ascii=False))
        except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):
            raise SystemExit('Review unavailable. Leave the queue unchanged.')
        raise SystemExit(0)
    if a=='gmail-receipt':
        import personal_channels
        receipt=json.loads(sys.stdin.buffer.read(1024))
        personal_channels.host_receipt(DATA,receipt['sent'],receipt['inbox'])
        print(tr('Gmail 聊天自测回执匹配，后台推送设置未改变。','Gmail host receipt matched. Background delivery unchanged.'))
        raise SystemExit(0)
    if (mac_board or desktop and sys.platform=='darwin') and a in ('show', 'hide', 'widget'):
        marker = board/('hide.flag' if a == 'hide' else 'show.flag')
        marker.touch()
        print(json.dumps(dict(requested=a, mode='desktop' if desktop else 'manual', requires_open_board=True)))
    elif a in ('widget','show','hide'):
        raise SystemExit('Start the macOS desktop service first.')
    else:
        if a in ('on','off'):set_mode(a=='on')
        if a=='hide':(PREF/'hide.flag').touch()
        if a=='list':webbrowser.open(URL)
        print(json.dumps(state(True),ensure_ascii=False))
