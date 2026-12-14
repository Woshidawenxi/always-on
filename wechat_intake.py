"""Independent input adapter. Only previously authorized hook files become tasks."""
import socket,json,os,time,logging
from pathlib import Path
from queue_profile import UDP,SITE,WECHAT
BOT=Path(SITE.get("wechat_dir",str(Path(os.environ.get("LOCALAPPDATA",Path.home()))/"CodexWeChatBot")))
def receive_wechat_tasks():
    if not WECHAT:return
    from queue_store import add
    from queue_config import load
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect((load()["data_dir"]/"queue.sqlite3").as_uri()+"?mode=ro",uri=True)) as c:
        if c.execute("SELECT 1 FROM settings WHERE key IN ('paused','drain_only') AND value='true'").fetchone():return
    for item in (BOT/'state/queue-intake').glob('*.json'):
        try:
            payload=json.loads(item.read_bytes())
            text=payload.get('text') if isinstance(payload,dict) else None
            if not isinstance(text,str) or not text.strip():
                raise ValueError('invalid intake')
            if text.strip() not in SITE.get('intake_ignore',[]):
                add(text[:60],text,source_rank=1,external_id='wx-'+item.stem)
            item.unlink(missing_ok=True)
        except (ValueError,TypeError,sqlite3.Error,OSError) as exc:
            # A partially written or invalid message must not block later files.
            logging.warning('intake item deferred (%s)',type(exc).__name__)

def serve():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        try:sock.bind(("127.0.0.1",UDP+2))
        except OSError:return
        sock.settimeout(5)
        while True:
            try:receive_wechat_tasks()
            except Exception as exc:logging.error("intake deferred %s",type(exc).__name__)
            try:sock.recvfrom(64)
            except socket.timeout:pass

if __name__=="__main__":serve()
