"""Foreground chat checkpoints, in a private queue with no model or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0, str(APP))
import chat_steps
import event_scheduler
import queue_store as q


class ChatSteps(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(q,'DATA',self.root))
        self.enterContext(patch.object(event_scheduler,'notify'))
        q.snapshot()
        q.mutate('pause', {'paused':False})
        self.tid = q.add('Release draft','Check reports, then draft release notes')
        self.lease = q.claim(self.tid)['task']['lease']
        self.goals = ['Check reports','Draft release notes']

    def progress(self, **kw):
        return chat_steps.progress(q,self.tid,self.lease,**kw)

    def invoke(self, **kw):
        env = dict(os.environ, ALWAYS_ON_DATA_DIR=str(self.root),
                   ALWAYS_ON_CONFIG=str(self.root/'empty.json'))
        data = json.dumps(dict(id=self.tid,lease=self.lease,**kw)).encode()
        result = subprocess.run([sys.executable,'-IB','-X','utf8',str(APP/'chat_steps.py')],
                                env=env,input=data,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn(self.lease.encode(),result.stdout)
        return json.loads(result.stdout)

    def test_resume_across_processes(self):
        first=self.invoke(goals=self.goals)
        self.assertEqual(self.invoke(goals=self.goals),first)
        second=self.invoke(token=first['token'],evidence='Two reports matched')
        self.assertEqual(self.invoke(),second)
        self.assertEqual(second['saved'],['Two reports matched'])
        self.assertEqual(second['next_goal'],self.goals[1])
        self.assertRaises(ValueError,self.progress,token=first['token'],evidence='duplicate')
        self.assertRaises(ValueError,q.finish,self.tid,self.lease,'done','partial')
        final=self.invoke(token=second['token'],evidence='Verified notes against both reports')
        self.assertEqual(final['action'],'final_check')
        q.finish(self.tid,self.lease,'done','Mapped reports to release notes')
        self.assertEqual(q.snapshot()['tasks'][0]['attempts'],1)
        self.assertRaises(ValueError,self.progress)

    def test_changed_plan_or_input(self):
        self.progress(goals=self.goals)
        self.assertRaises(ValueError,self.progress,goals=['Other work'])
        with q.db() as c:
            c.execute("UPDATE tasks SET prompt='changed' WHERE id=?",(self.tid,))
        self.assertRaises(ValueError,self.progress)

    def test_wrong_owner_or_paused(self):
        self.assertRaises(ValueError,chat_steps.progress,q,self.tid,'stale',goals=self.goals)
        q.mutate('pause',{'paused':True})
        self.assertRaises(ValueError,self.progress,goals=self.goals)

    def test_interrupted_operation_and_answer(self):
        first=self.progress(goals=self.goals)
        second=self.progress(token=first['token'],evidence='Two issues found')
        pending=self.progress(token=second['token'],before='Check draft ID')
        self.assertEqual(self.progress()['action'],'verify')
        self.assertRaises(ValueError,self.progress,token=pending['token'],before='Repeat')
        question=q.ask(self.tid,self.lease,'Is there already a draft?',[])
        q.answer(question,'Yes, check the draft')
        self.lease=q.claim(self.tid)['task']['lease']
        result=self.progress()
        self.assertEqual(result['saved'],['Two issues found'])
        self.assertEqual(result['verify_first'],'Check draft ID')
        self.assertRaises(ValueError,self.progress,token=pending['token'],evidence='stale')
        self.assertEqual(self.progress(token=result['token'],evidence='Draft 45 verified')['action'],'final_check')

    def test_invalid_plans_and_receipts(self):
        for goals in ([], [''], ['A','A'], ['one']*33, 'line one\nline two'):
            self.assertRaises(ValueError,self.progress,goals=goals)
        first=self.progress(goals=self.goals)
        for evidence in ('','done',self.goals[0]):
            self.assertRaises(ValueError,self.progress,token=first['token'],evidence=evidence)
        second=self.progress(token=first['token'],evidence='Checked 2 reports')
        self.assertRaises(ValueError,self.progress,token=second['token'],evidence='Checked 2 reports')

    def test_answer_never_clears_uncertain_checkpoint(self):
        self.progress(goals=self.goals)
        q.checkpoint(self.tid,self.lease,dict(stage='verify',input_sha256='1'*64,side_effects='uncertain'))
        question=q.ask(self.tid,self.lease,'Which draft?',[])
        q.answer(question,'The first')
        with q.db() as db:
            self.assertTrue(q.recovery.unresolved(db,self.tid))

    def test_pause_before_final_acceptance(self):
        first=self.progress(goals=['Check reports'])
        self.progress(token=first['token'],evidence='Checked both reports')
        q.mutate('pause',{'paused':True})
        self.assertRaises(ValueError,q.finish,self.tid,self.lease,'done','Report verified')

    def test_missing_receipt(self):
        first=self.progress(goals=self.goals)
        self.progress(token=first['token'],evidence='Both reports checked')
        with q.db() as c:
            c.execute("DELETE FROM checkpoints WHERE checkpoint_key='chat-v1:step:1'")
        self.assertRaises(ValueError,self.progress)
        self.assertRaises(ValueError,q.finish,self.tid,self.lease,'done','partial')

    def test_runner_is_never_adopted(self):
        q.finish(self.tid,self.lease,'done','Legacy single task')
        self.tid=q.add('Other','Unrelated',runner_request={'adapter':'codex'})
        self.lease=q.claim(self.tid)['task']['lease']
        self.assertRaises(ValueError,self.progress,goals=self.goals)

    def test_preexisting_unknown_effect(self):
        q.checkpoint(self.tid,self.lease,dict(stage='verify',input_sha256='1'*64,side_effects='uncertain'))
        self.assertRaises(ValueError,self.progress,goals=self.goals)
