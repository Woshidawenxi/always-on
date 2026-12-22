import json, sys, time, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import cli, connect, first_run, portable, queue_store as q, runner_adapters

class Desktop(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(q,'DATA',root))
        self.enterContext(patch('event_scheduler.notify'))
        self.enterContext(patch.object(connect,'find',return_value='exe'))
        q.mutate('pause',{'paused':True})

    def test_respects_pause_dependencies_and_explicit_scope(self):
        calls=[]
        def run(prompt,agent):
            calls.append(agent)
            return ('answer',None)
        self.enterContext(patch.object(runner_adapters,'desktop',side_effect=run))
        old=q.add('untouched','previous request')
        one=portable.submit(q,'codex',dict(title='stock',prompt='convert quantity'))
        two=portable.submit(q,'deepseek',dict(title='title',prompt='summarize report',after=[one]))
        with q.db() as db:admitted=portable.approved(db)
        self.assertEqual(cli.run_one('desktop',admitted=admitted),'idle')
        q.mutate('pause',{'paused':False})
        self.assertEqual(cli.run_one('desktop',admitted=admitted),'done')
        self.assertEqual(cli.run_one('desktop',admitted=admitted),'done')
        self.assertEqual(cli.run_one('desktop',admitted=admitted),'idle')
        self.assertEqual(calls,['codex','deepseek'])
        self.assertEqual({r['id']:r['status'] for r in q.snapshot()['tasks']},{old:'queued',one:'done',two:'done'})
        self.assertFalse(first_run.inspect(q.DATA)['prefs']['channels'])

    def test_denied_or_changed(self):
        with self.assertRaises(ValueError):portable.submit(q,'unknown',dict(title='a',prompt='b'))
        job=portable.submit(q,'workbuddy',dict(title='stock',prompt='check inventory'))
        with self.assertRaises(ValueError):q.mutate('edit',dict(id=job,title='x',prompt='y'))
        with q.db() as db:
            db.execute("UPDATE tasks SET prompt='changed'")
            self.assertEqual(portable.approved(db),{})

    def test_seven_adapters(self):
        import subprocess
        with patch.object(runner_adapters,'codex',return_value=('abc',None)),patch.object(subprocess,'run') as run,patch.dict('os.environ',DEEPSEEK_API_KEY=''):
            run.return_value=subprocess.CompletedProcess([],0,stdout='abc')
            for agent in first_run.TOOLS:
                self.assertEqual(runner_adapters.desktop('--hello',agent),('abc',None))
                if agent=='codex':continue
                args=run.call_args.args[0]
                self.assertEqual(args[-1],'Task:\n--hello')
                if agent=='deepseek':self.assertLess(args.index('--patch'),args.index('--permission-mode'))
                self.assertFalse(run.call_args.kwargs.get('shell'))

    def test_failure_is_not_a_completion(self):
        portable.submit(q,'cursor',dict(title='new',prompt='retry'))
        q.mutate('pause',{'paused':False})
        with q.db() as db:jobs=portable.approved(db)
        with patch.object(runner_adapters,'desktop',side_effect=RuntimeError):
            self.assertEqual(cli.run_one('desktop',admitted=jobs),'needs_review')
            self.assertEqual(cli.run_one('desktop',admitted=jobs),'idle')
