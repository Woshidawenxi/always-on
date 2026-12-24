"""Opt-in notification sink. No prompt, title, output, or credential in the payload."""
import json
from pathlib import Path
import sqlite3
import time
from contextlib import closing, contextmanager
from uuid import uuid4

import local_inbox as notify, feishu_binding as binding
from feishu_binding import deliver


def parser(commands):
    p = commands.add_parser("feishu", help="Feishu bot, preview unless --send")
    group = p.add_mutually_exclusive_group()
    for action in ("arm", "test", "status", "configure", "check"):
        group.add_argument("--" + action, action="store_true")
    p.add_argument("--profile", help="named Feishu CLI profile, only with --configure")
    p.add_argument(
        "--import-app",
        action="store_true",
        help="interactively register an existing personal app with the CLI",
    )
    p.add_argument("--send", action="store_true")
    p.add_argument("--watch", action="store_true", help="repeat every 10 seconds")


def bind(root, profile, import_app=False):
    with ledger(root) as c:
        if (
            c.execute("SELECT 1 FROM binding").fetchone()
            or c.execute("SELECT 1 FROM settings").fetchone()
        ):
            raise ValueError(
                "Workspace already configured. Use --check or a new workspace."
            )
    dest = binding.configure(profile, import_app)
    with ledger(root) as c:
        if not c.execute(
            "INSERT OR IGNORE INTO binding VALUES(1,?,?)",
            (dest.profile, dest.fingerprint),
        ).rowcount:
            raise ValueError("Binding changed during setup")


def lookup(c):
    result = c.execute("SELECT profile,fingerprint FROM binding WHERE id=1").fetchone()
    if not result:
        raise ValueError("Run feishu --configure --profile NAME first")
    return result


def verified(pair):
    profile, expected = pair
    dest = binding.identify(profile)
    if dest.fingerprint != expected:
        raise ValueError("Feishu identity changed. Sending is disabled.")
    return dest


@contextmanager
def ledger(root):
    with closing(sqlite3.connect(Path(root) / "feishu.db", timeout=5)) as c, c:
        c.execute("BEGIN IMMEDIATE")
        c.execute(
            "CREATE TABLE IF NOT EXISTS binding(id INTEGER PRIMARY KEY CHECK(id=1),profile TEXT,fingerprint TEXT)"
        )
        c.execute(
            "CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,recipient TEXT,start INTEGER)"
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS delivery(
            event INTEGER PRIMARY KEY,key TEXT UNIQUE,state TEXT,receipt TEXT,at REAL)"""
        )
        yield c


def arm(root):
    with ledger(root) as c:
        pair = lookup(c)
    dest = verified(pair).fingerprint
    with ledger(root) as c, closing(
        sqlite3.connect(
            (Path(root) / "queue.sqlite3").resolve().as_uri() + "?mode=ro", uri=True
        )
    ) as db:
        prior = c.execute("SELECT recipient,start FROM settings WHERE id=1").fetchone()
        if prior:
            if prior[0] != dest:
                raise ValueError("Recipient changed. Use a fresh workspace.")
            return prior[1]
        start = db.execute("SELECT coalesce(max(id),0) FROM events").fetchone()[0]
        c.execute("INSERT INTO settings VALUES(1,?,?)", (dest, start))
        return start


def message(event, task, state):
    if event == 0:
        return "always-on 飞书通知测试。仅验证机器人向本人发送消息，未包含任何任务内容，无需回复。"
    if state == "done":
        return f"always-on · 任务事件 #{event} 已完成执行，结果已保存在本机。请在本机查看交付内容。"
    return f"always-on · 任务事件 #{event} 的执行结果待核实。请先核对是否已产生外部操作，再决定重试或取消。"


def dispatch(root, *, test=False, send=False):
    if test:
        events = [(0, None, "test")]
    else:
        notify.sync(root)
        with ledger(root) as c:
            prefs = c.execute(
                "SELECT recipient,start FROM settings WHERE id=1"
            ).fetchone()
            pair = lookup(c)
        if not prefs or prefs[0] != pair[1]:
            raise ValueError("Confirm recipient and run feishu --arm first")
        with closing(sqlite3.connect(Path(root) / "notices.db")) as db:
            events = db.execute(
                """SELECT event,task,state FROM inbox WHERE event>?
                AND state IN ('done','needs_review','failed') ORDER BY event""",
                (prefs[1],),
            ).fetchall()
    results = []
    for event, task, state in events:
        if len(results) >= 3:
            break
        body = message(event, task, state)
        with ledger(root) as c:
            if c.execute("SELECT 1 FROM delivery WHERE event=?", (event,)).fetchone():
                continue
            if event:
                with closing(
                    sqlite3.connect(
                        (Path(root) / "queue.sqlite3").resolve().as_uri() + "?mode=ro",
                        uri=True,
                    )
                ) as db:
                    last = db.execute(
                        "SELECT max(id) FROM events WHERE task=?", (task,)
                    ).fetchone()[0]
                if last != event:
                    continue
            if not send:
                results.append(dict(event=event, preview=body))
                continue
            pair = lookup(c)
        dest = verified(pair)
        with ledger(root) as c:
            if lookup(c) != pair:
                raise ValueError("Binding changed")
            if c.execute("SELECT 1 FROM delivery WHERE event=?", (event,)).fetchone():
                continue
            if event:
                with closing(
                    sqlite3.connect(
                        (Path(root) / "queue.sqlite3").resolve().as_uri() + "?mode=ro",
                        uri=True,
                    )
                ) as db:
                    if (
                        db.execute(
                            "SELECT max(id) FROM events WHERE task=?", (task,)
                        ).fetchone()[0]
                        != event
                    ):
                        continue
            key = str(uuid4())
            c.execute(
                "INSERT INTO delivery VALUES(?,?,'sending',NULL,?)",
                (event, key, time.time()),
            )
        # Persist the reservation before any network I/O. A crash leaves it
        # reserved for manual verification. Never replay uncertain sends.
        try:
            mid = deliver(dest, key, body)
            outcome = "accepted"
        except Exception:
            mid = None
            outcome = "review"
        with ledger(root) as c:
            c.execute(
                "UPDATE delivery SET state=?,receipt=? WHERE key=?", (outcome, mid, key)
            )
        results.append(dict(event=event, state=outcome))
        if outcome != "accepted":
            break
    return results


def command(root, args):
    if (args.profile is not None or args.import_app) and not args.configure:
        raise ValueError("--profile and --import-app require --configure")
    if (
        (args.arm or args.status or args.configure or args.check)
        and (args.send or args.watch)
        or args.watch
        and (args.test or not args.send)
    ):
        raise ValueError(
            "Setup, check, arm and status cannot send. Watch requires --send and excludes test."
        )
    if args.configure:
        bind(root, args.profile, args.import_app)
        print("Owner binding saved locally. No messages sent.")
    elif args.check:
        with ledger(root) as c:
            pair = lookup(c)
        verified(pair)
        print("Owner binding verified. No messages sent.")
    elif args.arm:
        print("Only events after", arm(root))
    elif args.status:
        with ledger(root) as c:
            print(
                json.dumps(
                    c.execute(
                        "SELECT event,state FROM delivery ORDER BY event DESC LIMIT 20"
                    ).fetchall()
                )
            )
    else:
        while True:
            results = dispatch(root, test=args.test, send=args.send)
            print(json.dumps(results, ensure_ascii=False), flush=True)
            if any(r.get("state") == "review" for r in results):
                raise SystemExit(
                    "Unconfirmed send. Check Feishu before any further action."
                )
            if not args.watch:
                break
            time.sleep(10)
