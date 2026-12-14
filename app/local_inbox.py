"""Standalone local inbox. It reads only committed status events, never prompts."""
from contextlib import closing
import sqlite3
from pathlib import Path


def sync(root):
    path = (Path(root) / "queue.sqlite3").resolve()
    if not path.exists():
        return 0
    with closing(
        sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.25)
    ) as src, closing(sqlite3.connect(path.with_name("notices.db"))) as out, out:
        out.execute(
            "create table if not exists inbox(event integer primary key,task text,state text,at text)"
        )
        cursor = out.execute("select coalesce(max(event),0) from inbox").fetchone()[0]
        items = src.execute(
            "select id,task,case when event like 'cancelled:%' then 'cancelled' else event end,at from events where id>? and (event in ('created','claimed','done','failed','needs_review','waiting_quota','cancelled','answered','held') or event like 'cancelled:%' or event like 'question:%' or event like 'implementation_phase_%') order by id limit 250",
            (cursor,),
        ).fetchall()
        out.executemany("insert or ignore into inbox values(?,?,?,?)", items)
        return out.total_changes


def recent(root):
    path = (Path(root) / "notices.db").resolve()
    if not path.exists():
        return []
    try:
        with closing(
            sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.1)
        ) as db:
            db.row_factory = sqlite3.Row
            return [
                dict(row)
                for row in db.execute("SELECT * FROM inbox ORDER BY event DESC LIMIT 6")
            ]
    except sqlite3.Error:
        return None
