"""Read-only project grouping and local activity. Never return raw session records."""
from datetime import datetime
from pathlib import Path
from threading import Lock
import json
import sqlite3
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
_cache = {}
_lock = Lock()


def project_rows(snapshot, board):
    labels = {}
    path = ROOT / 'board-labels.local.json'
    if path.is_file():
        labels = json.loads(path.read_bytes())
        if not isinstance(labels, dict):
            raise ValueError('Invalid project labels')
    # Read the project supplied at intake, without exposing adapter settings.
    from queue_store import DATA
    cli = {}
    dbpath = DATA / 'queue.sqlite3'
    if dbpath.is_file():
        with closing(sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runner_requests'").fetchone():
                for key, raw in db.execute('SELECT task,metadata FROM runner_requests'):
                    try:
                        obj = json.loads(raw)
                    except (TypeError, ValueError):
                        continue
                    if isinstance(obj, dict):
                        cli[key] = {k: obj[k].strip() for k in ('project', 'group')
                                    if isinstance(obj.get(k), str) and obj[k].strip()}
    tasks = snapshot['tasks']
    ids = {t['id']: i for i, t in enumerate(tasks, 1)}
    cards = {c['id']: c for c in board['cards']}
    phases = {}
    for stage in snapshot.get('phases', []):
        phases.setdefault(stage['task_id'], []).append(dict(title=stage['id'], state=stage['status']))
    parents = {t.get('parent_id') for t in tasks}
    result = []
    for task in tasks:
        key, title = task['id'], task['title']
        parent = task.get('parent_id')
        meta = {**cli.get(key, {}), **labels.get(key, {})}
        card = cards.get(key, {})
        project = meta.get('project') or labels.get(parent, {}).get('project') or cli.get(parent, {}).get('project') or '本地工作区'
        changed = meta.get('original', title) != title
        pre = task.get('depends_on') or []
        if isinstance(pre, str):
            pre = json.loads(pre)
        stages = phases.get(key, [])
        category = ('accepted' if task['status'] == 'done' else
                    'partial' if any(p['state'] == 'implemented' for p in stages) else 'unshipped')
        result.append(dict(
            id=ids[key], uid=key, parent=ids.get(parent), root=meta.get('root', key in parents),
            project=project, group=meta.get('group') or card.get('area') or '独立需求',
            code=meta.get('code') or card.get('code') or '#'+str(ids[key]),
            title=title if changed else meta.get('title') or title, original=title,
            desc='任务原题已更新，请核对说明。' if changed else meta.get('desc') or
                 str(task.get('prompt', '') or '')[:160] or '暂无补充说明',
            state=task['status'], pre=[ids.get(x, -1) for x in pre], phases=stages,
            category=card.get('category', category), mapTitle=card.get('title', title),
            ready=card.get('ready', []), missing=card.get('missing', [])))
    return result


def _read_usage(path):
    stat = path.stat()
    offset, values, inode = _cache.get(path, (0, {}, stat.st_ino))
    if stat.st_size < offset or stat.st_ino != inode:
        offset, values = 0, {}
    with path.open('rb') as src:
        src.seek(offset)
        while line := src.readline():
            if not line.endswith(b'\n'):
                src.seek(-len(line), 1)
                break
            if b'"token_count"' not in line:
                continue
            try:
                event = json.loads(line)
                p = event['payload']
                if event['type'] != 'event_msg' or p['type'] != 'token_count':
                    continue
                info = p['info']
                n = info['last_token_usage']['total_tokens']
                if type(n) is not int or n < 0:
                    continue
                k = (info.get('total_token_usage') or {}).get('total_tokens') or event['timestamp']
                values.setdefault(k, dict(at=datetime.fromisoformat(event['timestamp']).timestamp(), tokens=n))
            except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
                continue
        _cache[path] = src.tell(), values, stat.st_ino
    return values


def activity(data, site):
    usage = {}
    mode = 'queue'
    bridge = data / 'desktop-dispatch.json'
    if site.get('session_usage') is True and bridge.is_file():
        try:
            from desktop_dispatch import current_history
            from wechat_notices import reply_history
            cfg = json.loads(bridge.read_bytes())
            current = current_history(cfg)
            with _lock:
                for path in sorted(set(reply_history(cfg)) | {current}):
                    if path.is_file():
                        for key, value in _read_usage(path).items():
                            usage.setdefault(key, value)
            mode = 'session'
        except (OSError, KeyError, TypeError, ValueError):
            mode = 'unavailable'
    else:
        journal = data / 'journal' / 'executions.sqlite3'
        if journal.is_file():
            with closing(sqlite3.connect(journal.as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
                for body, in db.execute('select body from runs'):
                    row = json.loads(body)
                    if type(row.get('tokens')) is int and isinstance(row.get('at'), (float, int)):
                        usage[row['id']] = dict(at=row['at'], tokens=row['tokens'])
    events = list(usage.values())
    with closing(sqlite3.connect((data / 'queue.sqlite3').as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
        for at, event in db.execute('select at,event from events'):
            if event.split(':')[0] in ('claimed','done','implementation_phase_claimed',
                                        'implementation_phase_implemented','failed','needs_review'):
                try:
                    events.append(dict(at=datetime.fromisoformat(at).timestamp(), tokens=None))
                except (ValueError, TypeError):
                    continue
    return dict(events=events, mode=mode)
