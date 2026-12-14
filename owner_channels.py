"""Owner-only summary fan-out. No work-queue writes or access to chat transcripts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from uuid import uuid4

import owner_updates
from queue_config import load
from queue_profile import SITE

CLI = Path(os.environ.get('APPDATA',''))/'npm/node_modules/@larksuite/cli/bin/lark-cli.exe'
PROFILE = SITE.get('owner_profile')
CODE = re.compile(r'Q(?:W-[a-f0-9]{16}|-[a-f0-9]{12})')
SCHEMA = """
CREATE TABLE IF NOT EXISTS owner_sync(
 id INTEGER PRIMARY KEY CHECK(id=1),event_id INTEGER,alert_row INTEGER,
 question_row INTEGER,local_row INTEGER,recipient_hash TEXT,mail_hash TEXT);
CREATE TABLE IF NOT EXISTS owner_delivery(
 code TEXT PRIMARY KEY,body TEXT NOT NULL,request_key TEXT UNIQUE,
 feishu TEXT NOT NULL,receipt TEXT,created REAL);
"""


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


def cli(*args):
    if not PROFILE:raise ValueError("Configure owner_profile in site.local.json")
    proc = subprocess.run([str(CLI),'--profile',PROFILE,*args],
                          capture_output=True,encoding='utf8',timeout=35)
    if proc.returncode:
        raise RuntimeError('CLI failed')
    value=json.loads(proc.stdout)
    if value.get('ok') is False or value.get('code',0)!=0:
        raise RuntimeError('API rejected')
    return value.get('data',value)


def recipient():
    bot=cli('whoami','--as','bot')
    appid=bot['appId']
    if not bot.get('available') or not re.fullmatch('cli_[0-9a-f]{16}',appid):
        raise ValueError('profile unavailable')
    app=cli('api','GET','/open-apis/application/v6/applications/'+appid,
            '--params','{"lang":"zh_cn","user_id_type":"open_id"}','--as','bot')['app']
    owner=app['owner']['owner_id']
    if app['app_id']!=appid or owner!=app['creator_id'] or not re.fullmatch(r'ou_[\w-]{5,100}',owner):
        raise ValueError('unverified owner')
    return fingerprint(appid+'\n'+owner),owner


def deliver(target,body,key):
    response=cli('im','+messages-send','--as','bot','--user-id',target,
                 '--text',body,'--idempotency-key',key,'--format','json')
    receipt=response.get('message_id')
    if not isinstance(receipt,str) or not receipt.strip():
        raise ValueError('no receipt')
    return receipt


def enabled(db):
    return (db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_sync'").fetchone()
            and db.execute("SELECT 1 FROM owner_sync WHERE id=1").fetchone())


def initialize(db,q,mail,identity):
    from notice_guard import init_mail
    init_mail(db)
    db.executescript(SCHEMA)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if enabled(db):
            if db.execute("SELECT recipient_hash,mail_hash FROM owner_sync").fetchone()!=(identity,fingerprint(mail)):
                raise ValueError('recipient changed')
            return
        high=q.execute("SELECT coalesce(max(id),0) FROM events").fetchone()[0]
        alert=q.execute("SELECT coalesce(max(rowid),0) FROM problem_mail").fetchone()[0]
        question=q.execute("SELECT coalesce(max(rowid),0) FROM questions").fetchone()[0]
        local=db.execute("SELECT coalesce(max(rowid),0) FROM problem_mail").fetchone()[0]
        db.execute('INSERT INTO owner_sync VALUES(1,?,?,?,?,?,?)',
                   (high,alert,question,local,identity,fingerprint(mail)))


def paused(q):
    return bool(q.execute("SELECT 1 FROM settings WHERE key='paused' AND value='true'").fetchone())


def collect(db,q,root):
    """Build one evidence index per outcome independent of WeChat availability."""
    if not enabled(db) or paused(q):
        return
    with db:
        db.execute('BEGIN IMMEDIATE')
        high=db.execute('SELECT event_id FROM owner_sync').fetchone()[0]
        db.execute('CREATE TABLE IF NOT EXISTS fallback_batches(id text primary key,at real,state text)')
        for eid,event in q.execute('SELECT id,event FROM events WHERE id>? ORDER BY id',(high,)):
            high=eid
            if event.partition(':')[0] not in owner_updates.OUTCOMES:
                continue
            key=str(eid)
            evidence=owner_updates.evidence(q,key,root)
            reason='已过时或缺少证据'
            if evidence:
                code='QW-'+fingerprint(json.dumps([key]))[:16]
                db.execute("INSERT OR IGNORE INTO problem_mail VALUES(?,'wechat-digest',?,'pending',NULL)",
                           (code,evidence[1]))
                db.execute("INSERT OR IGNORE INTO fallback_batches VALUES(?,?,'queued')",(code,time.time()))
                reason='邮件汇总 '+code
            # May precede the WeChat collector. Reserve the event key to prevent raw repeat.
            db.execute("INSERT OR IGNORE INTO notices(key,message,path,digest,state,held_reason) VALUES(?,'','','','pending',?)",
                       (key,reason))
            db.execute("UPDATE notices SET held_reason=? WHERE key=? AND state='pending' AND held_reason=''",(reason,key))
        db.execute('UPDATE owner_sync SET event_id=? WHERE id=1',(high,))


def source(db,q,code):
    if not CODE.fullmatch(code):
        raise ValueError('invalid id')
    alert,question,local=db.execute('SELECT alert_row,question_row,local_row FROM owner_sync').fetchone()
    if code.startswith('Q-'):
        row=q.execute("""SELECT questions.status,questions.message_id FROM questions JOIN tasks
            ON questions.task_id=tasks.id WHERE questions.id=? AND questions.rowid>?
            AND questions.recipient='me' AND tasks.status='waiting_user'""",(code,question)).fetchone()
        return row
    for conn,floor in ((q,alert),(db,local)):
        row=conn.execute("SELECT state,message_id,task FROM problem_mail WHERE id=? AND rowid>?",(code,floor)).fetchone()
        if row:
            if row[2]=='wechat-digest':
                key=db.execute('SELECT key FROM notices WHERE held_reason=?',('邮件汇总 '+code,)).fetchone()
                if not key or not owner_updates.evidence(q,key[0]):
                    return None
            return row[:2]


def summary(code,body):
    body=body.strip()
    if not 16<=len(body)<=600 or not body.startswith(('【进展】','【受阻】','【请决策】')):
        raise ValueError('expected 16-600 characters with a notification heading')
    if code.startswith('Q-') and (not body.startswith('【请决策】') or not re.search('[?？]',body)):
        raise ValueError('missing decision')
    if re.search(r'(?i)https?://|[A-Z]:[\\/]|[/\\](users|home|root|mnt|tmp)[/\\]|@|'
                 r'api[_ -]?key|secret|password|bearer |token\s*[:=]|sk-[a-z0-9]|'
                 r'cli_[a-z0-9]|ou_[a-z0-9]|[A-Za-z0-9_+/=-]{28,}|(?<!\d)1[3-9]\d{9}(?!\d)|'
                 r'[\x00-\x09\x0b-\x1f]|密钥|口令|密码',body):
        raise ValueError('redact private data')
    if any(other!=code for other in CODE.findall(body)):
        raise ValueError('one notification per ID')
    return body if code in body else body+'\n'+code


def sync(db,q,code,body,mail):
    body=summary(code,body)
    if paused(q):
        raise ValueError('paused')
    identity,mail_hash=db.execute("SELECT recipient_hash,mail_hash FROM owner_sync").fetchone()
    if fingerprint(mail)!=mail_hash:
        raise ValueError('mailbox changed')
    with db:
        db.execute('BEGIN IMMEDIATE')
        row=source(db,q,code)
        if not row or row[0] not in ('pending','sending','send_uncertain','sent'):
            raise ValueError('unavailable, historical or superseded')
        prior=db.execute("SELECT body FROM owner_delivery WHERE code=?",(code,)).fetchone()
        if prior and prior[0]!=body:
            raise ValueError('summary already stored')
        if not prior:
            db.execute("INSERT INTO owner_delivery VALUES(?,?,?,'pending',NULL,?)",
                       (code,body,str(uuid4()),time.time()))
            db.execute("""INSERT INTO notices(key,message,path,digest,state)
                          VALUES(?,?,'','','pending')""",('sync:'+code,body))
    if db.execute('SELECT feishu FROM owner_delivery WHERE code=?',(code,)).fetchone()[0]!='pending':
        return
    try:
        actual,target=recipient()
        if actual!=identity:
            return
    except Exception:
        return  # no send attempted, retry only after checking identity
    with db:
        db.execute('BEGIN IMMEDIATE')
        if paused(q) or not source(db,q,code):
            return
        if not db.execute("""UPDATE owner_delivery SET feishu='sending'
                     WHERE code=? AND feishu='pending'""",(code,)).rowcount:
            return
        key=db.execute('SELECT request_key FROM owner_delivery WHERE code=?',(code,)).fetchone()[0]
    try:
        receipt=deliver(target,body,key)
        state='accepted'
    except Exception:
        receipt=None
        state='needs_review'
    with db:
        db.execute('UPDATE owner_delivery SET feishu=?,receipt=? WHERE code=?',(state,receipt,code))


def status(db,q):
    high=db.execute('SELECT event_id FROM owner_sync').fetchone()[0]
    results=[]
    for code,fs,receipt,wx,proof,held in db.execute("""SELECT d.code,d.feishu,d.receipt,n.state,n.receipt,n.held_reason
         FROM owner_delivery d LEFT JOIN notices n ON n.key='sync:'||d.code ORDER BY created DESC LIMIT 30"""):
        origin=source(db,q,code)
        if not origin and code.startswith('QW-'):
            origin=next((row for c in (q,db) if (row:=c.execute(
                'SELECT state,message_id FROM problem_mail WHERE id=?',(code,)).fetchone())),None)
        gmail='closed' if not origin else origin[0]
        if gmail=='sent' and not origin[1]:
            gmail='needs_review'
        results.append(dict(id=code,gmail=gmail,
            feishu=fs if fs!='accepted' or receipt else 'needs_review',
            wechat='held' if held and wx=='pending' else 'needs_review' if wx=='accepted' and not proof else wx))
    alert,question,local=db.execute('SELECT alert_row,question_row,local_row FROM owner_sync').fetchone()
    pending=[]
    for conn,floor in ((q,alert),(db,local)):
        pending.extend(dict(id=code,state=state,digest=task=='wechat-digest')
            for code,state,task in conn.execute("SELECT id,state,task FROM problem_mail WHERE rowid>? AND state!='sent'",(floor,)))
    decisions=[dict(id=code,state=state) for code,state in q.execute(
        """SELECT questions.id,questions.status FROM questions JOIN tasks ON tasks.id=questions.task_id
           WHERE questions.rowid>? AND questions.recipient='me' AND tasks.status='waiting_user'
           AND questions.status IN ('pending','sending','send_uncertain','sent')""",(question,))]
    return dict(last_event=high,deliveries=results,pending_alerts=pending,pending_questions=decisions)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['init','collect','sync','status','check','retry'])
    p.add_argument('code',nargs='?')
    args=p.parse_args()
    cfg=load()
    data=cfg['data_dir']
    mail=cfg['email_recipient']
    if not cfg['email_enabled'] or not mail:
        raise ValueError('email not configured')
    with closing(sqlite3.connect((data/'queue.sqlite3').as_uri()+'?mode=ro',uri=True)) as q, \
         closing(sqlite3.connect((data/'wechat-notices.sqlite3').as_uri()+'?mode=rw',uri=True)) as db:
        if args.action=='init':
            initialize(db,q,mail,recipient()[0])
        if not enabled(db):
            raise ValueError('not configured')
        if args.action=='collect':
            collect(db,q,cfg.get('memory_workbench_dir'))
        if args.action in ('sync','retry'):
            if not args.code:
                p.error('ID required')
            if args.action=='sync':
                body=sys.stdin.read()
            else:
                row=db.execute("SELECT body FROM owner_delivery WHERE code=? AND feishu='pending'",(args.code,)).fetchone()
                if not row:
                    raise ValueError('no unsent message')
                body=row[0]
            sync(db,q,args.code,body,mail)
        if args.action=='check':
            same=db.execute("SELECT recipient_hash,mail_hash FROM owner_sync").fetchone()==(recipient()[0],fingerprint(mail))
            print(json.dumps({'verified_binding':same}))
            if not same:
                raise SystemExit(1)
        print(json.dumps(status(db,q),ensure_ascii=False))


if __name__=='__main__':
    main()

