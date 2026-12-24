import os,sys,json,time,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import local_heartbeat as h, direct_setup as setup, first_run as f, personal_channels as pc

class DesktopDiagnostics(unittest.TestCase):
    def setUp(self):
        self.data=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(pc,'HOME',self.data/'local'))
        self.enterContext(patch.dict(os.environ,{'ALWAYS_ON_GOOGLE_CLIENT_ID':'','ALWAYS_ON_GOOGLE_CLIENT_SECRET':''}))
        self.net=self.enterContext(patch.object(pc,'fetch',side_effect=AssertionError('external traffic')))
        self.browser=self.enterContext(patch('webbrowser.open'))
        self.addCleanup(self.net.assert_not_called)
        self.addCleanup(self.browser.assert_not_called)
    def client(self):
        self.enterContext(patch.object(pc,'oauth_ready',return_value=True))
    def test_report_does_not_initialize_or_schedule(self):
        self.assertEqual(h.desktop_report(self.data)['freshness'],'unknown')
        self.assertEqual(f.gmail_report(self.data)['state'],'client_missing')
        self.assertEqual(list(self.data.iterdir()),[])
    def test_test_is_not_an_opt_in(self):
        pc.host_receipt(self.data,'123456789','123456789')
        report=setup.run(self.data)['gmail']
        self.assertTrue(report['host_tested'])
        self.assertFalse(report['enabled'])
        self.assertEqual(report['state'],'client_missing')
        self.assertEqual(setup.run(self.data,'connect',['gmail']),{'gmail':'client_missing'})
        self.assertEqual(setup.run(self.data,'enable',['gmail']),{'error':'receipt'})
        self.client()
        self.assertEqual(f.gmail_report(self.data)['state'],'consent_required')
    def test_distinct_background_receipt_and_loss(self):
        self.client()
        with f.store(self.data) as db:
            db.execute("insert into tests values('gmail','google-oauth','fingerprint',1)")
        self.assertEqual(setup.run(self.data,'enable',['gmail']),{'error':'reauthorize'})
        pc.save(self.data,'gmail',dict(identity='fingerprint',refresh='mock-value'))
        self.assertEqual(f.gmail_report(self.data)['state'],'verified_off')
        self.assertTrue(setup.run(self.data,'enable',['gmail'])['ok'])
        self.assertEqual(f.gmail_report(self.data)['state'],'enabled')
        with f.store(self.data) as db:
            db.execute("insert into deliveries values(1,'gmail','uncertain')")
        self.assertEqual(f.gmail_report(self.data)['state'],'delivery_unconfirmed')
        pc.save(self.data,'gmail',dict(identity='changed',refresh='mock-value'))
        report=f.gmail_report(self.data)
        self.assertEqual(report['state'],'reauthorize')
        self.assertNotIn('mock-value',json.dumps(report))
        self.assertTrue(setup.run(self.data,'disable',['gmail'])['ok'])
        self.assertFalse(f.gmail_report(self.data)['enabled'])
    def test_local_heartbeat_is_independent(self):
        now=int(time.time())
        with sqlite3.connect(self.data/'queue.sqlite3') as c:
            c.executescript('create table settings(key,value);create table tasks(status);')
        h.inspect(self.data,self.data/'hourly',now)
        report=h.desktop_report(self.data,now+3600)
        self.assertFalse(report['posts_to_chat'] or report['invokes_model'])
        self.assertEqual(report['worker_signal'],'unknown')
        self.assertEqual(report['freshness'],'fresh')
        self.assertEqual(h.desktop_report(self.data,now+3901)['freshness'],'stale')
        (self.data/'hourly/status.json').write_text('broken')
        self.assertEqual(h.desktop_report(self.data)['freshness'],'unknown')

    def test_desktop_provision(self):
        import json,os
        source=self.data/'download.json'
        doc=dict(client_id='example-0000'+'.apps.googleusercontent.com',
                 client_secret='fixture_'+'0'*18,auth_uri='https://example.invalid')
        for invalid in ({'web':doc},{'refresh_token':'test'},{'installed':{}}):
            source.write_text(json.dumps(invalid))
            with self.assertRaises(ValueError):pc.provision(source)
        source.write_text(json.dumps({'installed':doc}))
        self.assertEqual(pc.provision(source),'installed')
        self.assertEqual(pc.provision(source),'unchanged')
        self.assertTrue(pc.oauth_ready())
        self.assertEqual(f.gmail_report(self.data)['state'],'consent_required')
        self.assertEqual(set(pc.client()),{'client_id','client_secret'})
        self.assertNotIn('example.invalid',pc.issuer_file().read_text())
        self.assertNotIn(doc['client_secret'],json.dumps(setup.run(self.data)))
        source.write_text(json.dumps({'installed':dict(doc,client_secret='changed_'+'0'*18)}))
        with self.assertRaises(ValueError):pc.provision(source)
        if os.name=='posix':
            self.assertEqual(pc.issuer_file().stat().st_mode & 0o777,0o600)
            pc.issuer_file().chmod(0o644)
            self.assertFalse(pc.oauth_ready())
    def test_review_no_claim_or_task_data(self):
        import host_review,portable,queue_store as q
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch('event_scheduler.notify'))
        self.enterContext(patch('connect.find',return_value='fixture-cli'))
        policy=next((Path(__file__).resolve().parents[1]/'docs').glob('heartbeat.*.md'))
        q.mutate('pause',dict(paused=True))
        first=portable.submit(q,'codex',dict(title='PRIVATE_TITLE',prompt='PRIVATE_PROMPT'))
        second=portable.submit(q,'claude',dict(title='PRIVATE_2',prompt='other',after=[first]))
        self.assertEqual(host_review.packet(self.data,policy)['mode'],'paused')
        q.mutate('pause',dict(paused=False))
        db=self.data/'queue.sqlite3'
        before=db.read_bytes()
        info=host_review.packet(self.data,policy)
        self.assertIsNotNone(info['first_candidate_ref'])
        self.assertEqual(info['counts'],{'candidate':1,'gated':1})
        self.assertEqual(info['rules'].count('## '),13)
        self.assertEqual(host_review.packet(self.data,policy,'unrelated')['items'],[])
        self.assertNotIn('PRIVATE',json.dumps(info))
        self.assertEqual(before,db.read_bytes())
        with q.db() as conn:
            conn.execute("UPDATE tasks SET status='running',lease='test-only' WHERE id=?",(first,))
        info=host_review.packet(self.data,policy)
        self.assertEqual(info['mode'],'busy')
        self.assertIsNone(info['first_candidate_ref'])
    def test_desktop_checks_admission_and_continues_without_chat(self):
        import portable,queue_store as q,runner_adapters
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch('event_scheduler.notify'))
        self.enterContext(patch('connect.find',return_value='fixture-cli'))
        self.enterContext(patch('runner_adapters.codex',side_effect=AssertionError('unexpected Codex')))
        self.enterContext(patch.dict(os.environ,{'ALWAYS_ON_DESKTOP_LOCAL':'1'}))
        q.mutate('pause',dict(paused=True))
        a=portable.submit(q,'claude',dict(title='approved A',prompt='private-input-a'))
        b=portable.submit(q,'kimi',dict(title='approved B',prompt='private-input-b',after=[a]))
        held=portable.submit(q,'kimi',dict(title='unapproved',prompt='changed'))
        wait=q.add('prior decision','private-observation')
        with q.db() as db:
            db.execute("UPDATE tasks SET status='waiting_user' WHERE id=?",(wait,))
            db.execute("UPDATE tasks SET prompt='modified' WHERE id=?",(held,))
        def inspect():
            return h.inspect(self.data,self.data/'hourly')
        self.assertEqual(inspect()['decision'],'paused')
        q.mutate('pause',dict(paused=False))
        receipt=inspect()
        self.assertEqual((receipt['decision'],receipt['eligible']),('eligible',1))
        self.assertNotIn('private-',(self.data/'hourly/ticks.jsonl').read_text())
        seen=[]
        def invoke(prompt,agent):
            seen.append((agent,prompt))
            self.assertEqual(inspect()['decision'],'busy')
            return 'verified fixture result',None
        self.enterContext(patch.object(runner_adapters,'desktop',side_effect=invoke))
        stop=portable.start(q)
        try:
            for _ in range(160):
                if inspect()['decision']=='no_admission':break
                time.sleep(.05)
            self.assertTrue(stop.alive())
        finally:stop()
        self.assertEqual(seen,[('claude','private-input-a'),('kimi','private-input-b')])
        with q.db() as db:
            status=dict(db.execute('SELECT id,status FROM tasks'))
        self.assertEqual(status,{a:'done',b:'done',held:'queued',wait:'waiting_user'})
        self.assertEqual(inspect()['decision'],'no_admission')
    def test_due_time_and_shutdown_flags(self):
        import portable,queue_store as q
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch('event_scheduler.notify'))
        self.enterContext(patch('connect.find',return_value='fixture-cli'))
        q.mutate('pause',dict(paused=False))
        task=portable.submit(q,'claude',dict(title='delayed',prompt='example'))
        with q.db() as db:
            db.execute("update tasks set not_before='2099-01-01T00:00:00+00:00' where id=?",(task,))
        def action():return h.inspect(self.data,self.data/'hourly')['decision']
        self.assertEqual(action(),'gated')
        with q.db() as db:
            db.execute("update tasks set not_before=NULL where id=?",(task,))
            db.execute("insert or replace into settings values('drain_only','true')")
        self.assertEqual(action(),'draining')
        with q.db() as db:
            db.execute("update settings set value='false' where key='drain_only'")
            db.execute("update tasks set status='waiting_user' where id=?",(task,))
        self.assertEqual(action(),'await_answer')
