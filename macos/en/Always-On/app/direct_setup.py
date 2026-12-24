"""Host conversation actions. No settings server, browser wizard or credential fields."""
import sys, time, json, os
from pathlib import Path
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
import first_run as f
import connect

MESSAGES={'working':'Preparing WeChat…','challenge':'Send this to the linked WeChat bot',
          'verified':'Code received. Reply ID confirmed.','expired':'Expired. Scan again.',
          'unconfirmed':'Code received. Reply ID missing.','failed':'Disconnected. Please try again.',
          'extra_check':'Extra verification required. Not linked.'}

def display(root):
    def current():
        return connect.snapshot(root)['wechat']
    try:
        import PyQt5
        from PyQt5 import QtWidgets as W,QtCore as C,QtGui as G
    except ImportError:
        return tk_display(current)
    app=W.QApplication([])
    w=W.QLabel()
    w.setWindowTitle('Always On · WeChat QR test')
    w.setMinimumSize(400,410)
    w.setAlignment(C.Qt.AlignCenter)
    w.setWindowFlag(C.Qt.WindowStaysOnTopHint)
    w.setStyleSheet('background:white;color:#06453b;font-size:20px;padding:12px')
    last=None
    def update():
        nonlocal last
        j=current()
        if last!=j:
            last=j
            if j.get('qr'):
                m=j['qr']; n=(len(m)+8)*7
                pix=G.QPixmap(n,n);pix.fill(C.Qt.white)
                pen=G.QPainter(pix)
                for y,row in enumerate(m):
                    for x,on in enumerate(row):
                        if on:pen.fillRect((x+4)*7,(y+4)*7,7,7,C.Qt.black)
                pen.end()
                w.setPixmap(pix)
            else:w.setText(MESSAGES[j['state']]+('<br><br><b style="font-size:36px">'+j['code']+'</b>' if j.get('code') else ''))
            w.adjustSize()
        if j['busy']:C.QTimer.singleShot(300,update)
        else:C.QTimer.singleShot(4000,app.quit)
    update()
    w.show();w.raise_();w.activateWindow()
    app.exec_()

def tk_display(current):
    import tkinter as tk
    w=tk.Tk()
    w.title('Always On · WeChat QR test')
    w.attributes('-topmost',True)
    canvas=tk.Canvas(w,width=410,height=410,bg='white',highlightthickness=0)
    canvas.pack()
    last=None
    def update():
        nonlocal last
        j=current()
        if last!=j:
            last=j
            canvas.delete('all')
            if j.get('qr'):
                m=j['qr'];scale=410//(len(m)+8);pad=(410-scale*len(m))//2
                for y,row in enumerate(m):
                    for x,on in enumerate(row):
                        if on:
                            a,b=pad+x*scale,pad+y*scale
                            canvas.create_rectangle(a,b,a+scale,b+scale,fill='black',outline='')
            else:canvas.create_text(205,205,text=MESSAGES[j['state']]+'\n\n'+j.get('code',''),font=('',16),justify='center',width=375)
        if j['busy']:w.after(300,update)
        else:w.after(4000,w.destroy)
    update()
    w.mainloop()

def run(root,action='setup',keys=()):
    s=f.inspect(root)
    if action=='setup':
        return dict(tools=s['tools'],dependencies=s['dependencies'],channels=list(f.CHANNELS),
                    receipts=list(s['tested']),enabled=s['prefs']['channels'],
                    gmail=f.gmail_report(root),gmail_host_only='gmail-host' in s['tested'] and 'gmail' not in s['tested'],gmail_oauth=s['oauth'],first_run=not s['revision'])
    if action=='skip':
        return f.update(root,dict(action='skip',revision=0)) if not s['revision'] else {'ok':True}
    if not keys or len(keys)!=len(set(keys)):raise ValueError('selection')
    if action in ('enable','disable'):
        if not set(keys)<=set(f.CHANNELS):raise ValueError('channel')
        prefs=dict(s['prefs'],channels=list(s['prefs']['channels']))
        prefs.pop('view')
        if action=='enable':
            for k in keys:
                if not s['tested'].get(k):return {'error':'receipt'}
                if k=='gmail':
                    detail=f.gmail_report(root)
                    if detail['state'] not in ('verified_off','enabled','delivery_unconfirmed'):
                        return {'error':detail['state']}
                if k not in prefs['channels']:prefs['channels'].append(k)
                if k=='feishu':prefs['profile']=s['tested'][k]
                if k=='gmail':prefs['mail']=s['tested'][k]
        else:prefs['channels']=[k for k in prefs['channels'] if k not in keys]
        return f.update(root,dict(action='save',prefs=prefs,revision=s['revision']))
    if action not in ('install','connect') or not set(keys)<=set(f.TOOLS).union(f.CHANNELS if action=='connect' else ()):
        raise ValueError('action')
    out={}
    for k in keys:
        connect.start(root,dict(action=action,key=k,confirm=True))
        if k=='wechat':
            display(root)
            if connect.snapshot(root)[k]['busy']:
                out[k]='closed'
                break
        while connect.snapshot(root)[k]['busy']:time.sleep(.3)
        out[k]=connect.snapshot(root)[k]['state']
    return out

if __name__=='__main__':
    root=Path(sys.argv[1]).resolve(strict=True)
    if not (root/'queue.sqlite3').is_file():raise SystemExit('No queue')
    print(json.dumps(run(root,*([sys.argv[2],sys.argv[3:]] if len(sys.argv)>2 else []))))
