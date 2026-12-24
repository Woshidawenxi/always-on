import os, sys, json, sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import first_run as f

class Setup(unittest.TestCase):
    def setUp(self):
        self.path=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db=self.enterContext(__import__('contextlib').closing(sqlite3.connect(self.path/'queue.sqlite3')))
        self.db.execute('create table events(id integer primary key, event text)')
        self.db.execute('create table settings(key text primary key,value text)')
        self.send=self.enterContext(patch.object(f,'deliver',return_value='proof'))
        self.enterContext(patch.object(f,'ready',return_value=True))
        self.p=dict(profile='mine',mail='owner@example.invalid',events=['done','blocked','question'],channels=['feishu'])
    def call(self,action,rev=0,**kw):
        return f.update(self.path,dict(action=action,revision=rev,prefs=self.p,**kw))
    def add(self,*events):
        self.db.executemany('insert into events(event) values(?)',[(e,) for e in events])
        self.db.commit()
    def enable(self):
        self.assertTrue(self.call('test',channel='feishu',confirm=True)['ok'])
        self.assertTrue(self.call('save')['ok'])
        self.send.reset_mock()
    def test_optional(self):
        self.assertTrue(f.first(self.path))
        self.assertTrue(self.call('skip')['ok'])
        self.assertFalse(f.first(self.path))
        self.assertEqual('stale',self.call('save')['error'])
        self.assertFalse(f.inspect(self.path)['prefs']['channels'])
        self.send.assert_not_called()
    def test_no_unverified_channel(self):
        self.assertEqual(self.call('save')['error'],'test')
        self.assertEqual(self.call('test',channel='feishu')['error'],'unavailable')
        self.send.assert_not_called()
        self.call('test',channel='feishu',confirm=True)
        self.p['profile']='other'
        self.assertEqual(self.call('save')['error'],'test')
    def test_quiet_even_for_legacy_subscription(self):
        self.p['events'].append('started')
        self.enable()
        self.add('claimed','waiting_quota','waiting_quota:later')
        f.tick(self.path)
        self.send.assert_not_called()
        self.add('failed','done','question:private')
        f.tick(self.path)
        f.tick(self.path)
        self.assertEqual(3,self.send.call_count)
        self.assertNotIn('private',str(self.send.call_args_list))

    def test_filter_and_disable(self):
        self.add('done')
        self.enable()
        self.add('claimed','done','question:private','needs_review','created')
        f.tick(self.path);f.tick(self.path)
        self.assertEqual(3,self.send.call_count)
        self.assertNotIn('private',str(self.send.call_args_list))
        self.p['channels']=[]
        self.call('save',1)
        self.add('done')
        f.tick(self.path)
        self.assertEqual(3,self.send.call_count)
    def test_uncertain_no_repeat(self):
        self.enable()
        self.send.side_effect=OSError('fake-error')
        self.add('done')
        f.tick(self.path);f.tick(self.path)
        self.send.assert_called_once()
        self.assertEqual(f.inspect(self.path)['uncertain'],['feishu'])
    def test_changed_gateway(self):
        self.p['channels']=['wechat']
        with patch.object(f,'target',return_value='owner-A'):
            self.call('test',channel='wechat',confirm=True)
            self.call('save')
        self.send.reset_mock()
        self.add('done')
        with patch.object(f,'target',return_value='owner-B'):f.tick(self.path)
        self.send.assert_not_called()
    def test_no_secret_fields(self):
        self.p['password']='fake'
        with self.assertRaises(ValueError):self.call('save')
        self.send.assert_not_called()
    def test_mail_receipt(self):
        with patch.dict(os.environ,ALWAYS_ON_GMAIL_APP_PASSWORD='mock'),patch.object(f.smtplib,'SMTP_SSL') as smtp,patch.object(f.imaplib,'IMAP4_SSL') as imap:
            out=smtp.return_value.__enter__.return_value
            out.send_message.return_value={}
            inbox=imap.return_value.__enter__.return_value
            inbox.select.return_value=('OK',[])
            inbox.search.return_value=('OK',[b'3'])
            f.gmail(self.p['mail'],'sample','id',True)
            inbox.select.assert_called_once_with('INBOX',readonly=True)
            self.assertEqual(out.send_message.call_args.args[0]['To'],self.p['mail'])
    def test_test_not_save(self):
        self.enable()
        self.p['profile']='other'
        self.call('test',rev=1,channel='feishu',confirm=True)
        self.send.reset_mock()
        self.add('done')
        f.tick(self.path)
        self.assertEqual(self.send.call_args.args[:3],('feishu','mine','proof'))
    def test_three_channels(self):
        self.p['channels']=list(f.CHANNELS)
        with patch.object(f,'target',side_effect=lambda n,p:n+'-test'):
            for name in f.CHANNELS:self.assertTrue(self.call('test',channel=name,confirm=True)['ok'])
            self.assertTrue(self.call('save')['ok'])
            self.send.reset_mock()
            self.add('done')
            f.tick(self.path);f.tick(self.path)
            self.assertEqual([c.args[0] for c in self.send.call_args_list],list(f.CHANNELS))
    def test_fail_closed(self):
        self.send.side_effect=OSError('private details')
        self.assertEqual(self.call('test',channel='feishu',confirm=True),dict(error='receipt'))
        self.assertEqual(self.call('save'),dict(error='test'))
