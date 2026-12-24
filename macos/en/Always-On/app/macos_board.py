"""Qt macOS canvas for the original 214x54 switch and 272x481 menu."""
import os,sys,datetime,sqlite3,json,threading,subprocess,time
from pathlib import Path
from contextlib import closing
base=Path(__file__).resolve().parent
if sys.platform != 'darwin':
    raise SystemExit("This optional desktop launcher requires macOS.")
# Keep this manual board separate from any installed scheduler.
pref = Path.home() / 'Library' / 'Application Support' / 'Always On' / 'Mac Board'
pref.mkdir(mode=0o700, parents=True, exist_ok=True)
os.environ['ALWAYS_ON_DATA_DIR'] = str(pref / 'data')
for key in ('ALWAYS_ON_CONFIG', 'CODEX_QUEUE_CONFIG'):
    os.environ[key] = str(pref / 'config.local.json')
sys.path.insert(0, str(base))
import portable, local_heartbeat
desktop=sys.argv[1:]==['--desktop']
if desktop:pref=portable.configure()
import queue_store as q
import PyQt5
plugins = Path(PyQt5.__file__).parent / "Qt5" / "plugins"
if plugins.is_dir():
    os.environ["QT_PLUGIN_PATH"] = str(plugins)
from PyQt5 import QtWidgets as W,QtGui as G,QtCore as C
from PyQt5.QtCore import Qt
import server
import mac_brand
import cli
import dispatch_control
import shutil

# Only requests explicitly confirmed since this window opened are eligible.
approvals = {}
if __name__ == '__main__' and sys.argv[1:] == ['--codex']:
    if not shutil.which('codex'):
        raise SystemExit('Codex CLI unavailable. Start without --codex for manual mode.')
    server.CODEX_ENABLED = True
    server.FOREGROUND_APPROVALS = approvals

from http.server import ThreadingHTTPServer
URL='http://127.0.0.1:'+str(server.PORT)
pos=pref/'position.json'
def browser(path):
    return subprocess.Popen(['/usr/bin/open',URL+path])
def data():
    with closing(sqlite3.connect((q.DATA/'queue.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        db.execute('BEGIN')
        flags=dict(db.execute('select key,value from settings'))
        latest=db.execute("select title from tasks where status='done' order by updated desc limit 1").fetchone()
        running=[x[0] for x in db.execute("select title from tasks where status='running'")]
        queued=list(db.execute("select id,title,prompt from tasks where status='queued' order by source_rank,position,id"))
        allowed={r['id'] for r in queued if approvals.get(r['id'])==(r['title'],r['prompt'])}
        if desktop:allowed=set(portable.approved(db))
        waiting=[r['title'] for r in queued if r['id'] not in allowed]
        ready=allowed.intersection(dispatch_control.current(db,q.now())['ready']) if allowed else set()
        return (flags.get('paused')=='false' and flags.get('drain_only','false')=='false',running,latest[0] if latest else 'No tasks yet',waiting,len(ready),len(allowed))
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

def color(c):return G.QColor(c)
def paint(p,x,y,w,h,r,c):
    p.setPen(Qt.NoPen);p.setBrush(color(c));p.drawRoundedRect(C.QRectF(x,y,w,h),r,r)
def label(p,x,y,s,size,c,bold=False,anchor='w'):
    f=G.QFont('PingFang SC');f.setPixelSize(size);f.setBold(bold);p.setFont(f);p.setPen(color(c))
    fm=G.QFontMetricsF(f);dx={'w':0,'center':.5,'e':1}[anchor]*fm.horizontalAdvance(s)
    p.drawText(C.QPointF(x-dx,y+(fm.ascent()-fm.descent())/2),s)
class Surface(W.QWidget):
    def __init__(self,w,h,popup=False):
        super().__init__(None,(Qt.Popup if popup else Qt.Tool)|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground);self.setAutoFillBackground(False)
        self.setFixedSize(w,h);self.setCursor(Qt.PointingHandCursor)
    def painter(self):
        p=G.QPainter(self);p.setCompositionMode(G.QPainter.CompositionMode_Source);p.fillRect(self.rect(),Qt.transparent);p.setCompositionMode(G.QPainter.CompositionMode_SourceOver);p.setRenderHint(G.QPainter.Antialiasing);return p
    def place(self,x,y):
        a=(W.QApplication.screenAt(C.QPoint(x+80,y+25)) or W.QApplication.primaryScreen()).availableGeometry()
        self.move(max(a.left(),min(x,a.right()-self.width())),max(a.top(),min(y,a.bottom()-self.height())))
class Switch(Surface):
    def __init__(self):
        super().__init__(214,54);self.setWindowTitle('Always On');self.setAttribute(Qt.WA_MacAlwaysShowToolWindow,True);self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setToolTip('Only new tasks in this local queue')
        self.drag=None;self.menu=None;self.worker=None;self.serving=False
        a=W.QApplication.primaryScreen().availableGeometry()
        try:self.place(*json.loads(pos.read_bytes()))
        except Exception:self.place(a.right()-238,a.bottom()-164)
        self.tick();self.timer=C.QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(1300)
    def recover(self):
        a=W.QApplication.primaryScreen().availableGeometry()
        self.move(a.right()-self.width()-32,a.top()+52)
        self.showNormal()
        self.raise_()
        print("RESTORED", self.geometry().getRect(), "screen", a.getRect(), flush=True)
    def tick(self):
        try:
            marker=pref/'restore.flag'
            if marker.is_file():
                marker.unlink()
                self.recover()
        except OSError:
            pass
        flags = [pref / 'hide.flag', pref / 'show.flag']
        try:
            pending = [(flag.stat().st_mtime_ns, flag) for flag in flags if flag.is_file()]
            if pending:
                self.setVisible(max(pending)[1] == flags[1])
                for _, flag in pending:
                    flag.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            self.on,self.running,self.latest,self.waiting,self.pending,allowed=data()
            if desktop and self.serving and not getattr(self,'worker_alive',lambda:False)():self.line='Worker offline'
            elif self.running:self.line='Running · '+str(len(self.running)) if self.on else 'Draining'
            elif not self.on:self.line='Paused'
            elif self.pending:self.line=f'Queued · {self.pending}'
            elif allowed:self.line='Waiting'
            elif self.waiting:self.line=f'Review · {len(self.waiting)}'
            elif desktop:self.line='Idle · Auto'
            else:self.line='Idle · Codex CLI' if server.CODEX_ENABLED else 'Idle · Manual'
            if (not desktop and self.serving and self.on and self.pending and not self.running
                    and (self.worker is None or not self.worker.is_alive())):
                self.worker=threading.Thread(target=cli.run_one,args=('codex',),
                                             kwargs={'admitted':approvals.copy()},daemon=False)
                self.worker.start()
        except sqlite3.Error:
            self.on=False;self.running=[];self.latest='';self.waiting=[];self.pending=0
            self.line='Unavailable'
        self.update()
    def paintEvent(self,e):
        p=self.painter();on=self.on
        paint(p,1,1,212,52,26,'#112f39')
        mac_brand.ring(p,23,27,29,on)
        label(p,44,17,'Always On',14,'white',True);label(p,44,36,self.line,10,'#a8eed8' if on else '#c6d7dc')
        paint(p,137,15,42,24,12,'#53d8aa' if on else '#607782');paint(p,158 if on else 140,18,18,18,9,'white')
        for y in (20,26,32):paint(p,191,y,2,2,1,'#cce6e4')
        p.end()
    def mousePressEvent(self,e):
        self.drag=(e.globalPos(),self.pos(),e.x())
    def mouseMoveEvent(self,e):
        if self.drag and self.drag[2]<134:
            point=self.drag[1]+e.globalPos()-self.drag[0];self.place(point.x(),point.y())
    def mouseReleaseEvent(self,e):
        if not self.drag:return
        start,_,x=self.drag;self.drag=None
        if (start-e.globalPos()).manhattanLength()>4:
            pos.write_text(json.dumps([self.x(),self.y()]));return
        if x>=182 or e.button()==Qt.RightButton:self.popup();return
        if x<41:browser('/records');return
        self.toggle()
    def toggle(self,exiting=False):
        if self.on and W.QMessageBox.question(self,'Always On','Pause local dispatch? Existing jobs keep their current safeguards.',W.QMessageBox.Yes|W.QMessageBox.Cancel,W.QMessageBox.Cancel)!=W.QMessageBox.Yes:return
        if self.on or not exiting:
            q.mutate('pause',dict(paused=self.on));self.tick()
        if exiting:self.serving=False;W.QApplication.quit()
    def popup(self):
        self.tick();self.menu=Menu(self)
        a=self.screen().availableGeometry()
        x,y=self.x(),self.y()
        if y+504<=a.bottom():self.menu.place(x-58,y+62)
        elif y-449>=a.top():self.menu.place(x-58,y-449)
        else:self.menu.place(x-280 if x-280>=a.left() else x+222,y-190)
        target=self.menu.pos()
        self.menu.show();self.menu.activateWindow();self.menu.setFocus()
        menu=self.menu
        def align():
            if menu.isVisible() and menu.geometry().intersects(self.geometry()):
                menu.move(target)
        C.QTimer.singleShot(0,align)
class Menu(Surface):
    ys=[285,325,365,419,459]
    def __init__(self,sw):
        super().__init__(272,481,True);self.sw=sw;self.setMouseTracking(True);self.sel=-1;self.hint=''
        self.sw.timer.timeout.connect(self.update)
        self.first,self.cells=completed_hours(q.DATA/'queue.sqlite3')
    def paintEvent(self,e):
        p=self.painter();on=self.sw.on
        paint(p,0,0,272,481,18,'#31525c');paint(p,1,1,270,479,17,'#102d38')
        waiting=getattr(self.sw,'waiting',[])
        pending=getattr(self.sw,'pending',0)
        running=self.sw.running
        if running:badge='Running' if on else 'Draining'
        elif self.sw.line=='Unavailable':badge='Unknown'
        elif not on:badge='Paused'
        elif pending:badge='Queued'
        else:badge='Idle'
        mac_brand.ring(p,25,22,19)
        label(p,42,22,'Always On',15,'white',True)
        paint(p,161,10,97,24,12,'#174940' if on else '#384d58')
        label(p,209.5,22,badge,11,'#91ebca' if on else '#e0e8eb',True,'center')
        paint(p,13,44,246,61,10,'#1c404b')
        if running:heading='Current task';name=running[0]
        elif waiting and not pending:heading=f'Review · {len(waiting)}';name=waiting[0]
        else:heading='Last completed';name=self.sw.latest
        label(p,24,60,heading,11,'#ffcf88' if heading.startswith('Review') else '#93cfca')
        if self.sw.line!='Unavailable':
            label(p,248,60,f'{len(running)} running',11,'#dcefeb',False,'e')
        name=' '.join(name.split())
        f=G.QFont('PingFang SC');f.setPixelSize(12)
        label(p,24,84,G.QFontMetrics(f).elidedText(name,Qt.ElideRight,220),12,'white')
        paint(p,13,112,246,146,10,'#183b45')
        label(p,23,128,'Done in last 7 days',11,'#dff9f3',True);label(p,248,128,str(sum(map(sum,self.cells)))+'',12,'#91ebca',True,'e')
        for h in (0,6,12,18,23):label(p,46+h*8.6,144,str(h).zfill(2),9,'#9cc1c6',False,'center')
        colors=('#30535d','#1b997c','#34d4a2','#a4f5c4')
        for day,row in enumerate(self.cells):
            y=154+10*day;label(p,28,y+4,(self.first+datetime.timedelta(days=day)).strftime('%d'),9,'#9cc1c6',False,'center')
            for hour,n in enumerate(row):paint(p,42+hour*8.6,y,7,8,1.5,colors[min(3,n)] if day<6 or hour<=datetime.datetime.now().hour else '#102f39')
        label(p,22,240,self.hint or f'Today {sum(self.cells[-1])}  ·  '+(local_heartbeat.label(q.DATA/'hourly',True) if desktop else 'Manual queue'),10,'#c2e0de')
        for i,c in enumerate(colors):paint(p,209+i*10,236,7,8,1.5,c)
        for i,(ico,text) in enumerate(zip('≡☷⚙–Ⅱ',['Requests','Task manager','Test WeChat QR','Hide widget','Pause and quit'])):
            y=self.ys[i]
            if self.sel==i:paint(p,10,y-18,252,36,9,'#254956' if i!=4 else '#533f3e')
            label(p,29,y,ico,17,'#89e6cc' if i!=4 else '#ffb5a3',True,'center');label(p,53,y,text,13,'#ecf6f6' if i!=4 else '#ffbcaa')
            if i<3:label(p,241,y,'↗',15,'#a5c8ce',False,'center')
        paint(p,19,392,233,1,0,'#30505b');p.end()
    def mouseMoveEvent(self,e):
        self.sel=next((i for i,y in enumerate(self.ys) if abs(e.y()-y)<18 and 10<e.x()<262),-1)
        h=int((e.x()-42)//8.6);d=(e.y()-154)//10
        self.hint=f'{self.first+datetime.timedelta(days=d):%m/%d}   {h:02d}:00–{h:02d}:59   Completed {self.cells[d][h]}' if 0<=h<24 and 0<=d<7 else ''
        self.update()
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:self.close()
        elif e.key() in (Qt.Key_Down,Qt.Key_Up):self.sel=(self.sel+(1 if e.key()==Qt.Key_Down else -1))%5;self.update()
        elif e.key()==Qt.Key_Return:self.invoke()
    def mouseReleaseEvent(self,e):self.mouseMoveEvent(e);self.invoke()
    def invoke(self):
        if self.sel<0:return
        self.close()
        if self.sel<2:browser(['/projects#list','/manage'][self.sel])
        elif self.sel==2:
            if globals().get('snapshot'):return
            if not hasattr(self.sw,'qr') or self.sw.qr.poll() is not None:
                self.sw.qr=subprocess.Popen([sys.executable,'-IB',str(Path(server.__file__).with_name('direct_setup.py')),str(q.DATA),'connect','wechat'])
        elif self.sel==3:self.sw.hide()
        else:self.sw.toggle(True)
class App(W.QApplication):
    def event(self,e):
        if e.type()==C.QEvent.ApplicationActivate and 'sw' in globals() and sw.isHidden():sw.recover()
        return super().event(e)
app=App(['Always On']);app.setQuitOnLastWindowClosed(False)
mac_brand.install(app)
if __name__=='__main__':
    with q.db() as db:
        db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('paused','true')")
    sw=Switch()
    try:
        listener = ThreadingHTTPServer(('127.0.0.1',server.PORT),server.Handler)
    except OSError as error:
        W.QMessageBox.critical(sw, 'Always On', str(error))
        sys.exit(1)
    with listener as http:
        server.first_run.attach(http,q.DATA)
        threading.Thread(target=http.serve_forever,daemon=True).start()
        sw.serving=True;sw.show();sw.raise_()
        C.QTimer.singleShot(1500,lambda:print("WINDOW",sw.isVisible(),sw.windowHandle().isExposed(),sw.geometry().getRect(),sw.testAttribute(Qt.WA_MacAlwaysShowToolWindow),flush=True))
        C.QTimer.singleShot(500,lambda:print('READY',server.PORT,sw.isVisible(),sw.line,flush=True))
        if desktop:
            close_worker=portable.start(q)
            sw.worker_alive=close_worker.alive
            sw.tick()
        else:C.QTimer.singleShot(750,lambda:browser('/projects#list'))
        try:app.exec_()
        finally:
            if desktop:close_worker()
            http.shutdown()
