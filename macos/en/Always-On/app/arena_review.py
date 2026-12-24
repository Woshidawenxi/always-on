"""evidence-bound decisions and reversible Arena routing policy."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from arena_compare import digest, encode
from arena_history import report
from skill_selection import route


def registry(matches):
    items={}
    for m in matches:
        key=m['id']
        if not isinstance(key,str) or not key.strip() or key!=key.strip() or key in items:
            raise ValueError('invalid registry key')
        items[key]=m
    return items


def decisions(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='arena_reviews'").fetchone():
        return []
    return [dict(zip(('token','scene','skill','action'),row)) for row in db.execute(
        'SELECT token,scene,skill,action FROM arena_reviews ORDER BY seq')]


def policy(db):
    disabled=set()
    lowered=set()
    removed=set()
    for r in decisions(db):
        k=r['skill']
        pair=(r['scene'],k)
        if r['action']=='disable':disabled.add(k)
        elif r['action']=='remove':removed.add(k)
        elif r['action']=='lower':lowered.add(pair)
        elif r['action']=='restore':
            disabled.discard(k)
            removed.discard(k)
            lowered={x for x in lowered if x[1]!=k}
    return disabled,lowered,removed


def select(db,scene,matches,requested=()):
    """An explicit request may override ranking, never a disabled registration."""
    disabled,lowered,removed=policy(db)
    choices=[m for k,m in registry(matches).items() if k not in disabled|removed]
    if not requested:
        primary=[m for m in choices if (scene,m['id']) not in lowered]
        if any(m['scenes'].get(scene) for m in primary):
            choices=primary
    return route(scene,choices,requested)


def cards(db,matches):
    data=report(db)
    index=registry(matches)
    history=decisions(db)
    disabled,lowered,removed=policy(db)
    result=[]
    for s in data['suggestions']:
        key,scene,winner=s['review'],s['scene'],s['preferred']
        if key not in index or winner not in index or {key,winner} & (disabled|removed):
            continue
        if (scene,key) in lowered or (scene,winner) in lowered:continue
        pair=next(p for p in data['pairs'] if p['scene']==scene and set(p['pair'])=={key,winner})
        card=dict(**s, tasks=pair['tasks'],version=index[key]['version'],
                  other_uses={k:v for k,v in index[key]['scenes'].items() if k!=scene},
                  preferred_version=index[winner]['version'])
        token=digest(encode(card))
        if not any(r['token']==token for r in history):
            result.append(dict(**card,token=token))
    return result


def save(db,token,scene,key,action):
    db.execute("""CREATE TABLE IF NOT EXISTS arena_reviews(
        seq INTEGER PRIMARY KEY,token TEXT UNIQUE,scene TEXT,skill TEXT,action TEXT,
        recorded_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    db.execute('INSERT INTO arena_reviews(token,scene,skill,action) VALUES(?,?,?,?)',
               (token,scene,key,action))


def apply(db,matches,choice,*,confirm=None):
    """Remove only from Arena selection. Never delete any directories."""
    with db:
        db.execute('BEGIN IMMEDIATE')
        card=next((c for c in cards(db,matches) if c['token']==choice['token']),None)
        if not card:raise ValueError('expired or already reviewed')
        key=card['review']
        action=choice['action']
        if action not in ('keep','lower','disable','remove'):raise ValueError('unknown action')
        if action=='remove' and (choice.get('typed')!=key or confirm!=key):
            raise ValueError('separate confirmation required')
        save(db,card['token'],card['scene'],key,action)
    return dict(skill=key,scene=card['scene'],action=action)


def restore(db,key):
    with db:
        db.execute('BEGIN IMMEDIATE')
        disabled,lowered,removed=policy(db)
        if key not in disabled|removed and not any(k==key for _,k in lowered):
            raise ValueError('no policy to restore')
        save(db,None,'',key,'restore')


def render(db,matches,path):
    template=Path(__file__).with_name('arena_review.html').read_text('utf8')
    payload=json.dumps(cards(db,matches),ensure_ascii=False).replace('<',r'\u003c')
    Path(path).write_text(template.replace('CARD_DATA',payload),'utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True)
    p.add_argument('--registry',required=True)
    group=p.add_mutually_exclusive_group(required=True)
    for opt in ('render','apply','restore','scene'):group.add_argument('--'+opt)
    p.add_argument('--confirm-remove')
    args=p.parse_args()
    matches=json.loads(Path(args.registry).read_bytes())
    with closing(sqlite3.connect(args.db,timeout=10)) as db:
        if args.render:render(db,matches,args.render)
        elif args.apply:print(apply(db,matches,json.loads(Path(args.apply).read_bytes()),confirm=args.confirm_remove))
        elif args.restore:restore(db,args.restore)
        else:print(json.dumps(select(db,args.scene,matches),ensure_ascii=False))
