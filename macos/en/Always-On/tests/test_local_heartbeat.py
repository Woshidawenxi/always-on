import sys,time,unittest,tempfile,sqlite3,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import local_heartbeat as hb,portable,queue_store as q

class Pulse(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(q,'DATA',self.root))
        self.enterContext(patch('event_scheduler.notify'))
        self.folder=self.root/'hourly'

    def test_read_only_and_pause(self):
        q.mutate('pause',dict(paused=True))
        q.add('private','secret instruction')
        with q.db() as c:before=c.execute('select * from tasks').fetchall()
        self.assertEqual(hb.inspect(self.root,self.folder)['state'],'paused')
        q.mutate('pause',dict(paused=False))
        self.assertEqual(hb.inspect(self.root,self.folder)['state'],'queued')
        with q.db() as c:self.assertEqual(before,c.execute('select * from tasks').fetchall())
        self.assertNotIn('secret',(self.folder/'ticks.jsonl').read_text())
        self.assertEqual(hb.status(self.folder,time.time()+4000),'stale')

    def test_missing(self):
        self.assertEqual(hb.inspect(self.root,self.folder)['state'],'error')
        self.assertFalse((self.root/'queue.sqlite3').exists())

    def test_repeat_and_shutdown(self):
        q.mutate('pause',dict(paused=False))
        close=hb.start(self.root,interval=.05)
        try:time.sleep(.35)
        finally:close()
        p=self.folder/'ticks.jsonl'
        count=len(p.read_bytes().splitlines())
        self.assertGreater(count,1)
        time.sleep(.1)
        self.assertEqual(count,len(p.read_bytes().splitlines()))

    def test_desktop_without_codex(self):
        q.mutate('pause',dict(paused=True))
        close=portable.start(q)
        try:
            for _ in range(50):
                if (self.folder/'status.json').exists() and (self.root/'desktop-heartbeat').exists():break
                time.sleep(.05)
            self.assertEqual(json.loads((self.folder/'status.json').read_bytes())['state'],'paused')
            self.assertTrue(close.alive())
        finally:close()
        self.assertFalse((self.root/'desktop-heartbeat').exists())

    def test_waking_after_overnight_and_overlap(self):
        q.mutate('pause',dict(paused=True))
        clock=[100.]
        close=hb.start(self.root,clock=lambda:clock[0])
        path=self.folder/'ticks.jsonl'
        def await_count(n):
            for _ in range(100):
                if path.exists() and len(path.read_bytes().splitlines())==n:return
                time.sleep(.01)
            self.fail('tick not seen')
        try:
            await_count(1)
            time.sleep(.05)
            clock[0]+=3599
            close.ensure()
            self.assertEqual(len(path.read_bytes().splitlines()),1)
            clock[0]+=1
            close.ensure()
            await_count(2)
            time.sleep(.05)
            clock[0]+=11*3600
            for _ in range(20):close.ensure()
            await_count(3)
        finally:close()
        clock[0]+=3601
        close.ensure()
        self.assertEqual(len(path.read_bytes().splitlines()),3)
    def test_fault_and_recovery(self):
        clock=[0]
        with patch.object(hb,'inspect',side_effect=[OSError(),dict(state='idle')]) as inspect:
            close=hb.start(self.root,clock=lambda:clock[0])
            try:
                time.sleep(.08)
                clock[0]=59;close.ensure()
                self.assertEqual(inspect.call_count,1)
                clock[0]=61;close.ensure()
            finally:close()
            self.assertEqual(inspect.call_count,2)
