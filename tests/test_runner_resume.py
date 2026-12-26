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
import cli, desktop_resume as resume, execution_log, heartbeat_check, watchdog, event_scheduler
import queue_store as q
import runner_adapters


def dispatch():
    return cli.run_one('codex')


def submit(q, mode, job):
    meta=dict(adapter=mode,runner='',project='',group='',delay=0)
    if 'steps' in job:
        prompt=resume.outline(job['steps'])
        meta['steps']=job['steps']
    else:
        prompt=job['prompt']
    return q.add(job['title'],prompt,external_id=job.get('id'),depends_on=job.get('after'),
                 runner_request=meta)


def call(prompt):
    with (q.DATA/'calls').open('a') as file:
        file.write(prompt+'\n')
        file.flush()
        os.fsync(file.fileno())
    return 'output '+prompt, 1


def worker(stage):
    assert q.DATA.resolve() == Path.home().resolve()/'data'
    finish, register = execution_log.finish, q.claim
    def do(prompt):
        result = call(prompt)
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
    event_scheduler.notify=lambda:None
    runner_adapters.codex, execution_log.finish, q.claim = do, wrote, claim
    dispatch()
    raise AssertionError('Exit point was not reached')


class Resume(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.data = self.root/'data'
        self.data.mkdir()
        self.env = dict(HOME=str(self.root),TMPDIR=str(self.root),PATH='/usr/bin:/bin',
                        ALWAYS_ON_DATA_DIR=str(self.data),
                        ALWAYS_ON_CONFIG=str(self.root/'config.local.json'))
        if os.name=='nt':
            self.env.update({s:os.environ[s] for s in ('SYSTEMROOT','WINDIR','PATH') if s in os.environ})
            self.env.update(TEMP=str(self.root), TMP=str(self.root), USERPROFILE=str(self.root))
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch.dict(os.environ,self.env))
        self.enterContext(patch.object(event_scheduler,'notify'))
        self.broker=event_scheduler.Broker(self.data/'queue.sqlite3')
        watchdog.init(self.broker)
        self.enterContext(patch.object(runner_adapters,'codex',side_effect=call))
        q.mutate('pause',dict(paused=False))
        self.tid=submit(q,'codex',dict(title='series',steps=['A','B','C'],id='sample'))

    def proc(self,stage):
        return subprocess.Popen([sys.executable,'-IB','-X','utf8',str(Path(__file__).resolve()),stage],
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
        submit(q,'codex',dict(title='after',prompt='dependent',after=[self.tid]))
        submit(q,'codex',dict(title='unrelated',prompt='unrelated'))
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
                self.assertEqual(resume.owner_state(self.data),'active')
                inflight=heartbeat_check.inflight(q.snapshot(),{})
                self.assertEqual(inflight[0]['worker_signal'],'active')
                for now in [0,1800,43200]:
                    watchdog.supervise_leases(q,self.broker,q.snapshot(),now)
                watchdog.tick(q,self.broker,{'data_dir':self.data},q.snapshot())
                self.assertEqual(resume.reconcile(q),'active')
                self.assertEqual(dispatch(),'busy')
                self.assertEqual(self.task()['status'],'running')
                self.assertEqual(q.snapshot()['questions'],[])
            finally:
                proc.kill()
                proc.wait(5)
        self.assertEqual(resume.owner_state(self.data),'interrupted')
        self.assertEqual(heartbeat_check.inflight(q.snapshot(),{})[0]['action'],'review')
        self.assertEqual(self.task()['status'],'running')
        watchdog.tick(q,self.broker,{'data_dir':self.data},q.snapshot())
        self.assertEqual(self.task()['status'],'waiting_user')
        self.assertEqual(self.calls(),['A','B'])

    def test_startup_dispatch(self):
        self.crash('saved-B')
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.task()['status'],'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_work_once_entrypoint(self):
        q.mutate('hold',dict(id=self.tid))
        def cmd(*args):
            with patch.object(sys,'argv',['always_on','--adapter','fixture',*args]):
                cli.main()
        cmd('add','batch','--request-id','same','--step','first','--step','last')
        cmd('work','--once')
        cmd('work','--once')
        task=q.snapshot()['tasks'][1]
        self.assertEqual(task['result'],'Fixture · FIRST\n\nFixture · LAST')
        self.assertEqual(task['attempts'],1)

    def test_external_adapter(self):
        q.mutate('hold',dict(id=self.tid))
        q.add('other','request',runner_request=dict(adapter='external',runner='review',
             project='',group='',delay=0))
        with patch.object(runner_adapters,'external',return_value=('external ok',0)) as external:
            self.assertEqual(dispatch(),'changed')
            self.assertEqual(cli.run_one('external'),'done')
            external.assert_called_once_with('request','review')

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
        def pause(prompt):
            q.mutate('pause',dict(paused=True))
            return call(prompt)
        with patch.object(runner_adapters,'codex',side_effect=pause):
            self.assertEqual(dispatch(),'queued')
        self.assertEqual(self.calls(),['A'])
        self.assertEqual(dispatch(),'idle')
        q.mutate('pause',dict(paused=False))
        self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls(),['A','B','C'])

    def test_error_is_not_automatic_retry(self):
        with patch.object(runner_adapters,'codex',side_effect=RuntimeError('mock')):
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
        tid=submit(q,'codex',dict(title='single',prompt='B'))
        self.crash('unknown')
        self.assertEqual(resume.reconcile(q),'waiting_user')
        item,=q.snapshot()['questions']
        self.assertEqual(item['task_id'],tid)
        q.answer(item['id'],resume.OPTIONS[0])
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['B'])
        self.assertEqual(q.snapshot()['tasks'][1]['status'],'done')

    def test_idempotent_submit(self):
        again=submit(q,'codex',dict(title='series',steps=['A','B','C'],id='sample'))
        self.assertEqual(again,self.tid)
        with self.assertRaises(ValueError):
            submit(q,'codex',dict(title='series',steps=['A','D'],id='sample'))
        self.assertEqual(dispatch(),'done')
        self.assertEqual(dispatch(),'idle')
        self.assertEqual(self.calls(),['A','B','C'])


if __name__=='__main__':
    if len(sys.argv)==2:worker(sys.argv[1])
    else:unittest.main()
