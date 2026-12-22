"""Bound desktop control for the existing queue."""
import argparse
import ctypes
import datetime
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import webbrowser

import locale
ZH = (os.getenv('ALWAYS_ON_LANG') or locale.getlocale()[0] or 'en').lower().startswith(('zh','chinese'))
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
    print('Bound / 已绑定', checkout)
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
    import portable
    board=portable.configure()
import queue_config
cfg=queue_config.load()
DATA=cfg['data_dir']
DB=DATA/'queue.sqlite3'
if not DB.is_file() or DB.resolve()!=DB:
    raise SystemExit('Start the queue before opening controls. 请先启动队列。')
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


def show():
    if sys.platform!='win32':
        raise SystemExit('The desktop widget requires Windows.')
    import tkinter
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    subprocess.Popen([str(pythonw),'-I','-B',str(Path(__file__).resolve()),'widget'],
                     cwd=str(PREF),creationflags=subprocess.CREATE_NO_WINDOW,
                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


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


def widget():
    import tkinter as tk
    user=ctypes.windll.user32
    user.SetProcessDPIAware()
    guard=sqlite3.connect(PREF/'window.lock',timeout=0,isolation_level=None)
    try:
        guard.execute('BEGIN EXCLUSIVE')
    except sqlite3.OperationalError:
        (PREF/'raise.flag').touch()
        return
    root=tk.Tk()
    root.withdraw()
    root.title(TITLE)
    root.overrideredirect(True)
    root.attributes('-topmost',True)
    root.attributes('-transparentcolor','#fe00ff')
    scale=max(1,root.winfo_fpixels('1i')/96)
    def u(n):return round(n*scale)
    W,H=u(214),u(54)
    c=tk.Canvas(root,width=W,height=H,bg='#fe00ff',highlightthickness=0,bd=0)
    c.pack()
    pos=PREF/'position.json'
    bounds=ctypes.wintypes.RECT()
    user.SystemParametersInfoW(48,0,ctypes.byref(bounds),0)
    def place(x,y):
        x=max(0,min(bounds.right-W,int(x)))
        y=max(0,min(bounds.bottom-H,int(y)))
        root.geometry(f'{W}x{H}+{x}+{y}')
    try:place(*json.loads(pos.read_bytes()))
    except Exception:place(bounds.right-W-u(24),bounds.bottom-H-u(110))
    for flag in ('raise.flag','hide.flag'):
        (PREF/flag).unlink(missing_ok=True)
    def pill(x,y,w,h,color):
        for a in (x,x+w-h):
            c.create_oval(u(a),u(y),u(a+h),u(y+h),fill=color,width=0)
        c.create_rectangle(u(x+h/2),u(y),u(x+w-h/2),u(y+h),fill=color,width=0)
    def label(x,y,text,size,color,bold=False):
        c.create_text(u(x),u(y),text=text,anchor='w',fill=color,
                      font=('Microsoft YaHei UI',-u(size),'bold' if bold else 'normal'))
    last={}
    msg=['',0]
    def paint():
        try:
            s=state()
            last.update(s)
            on=s['enabled']
            line=(tr('暂停 · 在途收尾','Finishing') if s['running'] else tr('已暂停','Paused')) if not on else (
                tr('调度器待检查','Check service') if not s['scheduler'] else tr('执行中 · ','Active · ')+str(len(s['running'])) if s['running'] else tr('已开启 · 等待就绪','On · waiting'))
            if s['drain_only']:line=tr('仅收尾','Draining')
        except Exception:
            line=tr('暂时无法读取','Unavailable')
            on=False
            last.clear()
        if msg[1]>time.time():line=msg[0]
        c.delete('all')
        pill(1,1,212,52,'#112f39')
        c.create_oval(u(13),u(19),u(28),u(34),outline='#75e6bf' if on else '#99abb4',width=u(3))
        label(37,17,'Always On',14,'white',True)
        label(37,36,line,10,'#a8eed8' if on else '#c6d7dc')
        pill(137,15,42,24,'#53d8aa' if on else '#607782')
        x=158 if on else 140
        c.create_oval(u(x),u(18),u(x+18),u(36),fill='white',width=0)
        label(186,25,'⋮',20,'#cce6e4')
    def hide():
        root.withdraw() if desktop else root.destroy()
    def tick():
        if (PREF/'hide.flag').exists():
            (PREF/'hide.flag').unlink(missing_ok=True)
            hide()
            if not desktop:return
        if (PREF/'raise.flag').exists():
            (PREF/'raise.flag').unlink(missing_ok=True)
            root.deiconify()
            root.lift()
        paint()
        root.after(1300,tick)
    def change(on):
        try:set_mode(on)
        except Exception as e:
            msg[:]=[str(e)[:11] if isinstance(e,RuntimeError) else tr('操作失败，请复查','Check status'),time.time()+4]
        paint()
    opened=[None]
    def dismiss(event=None):
        win=opened[0]
        opened[0]=None
        if win is not None and win.winfo_exists():
            win.destroy()
    def menu(e):
        if opened[0]:
            dismiss()
            return
        paint()
        win=opened[0]=tk.Toplevel(root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes('-topmost',True)
        key='#fe00ff'
        win.attributes('-transparentcolor',key)
        wide,high=u(272),u(481)
        box=tk.Canvas(win,width=wide,height=high,bg=key,bd=0,highlightthickness=0)
        box.pack()
        def rounded(x,y,w,h,r,col):
            coords=[x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y]
            return box.create_polygon(*map(u,coords),smooth=True,splinesteps=16,fill=col)
        def txt(x,y,value,size,col,bold=False,anchor='w'):
            return box.create_text(u(x),u(y),anchor=anchor,text=value,fill=col,font=('Microsoft YaHei UI',-u(size),'bold' if bold else 'normal'))
        rounded(0,0,272,481,18,'#31525c')
        rounded(1,1,270,479,17,'#102d38')
        txt(18,22,'Always On',15,'#ffffff',True)
        enabled=last.get('enabled')
        ok=last.get('scheduler')
        state_label=tr('待检查','Check') if not ok else tr('已开启','On') if enabled else tr('已暂停','Paused')
        rounded(189,10,66,24,12,'#174940' if enabled and ok else '#384d58')
        txt(222,22,state_label,11,'#91ebca' if enabled and ok else '#e0e8eb',True,'center')
        rounded(13,44,246,61,10,'#1c404b')
        running=last.get('running') or []
        name=running[0] if running else last.get('last_done')
        txt(24,60,tr('正在执行','Running') if running else tr('最近完成','Last completed'),11,'#93cfca')
        import tkinter.font as tkfont
        font=tkfont.Font(family='Microsoft YaHei UI',size=-u(12))
        name=' '.join((name or tr('暂无任务','No tasks yet')).split())
        short=name
        while short and font.measure(short+'…')>u(220):short=short[:-1]
        box.create_text(u(24),u(84),anchor='w',text=short+('…' if short!=name else ''),font=font,fill='white')
        rounded(13,112,246,146,10,'#183b45')
        now=datetime.datetime.now()
        try:
            first,cells=completed_hours(DB,now)
        except (OSError,sqlite3.Error,ValueError,OverflowError):
            cells=None
        def hint(e=None):
            if not cells:return
            h=int((e.x/scale-42)//8.6) if e else -1
            day=int((e.y/scale-154)//10) if e else -1
            value=default
            if 0<=h<24 and 0<=day<7 and (day<6 or h<=now.hour):
                date=first+datetime.timedelta(days=day)
                n=cells[day][h]
                value=f'{date:%m/%d}   {h:02}:00–{h:02}:59   '+tr(f'完成 {n} 项',f'{n} completed')
            box.itemconfigure(info,text=value)
        if cells is None:
            txt(136,184,tr('完成记录暂不可用','Activity unavailable'),12,'#bdd4da',anchor='center')
        else:
            total=sum(map(sum,cells))
            txt(23,128,tr('近 7 天完成','Completed · 7 days'),11,'#dff9f3',True)
            txt(248,128,tr(f'{total} 项',str(total)),12,'#91ebca',True,'e')
            for h in (0,6,12,18,23):
                txt(46+h*8.6,144,str(h).zfill(2),9,'#9cc1c6',anchor='center')
            for day,row in enumerate(cells):
                y=154+10*day
                txt(28,y+4,(first+datetime.timedelta(days=day)).strftime('%d'),9,'#9cc1c6',anchor='center')
                for hour,n in enumerate(row):
                    color=('#30535d','#1b997c','#34d4a2','#a4f5c4')[min(n,3)]
                    if day==6 and hour>now.hour:color='#102f39'
                    rounded(42+hour*8.6,y,7,8,1.5,color)
            default=tr(f'今天 {sum(cells[-1])} 项  ·  每格 1 小时',f'Today {sum(cells[-1])}  ·  1 hour per cell')
            info=txt(22,240,default,10,'#c2e0de')
            for i,col in enumerate(('#30535d','#1b997c','#34d4a2','#a4f5c4')):
                rounded(209+i*10,236,7,8,1.5,col)
        rows=[('≡',tr('需求列表','Requests'),lambda:webbrowser.open(URL),'↗'),
              ('☷',tr('任务管理','Manage tasks'),lambda:webbrowser.open(URL.split('/projects')[0]+'/manage'),'↗'),
              ('⚙',tr('微信扫码测试','WeChat QR test'),lambda:subprocess.Popen([sys.executable,'-IB',str(ROOT/'app/direct_setup.py'),str(DATA),'connect','wechat']),'↗'),
              ('–',tr('仅隐藏浮窗','Hide widget'),hide,''),
              ('Ⅱ',tr('暂停并退出','Pause and exit'),stop,'')]
        focus=[-1]
        bg=[]
        def mark(i):
            for j,b in enumerate(bg):box.itemconfigure(b,fill=('#254956' if j!=4 else '#533f3e') if i==j else '#102d38')
            focus[0]=i
        def invoke(i):
            if i>=0:
                dismiss()
                rows[i][2]()
        ys=[285,325,365,419,459]
        for i,(ico,text,fn,end) in enumerate(rows):
            y=ys[i]
            bg.append(rounded(10,y-18,252,36,9,'#102d38'))
            txt(29,y,ico,17,'#89e6cc' if i!=4 else '#ffb5a3',True,'center')
            txt(53,y,text,13,'#ecf6f6' if i!=4 else '#ffbcaa')
            txt(241,y,end,15,'#a5c8ce',False,'center')
        box.create_line(u(19),u(392),u(252),u(392),fill='#30505b')
        def hit(e):
            return next((i for i,y in enumerate(ys) if abs(e.y-u(y))<u(18) and u(10)<e.x<u(262)),-1)
        box.bind('<Motion>',lambda e:(mark(hit(e)),hint(e)))
        box.bind('<Leave>',lambda e:(mark(-1),hint()))
        box.bind('<ButtonRelease-1>',lambda e:invoke(hit(e)))
        win.bind('<Down>',lambda e:mark((focus[0]+1)%5))
        win.bind('<Up>',lambda e:mark((focus[0]-1)%5 if focus[0]>=0 else 4))
        win.bind('<Return>',lambda e:invoke(focus[0]))
        win.bind('<Escape>',dismiss)
        win.bind('<FocusOut>',lambda e:win.after(70,lambda:dismiss() if opened[0] is win and win.focus_displayof()!=win else None))
        x=max(0,min(root.winfo_x()+W-wide,bounds.right-wide))
        y=root.winfo_y()+H+u(6)
        if y+high>bounds.bottom:y=max(0,root.winfo_y()-high-u(6))
        win.geometry(f'{wide}x{high}+{x}+{y}')
        win.deiconify()
        win.lift()
        win.focus_force()

    def stop():
        change(False)
        if last.get('paused'):root.destroy()
    drag=[]
    def press(e):
        drag[:]=[e.x_root,e.y_root,root.winfo_x(),root.winfo_y(),False,e.x]
    def move(e):
        if not drag or drag[5]>=u(134):return
        dx=e.x_root-drag[0];dy=e.y_root-drag[1]
        if abs(dx)+abs(dy)>u(4):drag[4]=True
        if drag[4]:place(drag[2]+dx,drag[3]+dy)
    def release(e):
        if not drag:return
        if drag[4]:
            pos.write_text(json.dumps([root.winfo_x(),root.winfo_y()]))
        elif drag[5]>=u(182):menu(e)
        elif last and abs(e.x_root-drag[0])+abs(e.y_root-drag[1])<u(8):
            change(not last['enabled'])
        drag.clear()
    c.bind('<Button-1>',press)
    c.bind('<B1-Motion>',move)
    c.bind('<ButtonRelease-1>',release)
    c.bind('<Button-3>',menu)
    c.configure(cursor='hand2')
    root.protocol('WM_DELETE_WINDOW',stop)
    tick()
    root.deiconify()
    if desktop:
        import server, queue_store as q, threading
        from http.server import ThreadingHTTPServer
        with ThreadingHTTPServer(('127.0.0.1',server.PORT),server.Handler) as http:
            server.first_run.attach(http,q.DATA)
            threading.Thread(target=http.serve_forever,daemon=True).start()
            close=portable.start(q)
            try:root.mainloop()
            finally:
                close()
                http.shutdown()
    else:root.mainloop()


if __name__=='__main__':
    import ctypes.wintypes
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['on','off','status','show','hide','list','submit','receipt','setup','install','connect','enable','disable','skip','gmail-receipt','widget'])
    p.add_argument('keys',nargs='*')
    args=p.parse_args()
    a=args.action
    if a in ('submit','receipt'):
        if not desktop or len(args.keys)!=1:raise SystemExit('Requires a desktop binding and one key')
        import queue_store as q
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
    if a=='gmail-receipt':
        import personal_channels
        receipt=json.loads(sys.stdin.buffer.read(1024))
        personal_channels.host_receipt(DATA,receipt['sent'],receipt['inbox'])
        print('Gmail host receipt matched. Background delivery unchanged.')
        raise SystemExit(0)
    if desktop and sys.platform=='win32' and a in ('show','hide'):
        (PREF/('raise.flag' if a=='show' else 'hide.flag')).touch()
        print(json.dumps(dict(requested=a,scheduler=health())))
    elif (mac_board or desktop and sys.platform=='darwin') and a in ('show', 'hide', 'widget'):
        marker = board/('hide.flag' if a == 'hide' else 'show.flag')
        marker.touch()
        print(json.dumps(dict(requested=a, mode='desktop' if desktop else 'manual', requires_open_board=True)))
    elif a=='widget':
        widget()
    else:
        if a in ('on','off'):set_mode(a=='on')
        if a=='show' or (a=='on' and sys.platform=='win32' and not desktop):show()
        if a=='hide':(PREF/'hide.flag').touch()
        if a=='list':webbrowser.open(URL)
        print(json.dumps(state(True),ensure_ascii=False))
