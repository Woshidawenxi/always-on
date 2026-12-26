"""Command line for the same queue used by the dashboard and the desktop host."""
import argparse, datetime, json, os, threading, time, sqlite3
from pathlib import Path


def run_one(mode, *, admitted=None):
    import queue_store as q
    if mode=='desktop':
        import desktop_resume
        with desktop_resume.ownership(q.DATA) as owned:
            if not owned:return 'busy'
            return _run_one(q,mode,admitted,desktop_resume)
    return _run_one(q,mode,admitted,None)


def _run_one(q, mode, admitted, desktop):
    import dispatch_control as dc
    import execution_log as journal
    import runner_adapters as adapters
    state=q.snapshot()
    ready=dc.analyze(state,q.now())['ready']
    if admitted is not None:
        ready=[key for key in ready if key in admitted]
    if not ready:return 'idle'
    target=ready[0]
    props={}
    def authorized(db,row):
        candidates=dc.current(db,q.now())['ready']
        if admitted is not None:
            if admitted.get(target)!=(row['title'],row['prompt']):return False
            candidates=[key for key in candidates if key in admitted]
        if candidates[:1]!=[target] or row['kind']!='task':return False
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='runner_requests'").fetchone():return False
        info=db.execute("SELECT metadata FROM runner_requests WHERE task=?",(target,)).fetchone()
        if not info:return False
        props.update(json.loads(info[0]))
        if props['adapter']!=mode:return False
        if mode=='desktop':
            import portable
            if admitted is None or target not in portable.approved(db):return False
        if mode=='external':adapters.check_alias(props['runner'])
        return True
    claim=q.claim(target,guard=authorized,on_claim=desktop.register if desktop else None)
    if claim['state']!='claimed':return claim['state']
    task=claim['task']
    lease=task['lease']
    if claim.get('intake_review'):
        q.finish(target,lease,'needs_review','请先核对相似任务。未调用执行器。')
        return 'needs_review'
    if desktop:
        return desktop.execute(q,task,props)
    root=q.DATA/'journal'
    ctx=row=None
    try:
        prompt=task['prompt']
        row=journal.start(root,target,prompt,props['runner'] or mode,project=props['project'],requirement=task['title'],group=props['group'])
        ctx=journal.active.set((root,row))
        result,tokens=adapters.external(prompt,props['runner']) if mode=='external' else adapters.adapter(mode)(prompt)
        journal.finish(root,row,'awaiting_commit',result,tokens)
        q.finish(target,lease,'done',result)
    except Exception as exc:
        try:q.finish(target,lease,'needs_review','执行或回执需核对 · '+type(exc).__name__)
        except ValueError:pass
        if row:journal.finish(root,row,'review',error=type(exc).__name__)
        return 'needs_review'
    finally:
        if ctx is not None:journal.active.reset(ctx)
    journal.finish(root,row,'done',result,tokens,acceptance='已结算，业务验收另核')
    return 'done'


def main():
    import feishu,runner_adapters
    p=argparse.ArgumentParser(prog='always-on')
    p.add_argument('--home',type=Path,help='Dedicated data directory')
    p.add_argument('--adapter',choices=['fixture','codex','external'],help='Opt in to explicitly tagged tasks')
    commands=p.add_subparsers(dest='cmd',required=True)
    web=commands.add_parser('serve')
    web.add_argument('--open',action='store_true')
    web.add_argument('--port',type=int)
    web.add_argument('--external-inbox',action='store_true')
    for k in ['work','notify']:commands.add_parser(k).add_argument('--once',action='store_true')
    for k in ['pause','resume','inspect','check']:commands.add_parser(k)
    for k in ['cancel','retry']:
        sub=commands.add_parser(k)
        sub.add_argument('id')
        sub.add_argument('--reason',required=True)
        if k=='retry':sub.add_argument('--no-checkpoint-reviewed',action='store_true',required=True)
    add=commands.add_parser('add')
    add.add_argument('title')
    add.add_argument('--after',action='append')
    add.add_argument('--delay',type=int,default=0)
    add.add_argument('--request-id')
    for f in ['runner','project','group','description']:add.add_argument('--'+f,default='')
    feishu.parser(commands)
    a=p.parse_args()
    if a.home:
        os.environ['ALWAYS_ON_DATA_DIR']=str(a.home.expanduser().resolve())
    import queue_store as q, event_scheduler as es, watchdog, local_inbox
    if (q.DATA/'work.db').is_file() and not (q.DATA/'queue.sqlite3').is_file():
        p.error('Legacy workspace detected. Preserve it and choose a fresh --home.')
    q.snapshot()
    watchdog.init(es.Broker(q.DATA/'queue.sqlite3'))
    if a.cmd=='add':
        if a.delay<0:p.error('delay must be non-negative')
        if a.runner and a.adapter!='external':p.error('runner requires external mode')
        if a.adapter=='external':
            a.runner=a.runner or 'default'
            runner_adapters.check_alias(a.runner)
        meta=dict(adapter=a.adapter,runner=a.runner,project=a.project,group=a.group,delay=a.delay)
        at=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(seconds=a.delay)).isoformat() if a.delay else None
        print(q.add(a.title,a.title+('\n\n'+a.description if a.description else ''),external_id=a.request_id,
              depends_on=a.after or [],not_before=at,runner_request=meta))
    elif a.cmd=='feishu':return feishu.command(q.DATA,a)
    elif a.cmd=='pause':q.mutate('pause',{'paused':True})
    elif a.cmd=='resume':q.mutate('pause',{'paused':False})
    elif a.cmd=='cancel':q.cancel(a.id,a.reason)
    elif a.cmd=='retry':q.recover(a.id,dict(decision='verified_continue',reason=a.reason,no_checkpoint_reviewed=True))
    elif a.cmd=='inspect':
        import dispatch_control
        s=q.snapshot()
        print(json.dumps({'health':dispatch_control.analyze(s,q.now()),'tasks':[{k:t[k] for k in ('id','status','title')} for t in s['tasks']]},ensure_ascii=False))
    elif a.cmd=='check':
        import heartbeat_check as h
        with h.exclusive():print(json.dumps(h.run(False),ensure_ascii=False))
    elif a.cmd=='notify':
        while True:
            print(local_inbox.sync(q.DATA),flush=True)
            if a.once:break
            time.sleep(10)
    else:
        if a.cmd=='work' and not a.adapter:p.error('work requires --adapter')
        if a.adapter and (q.DATA/'desktop-dispatch.json').exists():p.error('Do not compete with a configured desktop host')
        if a.cmd=='work' and a.once:
            print(run_one(a.adapter))
            return
        http=None
        if a.cmd=='serve':
            import server
            if a.port is not None:
                if not 1024<=a.port<=65535:p.error('Invalid port')
                server.PORT=a.port
                server.ORIGIN=f'http://127.0.0.1:{a.port}'
            server.CODEX_ENABLED = a.adapter == 'codex'
            http=server.LocalQueueServer(('127.0.0.1',server.PORT),server.Handler)
            threading.Thread(target=http.serve_forever,daemon=True).start()
            print(server.ORIGIN,flush=True)
            if a.open:
                import webbrowser
                webbrowser.open(server.ORIGIN)
        active=None
        def on_ready():
            nonlocal active
            if http and not a.external_inbox:
                try:local_inbox.sync(q.DATA)
                except (OSError,sqlite3.Error):pass
            if not a.adapter or (active and active.is_alive()):return
            import dispatch_control
            if not dispatch_control.analyze(q.snapshot(),q.now())['ready']:return
            def work():
                nonlocal active
                outcome=None
                try:outcome=run_one(a.adapter)
                finally:
                    active=None
                    if outcome in ('done','needs_review'):es.notify()
            active=threading.Thread(target=work)
            active.start()
        try:es.serve(on_ready=on_ready)
        finally:
            if http:http.shutdown();http.server_close()

if __name__=='__main__':main()
