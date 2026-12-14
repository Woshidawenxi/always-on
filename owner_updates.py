"""Local evidence for owner updates. Never copy arbitrary task text into outgoing mail."""
import json
from queue_profile import SITE
import sqlite3
from contextlib import closing
import re
from collections import defaultdict

OUTCOMES = {'done': '整项完成', 'failed': '执行失败', 'needs_review': '待核对',
            'implementation_phase_implemented': '开发阶段完成，整项未验收',
            'implementation_phase_failed': '开发阶段失败',
            'implementation_phase_needs_review': '开发阶段待核对'}


def questions(state):
    waiting = {t['id'] for t in state['tasks'] if t['status'] == 'waiting_user'}
    return [{k: r[k] for k in ('id','task_id','status')} for r in state.get('questions', [])
            if r['task_id'] in waiting and r['status'] in ('pending','sending','send_uncertain','sent')]


def label(title, fallback):
    # Only stable public product codes. All other titles stay in the local task store.
    m = re.match(SITE.get('code_pattern',r'^([A-Z]+-\d{1,4})\b'), title or '')
    return m[1] if m else fallback


def calendar_facts(root, task, at):
    """Only read fixed, local calendar receipts from the same run as the event."""
    from datetime import datetime
    from pathlib import Path
    if not root or not SITE.get('progress_source'):
        return []
    base = Path(root)/SITE['progress_source']
    def read(name):
        return json.loads((base/name).read_bytes())
    try:
        progress = read('progress.json')
        if progress['task'] != task or progress['state'] != 'needs_review':
            return []
        end = datetime.fromisoformat(progress['updated'])
        if abs((datetime.fromisoformat(at)-end).total_seconds()) > 60:
            return []
        planned = set(read('parity.json')['checks'])
        done = {key for key, value in read('done.json').items() if value[0]=='day'}
        if not planned or not done <= planned or progress['completed']['day'] != len(done):
            return []
        facts = [f'日级首轮补齐 {len(done)}/{len(planned)} 片，还差 {len(planned-done)} 片']
        error = read(SITE.get('depleted','provider-depleted.json')) if (base/SITE.get('depleted','provider-depleted.json')).is_file() else {}
        if error.get('http')==402 and 0 <= (end-datetime.fromisoformat(error['at'])).total_seconds() <= 300:
            facts.append('服务返回 HTTP 402，已停止提交')
        return facts
    except (KeyError, IndexError, OSError, ValueError, TypeError, AttributeError):
        return []


def evidence(queue, key, root=None):
    if not key.isascii() or not key.isdecimal() or len(key)>18:
        return None
    row = queue.execute('''select e.task,e.event,t.title,e.at from events e
                           join tasks t on t.id=e.task where e.id=?''', (int(key),)).fetchone()
    if not row:
        return None
    task, event, title, at = row
    kind, _, phase = event.partition(':')
    if kind not in OUTCOMES:
        return None
    if kind.startswith('implementation_phase_'):
        if not phase:
            return None
        item = queue.execute('select result,status from work_phases where id=? and task_id=?',
                             (phase,task)).fetchone()
        if not item or item[1] != kind.removeprefix('implementation_phase_'):
            return None
    else:
        item = queue.execute('select result,status from tasks where id=?',(task,)).fetchone()
        # Never present a later result as evidence for a stale transition.
        if queue.execute("""select 1 from events where task=? and id>? and event in
                ('claimed','done','failed','needs_review','waiting_quota','cancelled')""",
                (task,int(key))).fetchone() or item[1] in ('cancelled','waiting_user'):
            return None
    status = OUTCOMES[kind]
    summary = [label(title,'任务') + ' · 事件 ' + key, status]
    if kind=='needs_review' and 'progress.json' in (item[0] or ''):
        facts = calendar_facts(root,task,at)
        if facts:
            summary[0] = SITE.get('progress_label','进度')+' · 事件 ' + key
            summary.extend(facts)
    if phase or item[1] == kind:
        result = item[0] or ''
        for pattern, unit in [(r'(\d{1,6})\s*项(?:隔离|相关|回归)?测试通过',' 项测试通过'),
                              (r'新增\s*(\d{1,6})\s*个?节点',' 个新增节点')]:
            match = re.search(pattern,result)
            if match and not re.search(r'(前次|上次|此前|历史|之前|预计|计划|目标|未有|没有)[^。；\n]*$',result[:match.start()]):
                summary.append(match[1]+unit)
        if '未正式入库' in result:
            summary.append('未正式入库')
        if re.search(r'\bHTTP\s*402\b',result):
            summary.append('HTTP 402，服务拒绝计费请求')
        elif re.search(r'\bHTTP\s*429\b',result):
            summary.append('HTTP 429，请求受限')
    return (task, phase), ' · '.join(summary)


def group_events(db, queue, items):
    """One latest outcome per task/phase. Leave claims, cooldowns and watch echoes local."""
    if not items:
        return []
    from queue_config import load
    root=load().get('memory_workbench_dir')
    groups = {}
    for key, in items:
        entry = evidence(queue,key,root)
        if not entry:
            db.execute("update notices set held_reason='本地保留，不单发邮件' where key=? and state='pending' and held_reason=''", (key,))
            continue
        scope, line = entry
        groups.setdefault(scope,[]).append((key,line))
    return list(groups.values())


def explain(state, blocked):
    """Count pending tasks only, grouping identical blockers without double-counting."""
    tasks = {t['id']: t for t in state['tasks']}
    def name(key):
        return label(tasks.get(key,{}).get('title'),key)
    groups = defaultdict(list)
    for key, reasons in blocked.items():
        if tasks.get(key,{}).get('status') != 'queued':
            continue
        causes = tuple(sorted(set(r.split(':',1)[0] + ':' + name(r.split(':',1)[1])
                                if ':' in r else r for r in reasons)))
        groups[causes].append(name(key))
    return [dict(count=len(items),affected=items,blocked_by=list(causes))
            for causes,items in groups.items()]

def inspect_alert(data, code, root=None):
    """Resolve only local event pointers. Never emit prompts, results or question text."""
    def connect(name):
        return closing(sqlite3.connect((data/name).resolve().as_uri()+'?mode=ro',uri=True))
    with connect('queue.sqlite3') as q, connect('wechat-notices.sqlite3') as w:
        q.execute('begin')
        w.execute('begin')
        for db in (q,w):
            if not db.execute("select 1 from sqlite_master where name='problem_mail'").fetchone():
                continue
            row=db.execute('select task,state from problem_mail where id=?',(code,)).fetchone()
            if row:
                break
        else:
            raise ValueError('未登记的通知编号')
        result=dict(id=code,state=row[1],source=row[0],events=[])
        if row[0]!='wechat-digest':
            return result
        for key, in w.execute("select key from notices where held_reason=? order by rowid",('邮件汇总 '+code,)):
            item=evidence(q,key,root)
            if not item:
                continue
            (task,phase),line=item
            at=q.execute('select at from events where id=?',(int(key),)).fetchone()[0]
            result['events'].append(dict(event=key,task_id=task,phase_id=phase,at=at,facts=line))
        return result


if __name__=='__main__':
    from queue_config import load
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--inspect',required=True)
    args=parser.parse_args()
    cfg=load()
    print(json.dumps(inspect_alert(cfg['data_dir'],args.inspect,cfg.get('memory_workbench_dir')),ensure_ascii=False))
