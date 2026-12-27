"""Run with the project venv on Windows. Do not initialize a live server."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import threading
from http.client import HTTPConnection
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import minecraft as mc
import ets2

class DeckTests(unittest.TestCase):
    def test_preferences_persist_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            shutil.copyfile(APP/'server.py',work/'server.py')
            spec=importlib.util.spec_from_file_location('sandbox_server',work/'server.py')
            server=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(server)
            try:
                wanted=dict(name='Studio',theme='light',accentMode='fixed',color='#b7a3ff')
                self.assertEqual(server.customize(wanted),wanted)
                for key,val in [('theme','bad'),('name','  '),('color','url(x)'),('accentMode','invalid')]:
                    with self.assertRaises(ValueError):
                        server.customize({**wanted,key:val})
                saved=json.loads(server.CONFIG_FILE.read_bytes())
                for k,v in wanted.items():self.assertEqual(saved[k],v)
                self.assertNotIn('pin',saved)
            finally:
                server.log.removeHandler(server._file)
                server._file.close()

    def test_java_folders_and_launcher_independence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            folders = root / 'minecraft-folders.json'
            default = root / '.minecraft'
            prism = root / 'instances' / 'Prism profile'
            other = root / 'Other launcher' / 'Builder'
            unrelated = root / 'Unregistered'
            for folder in (default, prism / 'minecraft', other, unrelated):
                (folder / 'mods').mkdir(parents=True)
            (prism / 'instance.cfg').touch()
            folders.write_text(json.dumps({'folders': [str(other), str(default), 'relative']}))
            with patch.multiple(mc, ROOT=root/'instances', DEFAULT_GAME=default, GAME_FOLDERS=folders):
                self.assertEqual(set(mc._folders()), {default, prism / 'minecraft', other})
                java = Mock()
                java.name.return_value = 'javaw.exe'
                for folder in mc._folders():
                    java.cwd.return_value = str(folder)
                    self.assertEqual(mc._instance(java), folder)
                java.name.return_value = 'editor.exe'
                self.assertIsNone(mc._instance(java))
                self.assertIsNone(mc._instance_dir(unrelated))
                self.assertNotIn(str(root), json.dumps(mc.setup({})))
                folders.write_text('{')
                self.assertNotIn(other, mc._folders())
                self.assertIsNone(mc._instance_dir(other))

    def test_setup_writes_only_to_selected_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            profiles = [root / name / 'Builder' for name in ('A','B')]
            for folder in profiles:
                (folder / 'config').mkdir(parents=True)
                (folder / 'config' / 'litematica.json').write_text('{"Hotkeys":{"easyPlaceToggle":{"keys":"G"}}}')
            with patch.object(mc, '_folders', return_value=profiles), \
                    patch.object(mc, '_mods', return_value={'litematica','malilib'}), \
                    patch.object(mc, '_busy', return_value=False):
                first, second = mc.setup({})['instances']
                self.assertNotEqual(first['name'], second['name'])
                self.assertNotEqual(first['id'], second['id'])
                with self.assertRaises(ValueError):
                    mc.setup({'apply':str(profiles[0])})
                with self.assertRaises(RuntimeError):
                    mc.setup({'apply':first['id'], 'preview':{}})
                mc.setup({'apply':first['id'], 'preview':first['changes']})
                self.assertEqual(mc._bindings(mc._config(profiles[0])[2])['easyPlaceToggle'],'G')
                self.assertEqual(len(list(profiles[0].glob('config/*.bak'))),1)
                self.assertEqual(len(list(profiles[1].glob('config/*.bak'))),0)

    def test_paired_dashboard_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copyfile(APP/'server.py',work/'server.py')
            shutil.copytree(APP/'web',work/'web')
            spec = importlib.util.spec_from_file_location('test_server',work/'server.py')
            server = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(server)
            with server.Server(('127.0.0.1',0),server.Handler) as httpd:
                port = httpd.server_port
                server.allowed_hosts.add(f'127.0.0.1:{port}')
                thread = threading.Thread(target=httpd.serve_forever,daemon=True)
                thread.start()
                client = HTTPConnection('127.0.0.1',port,timeout=5)
                try:
                    client.request('GET','/')
                    self.assertIn(b'Pair with PawDeck',client.getresponse().read())
                    client.request('GET','/dashboard.js')
                    reply = client.getresponse()
                    reply.read()
                    self.assertEqual(reply.status,401)
                    client.request('POST','/api/pair',json.dumps({'pin':server.secret['pin']}),{'X-Deck':'1'})
                    reply = client.getresponse()
                    reply.read()
                    self.assertEqual(reply.status,200)
                    headers = {'Cookie':reply.getheader('Set-Cookie').split(';')[0]}
                    version = server.page_version()
                    for url, prefix in [('/', 'text/html'),('/dashboard.css','text/css'),('/dashboard.js','text/javascript')]:
                        client.request('GET',url,headers=headers)
                        reply = client.getresponse()
                        page = reply.read()
                        self.assertEqual(reply.status,200)
                        self.assertTrue(reply.getheader('Content-Type').startswith(prefix))
                        self.assertNotIn(b'__VERSION__',page)
                        if url=='/':
                            self.assertIn(version.encode(),page)
                    (work/'web/dashboard.css').write_text('body{}')
                    self.assertNotEqual(version,server.page_version())
                finally:
                    client.close()
                    httpd.shutdown()
                    thread.join()
                    server.log.removeHandler(server._file)
                    server._file.close()


    def test_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'config').mkdir()
            state=folder/'config'/'pawdeck-123.json'
            proc=type('Fake',(),dict(pid=123,create_time=lambda self:1))()
            self.assertIsNone(mc._indicators(proc,folder))
            for easy in (True,False):
                for pick in (True,False):
                    lights={'easy':easy,'pick':pick}
                    state.write_text(json.dumps(lights))
                    self.assertEqual(mc._indicators(proc,folder),lights)
            state.write_text('{"easy":1,"pick":false}')
            self.assertIsNone(mc._indicators(proc,folder))

    def test_prism_preserves_existing_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            keys=mc._missing({'Hotkeys':{'easyPlaceToggle':{'keys':'G'}}},folder)
            self.assertNotIn('easyPlaceToggle',keys)
            self.assertEqual(keys['pickBlockLast'],'MOUSE_RIGHT')
            self.assertEqual(len(mc.KEYS),25)

    def test_background_input_disabled(self):
        with patch.object(mc,'_active',return_value=None):
            with self.assertRaises(RuntimeError):mc.command('layerPrevious')
        with self.assertRaises(KeyError):mc.command('send_keys')
        with self.assertRaises(KeyError):ets2.command('send_keys')
        self.assertEqual(len(ets2.KEYS),47)
        for crop in ([0,0,1,1],[0.9,0,0.5,0.5],[-1,0,1,1]):
            with self.assertRaises(ValueError):ets2.gps({'region':crop})

if __name__=='__main__':unittest.main()
