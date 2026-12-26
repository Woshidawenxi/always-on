"""Disposable local repositories, real Git, no model requests."""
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
import cli, desktop_resume as resume, event_scheduler, queue_store as q
import runner_adapters as adapters, task_worktree as wt

MAC = (APP/'portable.py').is_file()
if MAC:
    import portable, connect


def dispatch():
    if not MAC:
        return cli.run_one('codex')
    with q.db() as db:
        jobs = portable.local_candidates(db, q.now())
    return cli.run_one('desktop', admitted=jobs)


def stop_abruptly(prompt, *args, workspace):
    (workspace/'partial').write_text(prompt)
    os._exit(73)


class Worktrees(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = self.root/'源 repo'
        self.data = self.root/'data'
        self.repo.mkdir()
        self.data.mkdir()
        self.enterContext(patch.dict(os.environ, dict(
            ALWAYS_ON_DATA_DIR=str(self.data), ALWAYS_ON_CONFIG=str(self.root/'config.json'),
            HOME=str(self.root), USERPROFILE=str(self.root), ALWAYS_ON_ALLOW_IDLE_SLEEP='1',
            ALWAYS_ON_DESKTOP_LOCAL='1' if MAC else '0')))
        self.enterContext(patch.object(q,'DATA',self.data))
        self.enterContext(patch.object(event_scheduler,'notify'))
        if MAC:
            self.enterContext(patch.object(connect, 'find', return_value='fake'))
        q.mutate('pause', dict(paused=False))
        self.git('init','-q')
        (self.repo/'.gitignore').write_text('ignored\n')
        self.commit('original')
        self.calls=[]

    def git(self, *args):
        return wt.git(self.repo, *args)

    def commit(self, text):
        (self.repo/'file').write_text(text)
        self.git('add','.')
        self.git('-c','commit.gpgsign=false','-c','user.name=Test','-c','user.email=test@example.invalid',
                 'commit','-qm','snapshot')

    def submit(self, tid='alpha', steps=('edit','finish'), repo=None):
        repo = str(self.repo if repo is None else repo)
        job = dict(id=tid, steps=list(steps), title=tid, repo=repo)
        if MAC:
            return portable.submit(q,'codex',job)
        meta = dict(adapter='codex',runner='',project='',group='',delay=0,steps=list(steps),repo=repo)
        return q.add(tid,resume.outline(list(steps)),external_id=tid,runner_request=meta)

    def mock(self, fn):
        return patch.object(adapters,'desktop' if MAC else 'codex',side_effect=fn)

    def pause(self, prompt, *args, workspace):
        self.calls.append((prompt,workspace))
        (workspace/'file').write_text('private')
        (workspace/'extra').touch()
        q.mutate('pause', dict(paused=True))
        return 'saved',1

    def paused(self):
        self.submit()
        with self.mock(self.pause):
            self.assertEqual(dispatch(),'queued')
        return self.calls[0][1]

    def test_pause_interleave_resume_and_cleanup(self):
        self.submit()
        original=self.git('rev-parse','HEAD')
        self.commit('new head')
        self.assertEqual(self.submit(),'alpha')
        self.assertEqual(wt.inspect(q,'alpha')['base'],original)
        (self.repo/'file').write_text('uncommitted')
        a=self.paused()
        with self.assertRaises(wt.WorkspaceError):
            wt.remove_clean(q,'alpha')
        self.assertEqual(wt.git(a,'show','HEAD:file'),'original')
        q.mutate('hold',dict(id='alpha'))
        self.submit('beta',('audit',))
        q.mutate('pause',dict(paused=False))
        def run(prompt,*args,workspace):
            self.calls.append((prompt,workspace))
            return (workspace/'file').read_text(),1
        with self.mock(run):
            self.assertEqual(dispatch(),'done')
            b=self.calls[-1][1]
            self.assertNotEqual(a,b)
            self.assertEqual((b/'file').read_text(),'new head')
            self.assertFalse((b/'extra').exists())
            q.mutate('resume',dict(id='alpha'))
            self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls,[('edit',a),('audit',b),('finish',a)])
        self.assertEqual((a/'file').read_text(),'private')
        self.assertEqual((self.repo/'file').read_text(),'uncommitted')
        self.assertNotIn(str(self.repo),str(q.snapshot()))
        self.assertTrue(wt.inspect(q,'alpha')['dirty'])
        with self.assertRaises(wt.WorkspaceError):
            wt.remove_clean(q,'alpha')
        (b/'ignored').touch()
        with self.assertRaises(wt.WorkspaceError):
            wt.remove_clean(q,'beta')
        (b/'ignored').unlink()
        branch=wt.remove_clean(q,'beta')['branch']
        self.assertFalse(b.exists())
        self.assertEqual(self.git('rev-parse',branch),self.git('rev-parse','HEAD'))
        self.assertEqual(wt.inspect(q,'beta')['state'],'removed')
        self.assertTrue((a/'extra').exists())

    def test_abrupt_exit_requires_review_then_uses_same_workspace(self):
        self.submit()
        result=subprocess.run([sys.executable,'-IB',str(Path(__file__).resolve()),'crash'],
                              cwd=self.root,timeout=25)
        self.assertEqual(result.returncode,73)
        self.assertEqual(resume.reconcile(q),'waiting_user')
        self.assertEqual(dispatch(),'idle')
        a=Path(wt.inspect(q,'alpha')['path'])
        self.assertEqual((a/'partial').read_text(),'edit')
        q.answer(q.snapshot()['questions'][0]['id'],resume.OPTIONS[0])
        with self.mock(self.pause):
            self.assertEqual(dispatch(),'done')
        self.assertEqual(self.calls,[('finish',a)])

    def test_missing_checkout_stops_before_agent(self):
        path=self.paused()
        path.rename(path.parent/'preserved')
        q.mutate('pause',dict(paused=False))
        with self.mock(self.pause) as run:
            self.assertEqual(dispatch(),'needs_review')
            run.assert_not_called()
        self.assertFalse(path.exists())
        self.assertTrue((path.parent/'preserved'/'extra').exists())

    def test_hidden_index_edits_cannot_be_cleaned(self):
        self.submit(steps=('audit',))
        with self.mock(lambda *a,**kw:('ok',1)):
            self.assertEqual(dispatch(),'done')
        path=Path(wt.inspect(q,'alpha')['path'])
        wt.git(path,'update-index','--assume-unchanged','file')
        (path/'file').write_text('hidden edit')
        with self.assertRaises(wt.WorkspaceError):
            wt.remove_clean(q,'alpha')
        self.assertEqual((path/'file').read_text(),'hidden edit')

    def test_pause_during_checkout_does_not_call_agent(self):
        self.submit()
        prepare=wt.prepare
        def pause(*args):
            path=prepare(*args)
            q.mutate('pause',dict(paused=True))
            return path
        with patch.object(wt,'prepare',side_effect=pause),self.mock(self.pause) as run:
            self.assertEqual(dispatch(),'queued')
            run.assert_not_called()
        path=Path(wt.inspect(q,'alpha')['path'])
        q.mutate('pause',dict(paused=False))
        with self.mock(self.pause):
            self.assertEqual(dispatch(),'queued')
        self.assertEqual(self.calls,[('edit',path)])

    def test_branch_swap_refused(self):
        path=self.paused()
        wt.git(path,'checkout','-q','-b','different')
        q.mutate('pause',dict(paused=False))
        with self.mock(self.pause) as run:
            self.assertEqual(dispatch(),'needs_review')
            run.assert_not_called()

    def test_reject_untrusted_or_ambiguous_location(self):
        nested=self.repo/'nested'
        nested.mkdir()
        for path in ('', '.', nested, self.root, self.data, '//server/share'):
            with self.assertRaises(ValueError):
                self.submit(repo=path)
        self.assertEqual(q.snapshot()['tasks'],[])

    def test_recover_interrupted_checkout_registration(self):
        self.submit()
        with q.db() as db:
            row=wt.lookup(db,'alpha')
            db.execute("UPDATE task_worktrees SET state='creating'")
        path,branch=wt.locations(self.data,row)
        self.git('worktree','add','-b',branch,'--',str(path),row['base'])
        with self.mock(self.pause):
            self.assertEqual(dispatch(),'queued')
        self.assertEqual(self.calls,[('edit',path)])

    def test_agent_cwd_and_no_inherited_git_override(self):
        fake=json.dumps(dict(type="item.completed",item=dict(type="agent_message",text="answer"))) + '\n{"type":"turn.completed"}'
        with patch.dict(os.environ,{'GIT_DIR':'elsewhere','GIT_INDEX_FILE':'other'}), \
             patch.object(adapters.shutil,'which',return_value='fake'), \
             patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,fake)) as run:
            for alias in (['codex','claude','workbuddy','kimi','antigravity','deepseek'] if MAC else ['codex']):
                if MAC:
                    adapters.desktop('test',alias,workspace=self.repo)
                else:
                    adapters.codex('test',workspace=self.repo)
                self.assertEqual(run.call_args.kwargs['cwd'],self.repo)
                self.assertNotIn('GIT_DIR',run.call_args.kwargs['env'])
                self.assertNotIn('GIT_INDEX_FILE',run.call_args.kwargs['env'])
                if alias=='codex':
                    self.assertIn('read-only',run.call_args.args[0])
        self.assertFalse((self.repo/'login.yml').exists())

    def test_local_python_runner(self):
        (self.root/'bridge.py').write_text(
            'from pathlib import Path\nPath("private").touch()\nprint(\'{"result":"ok"}\')\n')
        with patch.dict(os.environ,{'ALWAYS_ON_RUNNERS':str(self.root)}):
            if MAC:
                self.submit()
                with self.mock(lambda p,*a,workspace:adapters.external(p,'bridge',workspace=workspace)):
                    self.assertEqual(dispatch(),'done')
            else:
                meta=dict(adapter='external',runner='bridge',project='',group='',delay=0,repo=str(self.repo))
                q.add('alpha','write',external_id='alpha',runner_request=meta)
                self.assertEqual(cli.run_one('external'),'done')
        self.assertTrue((Path(wt.inspect(q,'alpha')['path'])/'private').exists())
        self.assertFalse((self.repo/'private').exists())


if __name__=='__main__' and sys.argv[1:]==['crash']:
    assert q.DATA.resolve() == Path.cwd().resolve()/'data'
    with patch.object(adapters,'desktop' if MAC else 'codex',side_effect=stop_abruptly):
        dispatch()
