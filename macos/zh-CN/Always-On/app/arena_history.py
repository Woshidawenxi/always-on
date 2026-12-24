"""Local feedback ledger. This module never changes installed skills."""
import argparse
import itertools
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from arena_compare import digest, encode, required
from arena_feedback import validate


def identity(value):
    return required(value).strip()


def ingest(db, batch, feedback):
    """Validate against the original batch; store metadata only, never answer text."""
    record = validate(batch, feedback)
    task = identity(record['task_id'])
    scene = identity(record['scene'])
    seen = set()
    choices = {}
    for row in record['results']:
        key = identity(row['id'])
        if key in seen:
            raise ValueError('duplicate skill id')
        seen.add(key)
        if row['outcome'] in ('liked', 'not_selected'):
            choices[key] = [row['outcome'], row['version']]
    if not any(v[0] == 'liked' for v in choices.values()):
        return False
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS arena_votes(
            receipt TEXT PRIMARY KEY, scene TEXT NOT NULL, task TEXT NOT NULL,
            comparison TEXT NOT NULL, choices TEXT NOT NULL)""")
        cursor = db.execute("""INSERT INTO arena_votes VALUES(?,?,?,?,?)
                              ON CONFLICT(receipt) DO NOTHING""",
                            (digest(encode(record)), scene, task, record['comparison_id'],
                             encode(choices).decode()))
    return cursor.rowcount == 1


def report(db):
    """One vote per scene/unordered pair/task. Preserve counterevidence on reruns."""
    groups = {}
    used = {}
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='arena_votes'").fetchone():
        return dict(pairs=[], suggestions=[])
    for receipt, scene, task, comparison, raw in db.execute(
            'SELECT * FROM arena_votes ORDER BY scene,task,receipt'):
        choices = json.loads(raw)
        for skill, (outcome, _) in choices.items():
            if outcome == 'liked':
                used.setdefault(skill,set()).add(scene)
        for a,b in itertools.combinations(sorted(choices),2):
            tasks = groups.setdefault((scene,a,b),{})
            item = tasks.setdefault(task,dict(task_id=task,liked=[],evidence=[]))
            liked = [k for k in (a,b) if choices[k][0]=='liked']
            item['liked'] = sorted(set(item['liked']).union(liked))
            item['evidence'].append(dict(receipt=receipt,comparison_id=comparison,
                                         liked=liked,versions={k:choices[k][1] for k in (a,b)}))
    pairs, suggestions = [], []
    for (scene,a,b),tasks in sorted(groups.items()):
        counts = {k:sum(k in t['liked'] for t in tasks.values()) for k in (a,b)}
        pairs.append(dict(scene=scene,pair=[a,b],joint_tasks=len(tasks),
                          likes=counts,tasks=list(tasks.values())))
        for winner,other in [(a,b),(b,a)]:
            if len(tasks)>=2 and counts[winner]>=2 and counts[other]==0:
                suggestions.append(dict(scene=scene,preferred=winner,review=other,
                    action='review_only',other_liked_scenes=sorted(used.get(other,set())-{scene}),
                    supporting_tasks=[k for k,v in tasks.items() if winner in v['liked']]))
    return dict(pairs=pairs,suggestions=suggestions)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True)
    p.add_argument('--add',nargs=2,metavar=('BATCH','FEEDBACK'))
    args=p.parse_args()
    with closing(sqlite3.connect(args.db,timeout=10)) as db:
        if args.add:
            source,record=[json.loads(Path(f).read_bytes()) for f in args.add]
            ingest(db,source.get('fixture',source),record)
        print(json.dumps(report(db),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
