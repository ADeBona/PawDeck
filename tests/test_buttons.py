"""Tests for the custom buttons. No key is pressed and nothing is opened."""
from http.client import HTTPConnection
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import custom

LINK = {'name':'Site','symbol':'globe','color':'#83c5ff','steps':[{'open':'https://example.com/'}]}


class ButtonTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work=Path(folder.name)
        for name,value in (('FILE',self.work/'buttons.json'),('_buttons',[]),('_stamp',None)):
            change=patch.object(custom,name,value)
            change.start()
            self.addCleanup(change.stop)

    def test_buttons_are_checked(self):
        steps=[{'open':str(self.work)},{'open':f'"{self.work}"'},{'open':'steam://rungameid/227300'},{'wait':.5},
               {'keys':['ControlLeft','ShiftLeft','KeyM'],'label':'M','extra':1},{'text':'Hello\r\nthere'}]
        clean=custom.check([{'name':'  All  ','symbol':'<b>','color':'red','steps':steps}])[0]
        self.assertEqual((clean['name'],clean['symbol'],clean['color']),('All','b',''))
        self.assertEqual(clean['steps'],[{'open':str(self.work)}]*2+[{'open':'steam://rungameid/227300'},{'wait':.5},
                         {'keys':['ControlLeft','ShiftLeft','KeyM'],'label':'M'},{'text':'Hello\nthere'}])
        for step in ({'open':''},{'open':'notepad'},{'open':str(self.work/'missing')},{'keys':[]},{'keys':['KeyÈ']},{'keys':'KeyA'},
                     {'text':''},{'text':'x'*501},{'wait':0},{'wait':True},{'wait':99},{'run':'cmd'},{},{'open':'https://a.b/','wait':1},7):
            with self.assertRaisesRegex(ValueError,'^Site: ',msg=step):
                custom.check([{**LINK,'steps':[step]}])
        for button in ({**LINK,'name':''},{**LINK,'name':'x'*25},{**LINK,'steps':[]},{**LINK,'steps':[{'wait':1}]*13},'x',None):
            with self.assertRaises(ValueError):
                custom.check([button])
        for data in (None,{},[LINK]*21):
            with self.assertRaisesRegex(ValueError,'up to 20'):
                custom.check(data)

    def test_tablet_sees_names_and_not_actions(self):
        self.assertEqual((custom.public(),custom.signature()),([],''))
        custom.save([LINK,LINK,{'name':'Greeting','symbol':'chat','color':'','steps':[{'text':'private text'}]}])
        shown=custom.public()
        self.assertEqual([button['name'] for button in shown],['Site','Site','Greeting'])
        self.assertEqual(len({button['id'] for button in shown}),3)
        self.assertNotIn('private',json.dumps(shown))
        self.assertNotIn('example.com',json.dumps(shown))
        first=custom.signature()
        custom.save([LINK])
        self.assertNotEqual(first,custom.signature())

    def test_missing_disk_or_broken_entry_does_not_remove_the_others(self):
        folder=self.work/'Disk'
        folder.mkdir()
        custom.save([LINK,{**LINK,'name':'Disk','steps':[{'open':str(folder)}]}])
        folder.rmdir()
        custom._stamp=None
        self.assertEqual(len(custom.buttons()),2)
        self.assertEqual(custom.missing(custom.drafts()),[str(folder)])
        with self.assertRaisesRegex(RuntimeError,'Review'):
            custom.press(custom.public()[1]['id'])
        with self.assertRaisesRegex(ValueError,'unavailable'):
            custom.save([{**LINK,'steps':[{'open':str(self.work/'New')}]}])
        custom.save([{key:button[key] for key in LINK} for button in custom.buttons()])
        data=json.loads(custom.FILE.read_text('utf-8'))
        data.insert(0,{'name':'Broken','steps':[{'run':'cmd'}]})
        custom.FILE.write_text(json.dumps(data))
        custom._stamp=None
        with self.assertLogs('deck'):
            self.assertEqual([button['name'] for button in custom.buttons()],['Site','Disk'])
        custom.FILE.write_text('{')
        custom._stamp=None
        with self.assertLogs('deck'):
            self.assertEqual(custom.buttons(),[])

    def test_buttons_of_old_versions_reach_the_editor(self):
        old=[LINK,{'name':'Old','symbol':'folder','color':'','steps':[{'open':'shell:Downloads'},{'run':'cmd'},{'keys':['KeyA','Nope']}]},{'name':'x'},7]
        custom.FILE.write_text(json.dumps(old))
        with self.assertLogs('deck'):
            self.assertEqual([button['name'] for button in custom.public()],['Site'])
        drafts=custom.drafts()
        self.assertEqual([button['name'] for button in drafts],['Site','Old'])
        self.assertEqual(drafts[1]['steps'],[{'open':'shell:Downloads'}])
        with self.assertRaisesRegex(ValueError,'^Old: Use'):
            custom.save(drafts)
        self.assertEqual(json.loads(custom.FILE.read_text('utf-8')),old)

    def test_steps_run_in_order_and_one_button_at_a_time(self):
        custom.save([{**LINK,'steps':[{'keys':['KeyA']},{'wait':.1},{'text':'hi'},{'open':'https://example.com/'}]}])
        key=custom.public()[0]['id']
        done=[]
        with patch.object(custom,'press_keys',side_effect=done.append), patch.object(custom._cancel,'wait',side_effect=done.append), patch.object(custom,'foreground',return_value=42), \
                patch.object(custom,'type_text',side_effect=done.append), patch.object(custom,'open_target',side_effect=done.append):
            custom.press(key)
            self.assertEqual(done,[['KeyA'],.1,'hi','https://example.com/'])
            with custom._running, self.assertRaisesRegex(RuntimeError,'Wait'):
                custom.press(key)
            for other in ('','0',LINK['name'],'https://example.com/'):
                with self.assertRaisesRegex(RuntimeError,'changed'):
                    custom.press(other)
            self.assertEqual(len(done),4)
            with patch.object(custom,'press_keys',side_effect=RuntimeError('x')), self.assertRaises(RuntimeError):
                custom.press(key)
            custom.press(key)

    def test_editor_uses_known_keys_and_symbols(self):
        page=(APP/'web'/'buttons.html').read_text('utf-8')
        symbols=set(re.findall(r'^ (\w+):',(APP/'web'/'symbols.js').read_text('utf-8'),re.M))
        self.assertGreater(len(symbols),30)
        self.assertLessEqual(set(re.findall(r"symbol:'(\w+)'",page)),symbols)
        self.assertLessEqual(set(re.findall(r"color:'(#\w+)'",page)),set(custom.COLORS))
        others=re.search(r'const OTHERS=\{(.*?)\};',page,re.S)[1]
        self.assertLessEqual(set(re.findall(r"(\w+):'",others)),custom.SCAN.keys())
        for keys in re.findall(r'keys:\[([^\]]+)\]',page):
            self.assertLessEqual(set(re.findall(r"'(\w+)'",keys)),custom.SCAN.keys())
        self.assertLessEqual(custom.MODIFIERS.keys()|custom.VIRTUAL.keys(),custom.SCAN.keys())
        self.assertEqual(len(set(custom.SCAN.values())),len(custom.SCAN))

    def test_only_the_pc_edits_the_buttons(self):
        shutil.copytree(APP/'web',self.work/'web')
        shutil.copyfile(APP/'server.py',self.work/'server.py')
        spec=importlib.util.spec_from_file_location('buttons_server',self.work/'server.py')
        server=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server)
        self.addCleanup(server._file.close)
        self.addCleanup(server.log.removeHandler,server._file)
        class FromTablet(server.Handler):
            def setup(self):
                super().setup()
                self.client_address=('192.168.1.50',5000)
        def ask(handler,method,url,body=None,**headers):
            with server.Server(('127.0.0.1',0),handler) as httpd:
                server.allowed_hosts.add(f'127.0.0.1:{httpd.server_port}')
                thread=threading.Thread(target=httpd.serve_forever,daemon=True)
                thread.start()
                client=HTTPConnection('127.0.0.1',httpd.server_port,timeout=5)
                try:
                    client.request(method,url,None if body is None else json.dumps(body),{key.replace('_','-'):value for key,value in headers.items()})
                    reply=client.getresponse()
                    return reply.status,reply.read().decode()
                finally:
                    client.close()
                    httpd.shutdown()
                    thread.join()
        cookie='paw_admin='+server.auth.redeem(server.auth.ticket('/devices').split('#')[1])[0]
        pc,tablet=server.Handler,FromTablet
        self.assertEqual(ask(pc,'GET','/buttons')[0],403)
        self.assertIn('PawDeck buttons',ask(pc,'GET','/buttons',Cookie=cookie)[1])
        self.assertEqual(ask(tablet,'GET','/buttons',Cookie=cookie)[0],403)
        new={'buttons':[LINK]}
        self.assertEqual(ask(pc,'POST','/api/editor',new,X_Deck='1')[0],401)
        self.assertEqual(ask(pc,'POST','/api/editor',new,Cookie=cookie)[0],403)
        self.assertEqual(ask(pc,'POST','/api/editor',new,Cookie=cookie,X_Deck='1',Origin='http://example.com')[0],403)
        self.assertEqual(ask(tablet,'POST','/api/editor',new,Cookie=cookie,X_Deck='1')[0],403)
        self.assertEqual(custom.buttons(),[])
        self.assertEqual(ask(pc,'POST','/api/editor',new,Cookie=cookie,X_Deck='1')[0],200)
        status,text=ask(pc,'POST','/api/editor',{'buttons':[{**LINK,'name':''}]},Cookie=cookie,X_Deck='1')
        self.assertEqual((status,json.loads(text)['error']),(400,'Button 1: Give it a name of 1 to 24 characters.'))
        self.assertIn('example.com',ask(pc,'GET','/api/editor',Cookie=cookie)[1])
        self.assertEqual(ask(tablet,'GET','/api/editor',Cookie=cookie)[0],403)
        status,text=ask(pc,'GET','/api/buttons',Cookie=cookie)
        key=json.loads(text)['buttons'][0]['id']
        self.assertNotIn('example.com',text)
        self.assertEqual(ask(pc,'GET','/api/buttons')[0],401)
        with patch.object(custom,'open_target') as opened:
            self.assertEqual(ask(pc,'POST','/api/action',{'id':'button','value':key},Cookie=cookie,X_Deck='1')[0],200)
            opened.assert_called_once_with('https://example.com/')
            self.assertEqual(ask(pc,'POST','/api/action',{'id':'button_editor'},Cookie=cookie,X_Deck='1')[0],404)


if __name__=='__main__':unittest.main()
