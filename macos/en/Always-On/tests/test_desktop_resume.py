"""Exercise abrupt exits in a disposable process, with no live CLI or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'app'))
import cli, connect, desktop_resume as resume, execution_log, local_heartbeat, portable
import queue_store as q
import runner_adapters


def dispatch():
    with q.db() as db:
        jobs = portable.local_candidates(db, q.now())
    return cli.run_one('desktop', admitted=jobs)


def call(prompt, runner):
    with (q.DATA/'calls').open('a') as file:
        file.write(prompt+'\n')
        file.flush()
        os.fsync(file.fileno())
    return 'output '+prompt, 1


def worker(stage):
    assert q.DATA.resolve() == Path.home().resolve()/'data'
    finish, register = execution_log.finish, q.claim
    def do(prompt, runner):
        result = call(prompt, runner)
        if prompt=='B':
            if stage=='wait':
                (q.DATA/'ready').touch()
                time.sleep(30)
            if stage=='unknown':
                os._exit(73)
        return result
    def wrote(root, row, state, *args, **kw):
        if stage=='saved-'+row['prompt']:
            os._exit(73)
        return finish(root,row,state,*args,**kw)
    def claim(*a,**kw):
        result=register(*a,**kw)
        if stage=='claimed':
            os._exit(73)
        return result
    runner_adapters.desktop, execution_log.finish, q.claim = do, wrote, claim
    dispatch()
    raise AssertionError('Exit point was not reached')


class Resume(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.data = self.root/'data'
        self.data.mkdir()
        self.env = dict(HOME=str(self.root),TMPDIR=str(self.root),PATH='/usr/bin:/bin',
                        ALWAYS_ON_DESKTOP_LOCAL='1',ALWAYS_ON_DATA_DIR=str(self.data),
                        ALWAYS_ON_CONFIG=str(self.root/'config.local.json'))
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch.dict(os.environ,self.env))
        self.enterContext(patch.object(connect,'find',return_value='fake'))
        self.enterContext(patch.object(runner_adapters,'desktop',side_effect=call))
        q.mutate('pause',dict(paused=False))
        self.tid=portable.submit(q,'codex',dict(title='series',steps=['A','B','C'],id='sample'))

    def proc(self,stage):
        return subprocess.Popen([sys.executable,'-IB',str(Path(__file__).resolve()),stage],
                                env=self.env,cwd=self.root)

    def crash(self,stage):
        with self.proc(stage) as proc:
            self.assertEqual(proc.wait(8),73)

    def calls(self):
        f=self.data/'calls'
        return f.read_text().splitlines() if f.exists() else []

    def task(self):
        return q.snapshot()['tasks'][0]

    def review(self):
        self.crash('unknown')
        self.assertEqual(resume.reconcile(q),'waiting_user')
        self.assertEqual(resume.reconcile(q),'idle')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B'])
        items=q.snapshot()['questions']
        self.assertEqual(len(items),1)
        self.assertIn('B',items[0]['question'])
        self.assertIn('2',items[0]['question'])
        self.assertNotIn('output A',items[0]['question'])
        return items[0]['id']

    def test_sleep_guard_covers_only_agent_calls(self):
        with patch.object(resume.subprocess, 'Popen') as launch:
            q.mutate('pause',dict(paused=True))
            self.assertEqual(dispatch(),'idle')
            launch.assert_not_called()
            q.mutate('pause',dict(paused=False))
            self.assertEqual(dispatch(),'done')
            self.assertEqual(launch.call_count,3)
            self.assertEqual(launch.return_value.terminate.call_count,3)
            self.assertEqual(launch.return_value.wait.call_count,3)
            self.assertEqual(launch.call_args.args[0][1:4],['-i','-w',str(os.getpid())])

    def test_batch_sleep_guard_spans_ready_jobs_only(self):
        import threading
        portable.submit(q,'codex',dict(title='another',prompt='D',id='second'))
        with q.db() as db:
            jobs=portable.local_candidates(db,q.now())
        with patch.object(resume.subprocess,'Popen') as launch:
            launch.return_value.poll.return_value=None
            portable.run_ready_batch(q,threading.Event(),{})
            launch.assert_not_called()
            portable.run_ready_batch(q,threading.Event(),jobs)
            self.assertEqual(self.calls(),['A','B','C','D'])
            self.assertEqual(launch.call_count,1)
            launch.return_value.terminate.assert_called_once()

    def test_batch_renewal_preserves_timeout_and_releases(self):
        with patch.object(resume.subprocess,'Popen') as launch, patch.object(resume.time,'monotonic') as clock:
            launch.return_value.poll.return_value=None
            clock.return_value=0
            with resume.awake_batch():
                clock.return_value=50
                with resume.prevent_idle_sleep():
                    self.assertEqual(launch.call_count,2)
                    self.assertEqual(launch.return_value.terminate.call_count,1)
            self.assertEqual(launch.return_value.terminate.call_count,2)

    def test_sleep_guard_release_on_error_and_opt_out(self):
        with patch.object(resume.subprocess,'Popen') as launch:
            with patch.dict(os.environ,{'ALWAYS_ON_ALLOW_IDLE_SLEEP':'1'}):
                with resume.prevent_idle_sleep() as proc:
                    self.assertIsNone(proc)
            launch.assert_not_called()
            with self.assertRaises(RuntimeError), resume.prevent_idle_sleep():
                raise RuntimeError("agent failed")
            launch.return_value.terminate.assert_called_once()
            launch.side_effect=OSError('unavailable')
            self.assertEqual(dispatch(),'done')
            self.assertEqual(self.calls(),['A','B','C'])

    def test_before_first_call(self):
        self.crash('claimed')
        self.assertEqual(resume.reconcile(q),'queued')
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_restart_at_checkpoint_with_paused_queue(self):
        self.crash('saved-A')
        q.mutate('pause',dict(paused=True))
        self.assertEqual(resume.reconcile(q),'queued')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A'])
        q.mutate('pause',dict(paused=False))
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])
        self.assertEqual(self.task()['result'],'output A\n\noutput B\n\noutput C')

    def test_final_result_before_settlement(self):
        self.crash('saved-C')
        self.assertEqual(resume.reconcile(q),'done')
        self.assertEqual(resume.reconcile(q),'idle')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B','C'])
        self.assertEqual(self.task()['attempts'],1)
        with q.db() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events WHERE event='done'").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT count(*) FROM execution_history WHERE ended IS NULL").fetchone()[0],0)

    def test_owner_skips_confirmed_step_and_stale_answer_rejected(self):
        question=self.review()
        with self.assertRaises(ValueError):
            q.answer(question,'go ahead')
        q.answer(question,resume.OPTIONS[0])
        with self.assertRaises(ValueError):
            q.answer(question,resume.OPTIONS[1])
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_owner_authorizes_only_unconfirmed_step(self):
        question=self.review()
        q.answer(question,resume.OPTIONS[1])
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','B','C'])

    def test_cancel_and_preserve_dependencies(self):
        question=self.review()
        portable.submit(q,'codex',dict(title='after',prompt='dependent',after=[self.tid]))
        portable.submit(q,'codex',dict(title='unrelated',prompt='unrelated'))
        self.assertEqual(dispatch(),'done')
        q.answer(question,resume.OPTIONS[2])
        self.assertEqual(self.task()['status'],'cancelled')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B','unrelated'])

    def test_live_lock_survives_old_signal_then_hard_kill(self):
        with self.proc('wait') as proc:
            try:
                for _ in range(200):
                    if (self.data/'ready').exists():break
                    time.sleep(.02)
                self.assertTrue((self.data/'ready').exists())
                stamp=self.data/'desktop-heartbeat'
                stamp.touch()
                old=time.time()-43200
                os.utime(stamp,(old,old))
                self.assertEqual(local_heartbeat.desktop_report(self.data)['worker_signal'],'stale')
                self.assertFalse(local_heartbeat.inspect(self.data,self.data/'hourly')['interrupted'])
                self.assertEqual(resume.reconcile(q),'active')
                self.assertEqual(self.task()['status'],'running')
                self.assertEqual(q.snapshot()['questions'],[])
            finally:
                proc.kill()
                proc.wait(5)
        stamp.touch()
        pulse=local_heartbeat.inspect(self.data,self.data/'hourly')
        self.assertEqual(pulse['decision'],'interrupted')
        self.assertEqual(local_heartbeat.desktop_report(self.data)['worker_signal'],'recent')
        self.assertTrue(local_heartbeat.desktop_report(self.data)['interrupted'])
        self.assertEqual(self.task()['status'],'running')
        self.assertEqual(resume.reconcile(q),'waiting_user')
        self.assertEqual(self.calls(),['A','B'])

    def test_startup_dispatch(self):
        self.crash('saved-B')
        close=portable.start(q)
        try:
            for _ in range(100):
                if self.task()['status']=='done':break
                time.sleep(.04)
            self.assertEqual(self.task()['status'],'done')
            self.assertEqual(self.calls(),['A','B','C'])
        finally:
            close()

    def test_missing_receipt_after_requeue(self):
        self.crash('saved-B')
        self.assertEqual(resume.reconcile(q),'queued')
        with q.db() as db:
            db.execute('DELETE FROM desktop_receipts WHERE task=? AND step=1',(self.tid,))
        self.assertEqual(dispatch(),'needs_review')
        self.assertEqual(self.task()['status'],'needs_review')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B'])

    def test_tamper(self):
        self.crash('saved-A')
        with q.db() as db:
            db.execute("UPDATE tasks SET prompt='unexpected'")
        self.assertEqual(resume.reconcile(q),'needs_review')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A'])

    def test_untracked(self):
        q.claim(self.tid)
        self.assertEqual(resume.reconcile(q),'idle')
        self.assertEqual(self.task()['status'],'running')
        self.assertEqual(self.calls(),[])

    def test_stop_between_steps(self):
        def pause(prompt,runner):
            q.mutate('pause',dict(paused=True))
            return call(prompt,runner)
        with patch.object(runner_adapters,'desktop',side_effect=pause):
            self.assertEqual(dispatch(),'queued')
        self.assertEqual(self.calls(),['A'])
        self.assertEqual(dispatch(),'idle')
        q.mutate('pause',dict(paused=False))
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_error_is_not_automatic_retry(self):
        with patch.object(runner_adapters,'desktop',side_effect=RuntimeError('mock')):
            self.assertEqual(dispatch(),'needs_review')
        self.assertEqual(self.task()['status'],'waiting_user')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),[])

    def test_duplicate_recovery_race(self):
        from concurrent.futures import ThreadPoolExecutor
        self.crash('unknown')
        with ThreadPoolExecutor(max_workers=4) as pool:
            states=list(pool.map(lambda _:resume.reconcile(q), range(8)))
        self.assertEqual(states.count('waiting_user'),1)
        self.assertEqual(len(q.snapshot()['questions']),1)
        self.assertEqual(self.calls(),['A','B'])
        report=local_heartbeat.inspect(self.data,self.data/'hourly')
        self.assertEqual(report['recovery_pending'],1)
        self.assertEqual(report['decision'],'await_answer')
        self.assertEqual(local_heartbeat.desktop_report(self.data)['recovery_pending'],1)

    def test_saved_receipt_repairs_run_history(self):
        import execution_service
        self.crash('saved-B')
        self.assertEqual(resume.reconcile(q),'queued')
        with patch.multiple(execution_service, DATA=self.data, ROOT=self.data/'journal'):
            records=execution_service.journal()
        steps={r['desktop_step']:r for r in records if 'desktop_step' in r}
        self.assertEqual(steps[1]['state'],'done')
        self.assertEqual(steps[1]['output'],'output B')
        self.assertEqual(self.task()['desktop_steps'],{'saved':2,'total':3})
        self.assertEqual(self.calls(),['A','B'])

    def test_drain_does_not_resume(self):
        self.crash('saved-A')
        with q.db() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES('drain_only','true')")
        self.assertEqual(resume.reconcile(q),'queued')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A'])
        q.resume_dispatch()
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_unconfirmed_abrupt_single_prompt(self):
        q.mutate('hold',dict(id=self.tid))
        tid=portable.submit(q,'codex',dict(title='single',prompt='B'))
        self.crash('unknown')
        self.assertEqual(resume.reconcile(q),'waiting_user')
        item,=q.snapshot()['questions']
        self.assertEqual(item['task_id'],tid)
        q.answer(item['id'],resume.OPTIONS[0])
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['B'])
        self.assertEqual(q.snapshot()['tasks'][1]['status'],'done')

    def test_idempotent_submit(self):
        again=portable.submit(q,'codex',dict(title='series',steps=['A','B','C'],id='sample'))
        self.assertEqual(again,self.tid)
        with self.assertRaises(ValueError):
            portable.submit(q,'codex',dict(title='series',steps=['A','D'],id='sample'))
        self.assertEqual(dispatch(),'done')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B','C'])


if __name__=='__main__':
    if len(sys.argv)==2:worker(sys.argv[1])
    else:unittest.main()
