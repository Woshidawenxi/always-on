import json,sys,tempfile,unittest,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import direct_setup as d, personal_channels as pc, connect, first_run as f

class Connect(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(pc,'HOME',self.root/'private-test'))
    def test_conversation(self):
        with patch('webbrowser.open') as web,patch.object(connect,'install') as install:
            result=d.run(self.root)
            self.assertEqual(len(result['tools']),7)
            self.assertEqual(len(result['channels']),3)
            self.assertTrue(result['first_run'])
            d.run(self.root,'skip')
            self.assertFalse(d.run(self.root)['first_run'])
            web.assert_not_called()
            install.assert_not_called()
    def test_catalogue(self):
        with patch.object(connect,'install') as install,patch.object(connect,'find',return_value='/existing'):
            self.assertRaises(ValueError,d.run,self.root,'install',['sh; echo'])
            self.assertEqual(d.run(self.root,'install',['workbuddy']),{'workbuddy':'installed'})
            install.assert_not_called()
    def test_host_separate(self):
        self.assertRaises(ValueError,pc.host_receipt,self.root,'testmessage','mismatch')
        pc.host_receipt(self.root,'testmessage','testmessage')
        self.assertIn('gmail-host',d.run(self.root)['receipts'])
        self.assertEqual(d.run(self.root,'enable',['gmail']),{'error':'receipt'})
    def test_wechat(self):
        fake={'owner':'me','host':pc.WX,'token':'not-real','identity':'proof','created':time.time()}
        code=[]
        def state(step,**kw):
            if step=='challenge':code.append(kw['code'])
        def wx(host,endpoint,data,token):
            if endpoint!='getupdates':return {}
            def msg(user,content):
                return dict(from_user_id=user,context_token=user,message_type=1,item_list=[dict(type=1,text_item=dict(text=content))])
            return dict(msgs=[msg('other',code[0]),msg('me','different'),msg('me',code[0])])
        pc.save(self.root,'wx-pending',fake)
        with patch.object(pc,'wx',side_effect=wx),patch.object(pc,'send_wx',return_value=True) as send:
            self.assertEqual(pc.wechat(self.root,state),'proof')
            self.assertEqual(send.call_count,1)
            self.assertEqual(send.call_args.args[0]['context'],'me')
        with f.store(self.root) as db:db.execute("insert into tests values('wechat','ilink','proof',1)")
        self.assertTrue(d.run(self.root,'enable',['wechat'])['ok'])
        self.assertEqual(d.run(self.root)['enabled'],['wechat'])
        self.assertTrue(d.run(self.root,'disable',['wechat'])['ok'])
        self.assertEqual(d.run(self.root)['enabled'],[])
    def test_no_setup_route(self):
        app=Path(f.__file__).parent
        self.assertFalse((app/'setup.html').exists())
        self.assertNotIn('/setup',(app/'server.py').read_text())
    def test_receipt(self):
        with patch.object(pc,'exchange',return_value={'access_token':'mock'}),patch.object(pc,'fetch',side_effect=[
            {'emailAddress':'test@example.invalid'},{'id':'abc'},{'id':'abc','labelIds':['INBOX']}]):
            self.assertEqual(pc.google_send({'refresh':'mock'},'test',True),pc.fingerprint('test@example.invalid'))
    def test_no_redirect(self):
        with self.assertRaises(ValueError):pc.wx('weixin.qq.com.example.org','sendmessage',{},'mock')
