"""Clean-room behavior tests. No installed profiles, external traffic or account access."""
import json, os, sys, tempfile, shutil, sqlite3, unittest, hashlib
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from contextlib import closing
from unittest.mock import patch

class SharedQueue(unittest.TestCase):
    def setUp(self):
        self.base=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ,{'ALWAYS_ON_DATA_DIR':str(self.base),'CODEX_QUEUE_CONFIG':str(self.base/'unused.json')}))
        import queue_store as q, event_scheduler as es, queue_phases as ph, dispatch_control as dc
        import watchdog
        self.enterContext(patch.object(q,'DATA',self.base))
        self.enterContext(patch.object(es,'notify'))
        self.q=q
        self.dc=dc
        self.es=es
        self.ph=ph
        q.snapshot()
        self.b=es.Broker(self.base/'queue.sqlite3')
        watchdog.init(self.b)

    def settle(self,item):
        self.q.finish(item['id'],item['lease'],'done','checked')

    def test_dedup(self):
        q=self.q
        for i in range(2):self.assertEqual('ref',q.add('Item','one',external_id='ref'))
        with self.assertRaises(ValueError):q.add('Item','two',external_id='ref')
        self.assertEqual(len(q.snapshot()['tasks']),1)

    def test_path(self):
        with self.assertRaises(ValueError):self.q.add('Item','one',external_id='../outside')

    def test_priority(self):
        self.q.add('batch','batch',source_rank=3)
        self.q.add('urgent','urgent',source_rank=0)
        self.assertEqual(self.q.claim()['task']['title'],'urgent')

    def test_pause(self):
        q=self.q
        q.add('Sample','alpha')
        q.mutate('pause',{'paused':True})
        self.assertEqual(q.claim()['state'],'paused')
        q.mutate('pause',{'paused':False})
        self.assertEqual(q.claim()['state'],'claimed')

    def test_cancelled_chain(self):
        q=self.q
        a=q.add('A','load orders')
        b=q.add('B','calculate total',depends_on=[a])
        c=q.add('C','share report',depends_on=[b])
        q.add('separate','validate addresses')
        q.cancel(a,'cancel first')
        h=self.dc.tick(q)
        self.assertEqual(set(h['cancel_review']),{b,c})
        t=q.claim()['task']
        self.assertEqual(t['title'],'separate')
        self.settle(t)
        self.assertEqual(q.claim()['state'],'empty')

    def test_intake(self):
        q=self.q
        t=q.add('request','two steps',kind='intake')
        token=q.claim()['task']['lease']
        ids=q.plan(t,token,[dict(title='A',prompt='export',key='a'),dict(title='B',prompt='verify',key='b',depends_on=['a'])])
        self.assertEqual(q.claim(ids['b'])['state'],'empty')
        self.settle(q.claim()['task'])
        self.assertEqual(q.claim()['task']['id'],ids['b'])

    def test_similarity(self):
        q=self.q
        for key in ['web','wx-chat']:q.add('Compare','check invoice lines',external_id=key)
        c=q.claim()
        self.assertTrue(c.get('intake_review'))
        with self.assertRaises(ValueError):self.settle(c['task'])

    def test_explicit_tasks_do_not_force_intake(self):
        q=self.q
        for key in ['one','two']:q.add('Compare','check invoice lines',external_id=key)
        self.assertNotIn('intake_review',q.claim())

    def test_phase(self):
        q=self.q
        t=q.add('feature','verify data')
        self.ph.add(q,dict(id='build',task_id=t,executor='codex',work_type='development',prompt='build'))
        self.assertEqual(q.claim()['state'],'empty')
        phase=self.ph.claim(q,phase_id='build')['phase']
        self.assertEqual(q.claim()['state'],'busy')
        self.ph.finish(q,'build',phase['lease'],'tested')
        self.assertEqual(q.snapshot()['tasks'][0]['status'],'queued')

    def test_no_provider_handoff(self):
        self.assertEqual(self.ph.claim(self.q,executor='external')['state'],'requires_provider_probe')

    def test_time(self):
        q=self.q
        q.add('future','later',not_before='2099-01-01T00:00:00Z')
        self.assertEqual(q.claim()['state'],'empty')
        with self.assertRaises(ValueError):q.add('naive','later',not_before='2099-01-01')

    def test_quota(self):
        q=self.q
        t=q.add('task','one')
        lease=q.claim()['task']['lease']
        q.finish(t,lease,'waiting_quota','pause','2099-01-01T00:00:00Z')
        self.assertEqual(q.claim()['state'],'empty')

    def test_wrong_lease(self):
        q=self.q
        i=q.add('A','alpha')
        a=q.claim()['task']
        self.assertEqual(q.claim()['state'],'busy')
        with self.assertRaises(ValueError):q.finish(i,'wrong','done','ok')
        self.settle(a)
        with self.assertRaises(ValueError):self.settle(a)

    def test_checkpoint(self):
        q=self.q
        t=q.add('A','alpha')
        a=q.claim()['task']
        file=self.base/'output.txt'
        file.write_bytes(b'new')
        digest=hashlib.sha256(b'alpha').hexdigest()
        q.checkpoint(t,a['lease'],dict(key='compile',stage='verify',input_sha256=digest,artifacts=[str(file)]))
        q.finish(t,a['lease'],'needs_review','review')
        file.write_bytes(b'changed')
        with self.assertRaises(ValueError):q.recover(t,dict(decision='verified_continue',reason='checked',input_sha256=digest))

    def test_decision(self):
        q=self.q
        t=q.add('choose','one')
        question=q.ask(t,q.claim()['task']['lease'],'Select output format?',['CSV','JSON'])
        self.assertEqual(q.claim()['state'],'empty')
        q.answer(question,'CSV')
        self.assertIn('CSV',q.claim()['task']['prompt'])
        with self.assertRaises(ValueError):q.answer(question,'JSON')

    def test_dispatch(self):
        q=self.q
        t=q.add('test','run')
        for _ in range(2):self.es.reconcile_queue(self.b,q.snapshot())
        self.assertEqual(len(self.b.snapshot()['outbox']),1)
        self.assertEqual(q.snapshot()['tasks'][0]['status'],'queued')
        self.settle(q.claim()['task'])
        self.assertEqual(self.b.snapshot()['outbox'][0]['state'],'execution_started')

    def test_offline_runner(self):
        import always_on,execution_log
        q=self.q
        q.add('a','ok',runner_request=dict(adapter='fixture',runner='',project='',group=''))
        self.assertEqual(always_on.run_one('external'),'changed')
        self.assertEqual(always_on.run_one('fixture'),'done')
        self.assertEqual(execution_log.read(self.base/'journal')[0]['state'],'done')

    def test_manual_ownership(self):
        import always_on
        self.q.add('manual','waiting')
        self.assertEqual(always_on.run_one('fixture'),'changed')
        self.assertEqual(self.q.snapshot()['tasks'][0]['status'],'queued')

    def test_external(self):
        import runner_adapters
        with patch.dict(os.environ,{'ALWAYS_ON_RUNNERS':str((Path(__file__).resolve().parents[1]/'examples/runners'))}):
            self.assertIn('Reviewed',runner_adapters.external('sample','check')[0])
            with self.assertRaises(ValueError):runner_adapters.external('sample','../check')

    def test_inbox(self):
        import local_inbox
        self.q.add('local','never send this text')
        self.settle(self.q.claim()['task'])
        self.assertGreater(local_inbox.sync(self.base),0)
        self.assertEqual(local_inbox.sync(self.base),0)
        self.assertNotIn('never send',str(local_inbox.recent(self.base)))

    def test_preview(self):
        import feishu
        with patch('subprocess.run',side_effect=AssertionError('offline')):
            self.assertIn('preview',feishu.dispatch(self.base,test=True)[0])

    def test_summary_guard(self):
        import owner_channels
        with self.assertRaises(ValueError):owner_channels.summary('Q-abc','【进展】请查看任务进度，等待进一步决策。')
        with self.assertRaises(ValueError):owner_channels.summary('Q-abc','【请决策】请问可以提供密码以便继续核对吗？')

    def test_no_sender(self):
        from queue_config import load,WECHAT
        self.assertFalse(load()['email_enabled'])
        self.assertFalse(WECHAT)
        # Windows TEMP may use an 8.3 alias for the same directory.
        self.assertTrue(load()['data_dir'].samefile(self.base))

if __name__=='__main__':unittest.main()
