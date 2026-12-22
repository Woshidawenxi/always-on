import datetime, json, os, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'app'))

class Board(unittest.TestCase):
    def test_daily(self):
        import runner_adapters as runners, queue_store as q
        with tempfile.TemporaryDirectory() as tmp, patch.object(q,'DATA',Path(tmp)):
            self.assertEqual(runners.daily_options(),[])
            opts=Path(tmp)/'codex-day.json'
            for day in (0,-1,1):
                date=datetime.date.today()+datetime.timedelta(days=day)
                opts.write_text(json.dumps(dict(date=date.isoformat(),model='sample',effort='medium')))
                self.assertEqual(runners.daily_options(),[] if day else ['--model','sample','-c','model_reasoning_effort="medium"'])

    @unittest.skipUnless(sys.platform=='darwin','native Mac path')
    def test_mac_binding(self):
        with tempfile.TemporaryDirectory(prefix='双库 check ') as tmp:
            env={k:v for k,v in os.environ.items() if not k.startswith(('ALWAYS_ON_', 'CODEX_QUEUE_'))}
            env['HOME']=tmp
            board=Path(tmp)/'Library/Application Support/Always On/Mac Board'
            script=ROOT/'plugins/always/skills/always/switch.py'
            def run(*args,check=True):
                return subprocess.run([sys.executable,'-IB',*args],env=env,check=check,capture_output=True,timeout=15)
            for folder in (board/'data',Path(tmp)/'other'):
                run(ROOT/'always_on.py','--home',folder,'pause')
            run(script,'bind-mac-board')
            self.assertNotEqual(run(script,'bind',check=False).returncode,0)
            self.assertEqual(json.loads(run(script,'status').stdout)['instance'],'mac-board')
            self.assertTrue(json.loads(run(script,'on').stdout)['enabled'])
            with sqlite3.connect(Path(tmp)/'other/queue.sqlite3') as c:
                self.assertEqual(c.execute("select value from settings where key='paused'").fetchone()[0],'true')
            self.assertTrue(json.loads(run(script,'off').stdout)['paused'])
            for action in ('show','hide'):
                run(script,action)
                self.assertTrue((board/(action+'.flag')).is_file())

    def test_foreground_approval_lifetime(self):
        import cli,queue_store as q
        props=dict(adapter='fixture',runner='',project='',group='',delay=0)
        with tempfile.TemporaryDirectory() as tmp, patch.object(q,'DATA',Path(tmp)), patch('event_scheduler.notify'):
            old=q.add('Old','leave alone',runner_request=props)
            new=q.add('New','unique prompt',runner_request=props)
            grants={new:('New','unique prompt')}
            q.mutate('pause',dict(paused=True))
            self.assertEqual(cli.run_one('fixture',admitted=grants),'idle')
            q.mutate('pause',dict(paused=False))
            self.assertEqual(cli.run_one('fixture',admitted={}),'idle')
            self.assertEqual(cli.run_one('fixture',admitted={new:('New','original text')}),'changed')
            self.assertEqual(cli.run_one('fixture',admitted=grants),'done')
            self.assertEqual(cli.run_one('fixture',admitted=grants),'idle')
            self.assertEqual({row['id']:row['status'] for row in q.snapshot()['tasks']},{old:'queued',new:'done'})
