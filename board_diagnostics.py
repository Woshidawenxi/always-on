"""Read-only projections. Browser refresh must never tick the dispatcher."""
import json
from queue_recovery import deps
import sqlite3
from contextlib import closing
from dispatch_control import analyze


def routes(snapshot, health):
    tasks = {t['id']:t for t in snapshot['tasks']}
    result = {}
    for key, reasons in health['blocked'].items():
        if key not in tasks:
            phase=next((p for p in snapshot['phases'] if p['id']==key),None)
            if phase:
                result[key]=[]
                for reason in reasons:
                    target=reason.partition(':')[2]
                    if target.startswith('phase:'):target=target[6:]
                    path=[key]
                    if reason.startswith('parent:'):path.append(target)
                    elif target:
                        todo=[(phase,path)]
                        seen={key}
                        for node,chain in todo:
                            for dep in deps(node):
                                typed='task_id' in node and dep.startswith('phase:')
                                name=dep[6:] if typed else dep
                                if name in seen:continue
                                seen.add(name)
                                if name==target:path=chain+[name];break
                                other=next((p for p in snapshot['phases'] if p['id']==name),None) if typed else tasks.get(name)
                                if other and other['status'] not in ('done','implemented'):
                                    todo.append((other,chain+[name]))
                            if len(path)>1:break
                    result[key].append(dict(reason=reason,path=path))
            continue
        # Shortest unfinished path per cause. Sharing a dependency never doubles counts.
        paths = {key:[key]}
        todo = [key]
        for item in todo:
            if item not in tasks or tasks[item]['status']=='done':
                continue
            for dep in deps(tasks[item]):
                if dep not in paths:
                    paths[dep] = paths[item]+[dep]
                    todo.append(dep)
        result[key] = [dict(reason=r, path=paths.get(r.partition(':')[2],[key]))
                       for r in reasons]
    return result


def collect(q,s):
    def read(name):
        try:
            obj = json.loads((q.DATA/name).read_bytes())
            return obj if isinstance(obj,dict) else {}
        except (ValueError,OSError):
            return {}
    last = read('dispatch-health.json')
    service = read('event-scheduler-status.json')
    live = analyze(s,q.now())
    with q.db() as db:
        events = [dict(row) for row in db.execute("""SELECT task,at,event FROM events
          WHERE event LIKE 'cancelled:%' OR event LIKE 'dependency_review:%' OR event IN ('done','claimed','held','cancelled','failed','needs_review')
          OR event LIKE 'dispatch_diagnostic:%' OR event LIKE 'implementation_phase_%'
          ORDER BY id DESC LIMIT 30""")]
        outbox = [dict(row) for row in db.execute("""SELECT state,count(*) AS n,min(created) AS oldest
          FROM dispatch_outbox WHERE state NOT IN ('execution_started','superseded')
          GROUP BY state""")]
        mail={}
        if db.execute("select 1 from sqlite_master where name='problem_mail'").fetchone():
            mail=dict(db.execute("select state,count(*) from problem_mail where task in ('wechat-digest','wechat-relay') group by state"))
        worker_reviews=db.execute("select count(*) from dispatch_outbox where id like 'worker-result:%' and state='pending'").fetchone()[0]
    notices = None
    try:
        uri=(q.DATA/'wechat-notices.sqlite3').resolve().as_uri()+'?mode=ro'
        with closing(sqlite3.connect(uri,uri=True,timeout=.25)) as c:
            notices = {k:n for k,n in c.execute("""SELECT state,count(*) FROM notices
              WHERE state!='accepted' OR length(trim(receipt))>2 GROUP BY state""")}
            notices['errors']=c.execute("SELECT count(*) FROM notices WHERE state='pending' AND error!=''").fetchone()[0]
            if 'held_reason' in {r[1] for r in c.execute('pragma table_info(notices)')}:
                notices['held']=c.execute("select count(*) from notices where state='pending' and held_reason!=''").fetchone()[0]
                notices['waiting']=notices.get('pending',0)-notices['held']
                notices['errors']=c.execute("select count(*) from notices where state='pending' and held_reason='' and error!=''").fetchone()[0]
                notices['digest_items']=c.execute("select count(*) from notices where state='pending' and held_reason like '邮件汇总 %'").fetchone()[0]
                notices['local_only']=notices['held']-notices['digest_items']
                if c.execute("select 1 from sqlite_master where name='problem_mail'").fetchone():
                    for state,n in c.execute("select state,count(*) from problem_mail group by state"):
                        mail[state]=mail.get(state,0)+n
                notices['mail']=mail
                notices['blocked']=bool(c.execute("select 1 from channel_block").fetchone())
                check=c.execute("select check_at,failures,last_error from relay_guard").fetchone()
                if check:notices.update(checked=check[0],failures=check[1],reason=check[2])
    except sqlite3.Error:
        pass
    return dict(summary=live['summary'],paths=routes(s,live),ready=live['ready'],development=live['development'],
                matched=live['signature']==last.get('signature'),
                last={**{k:last.get(k) for k in ('idle','notice','import_error','at')},
              'notice':last.get('notice') if live['signature']==last.get('signature') else '状态变化，已重新计算'},
                service={k:service.get(k) for k in ('at','watchdog_error','dispatch_error','pending_outbox','transport')},
                events=events,outbox=outbox,notices=notices,worker_reviews=worker_reviews)
