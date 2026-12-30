"""Run with the project venv on Windows. Do not initialize a live server."""
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
import threading
from http.client import HTTPConnection
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import minecraft as mc
import ets2
import launchers
import network
import windows_controls as wc

def sandbox(work):
    """Load the server from a temporary folder, away from the real settings."""
    shutil.copyfile(APP/'server.py',work/'server.py')
    spec=importlib.util.spec_from_file_location('sandbox_server',work/'server.py')
    server=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    return server

class DeckTests(unittest.TestCase):
    def test_launcher_finds_each_kind_of_installation(self):
        store=launchers.START+'Vendor.App_abc!App'
        with tempfile.TemporaryDirectory() as tmp:
            desktop=Path(tmp)/'App.exe'
            desktop.touch()
            targets=(store,'%PAWDECK_TEST%/App.exe','app.exe','app:')
            with patch.dict(launchers.APPS,{'App':targets}), patch.dict(os.environ,{'PAWDECK_TEST':tmp}), \
                    patch.object(launchers,'start_app',return_value=True) as start, \
                    patch.object(launchers,'registered_exe',return_value=None) as exe, \
                    patch.object(launchers,'registered_uri',return_value=True) as uri:
                self.assertEqual(launchers.locate('App'),store)
                start.return_value=False
                self.assertEqual(Path(launchers.locate('App')),desktop)
                desktop.unlink()
                self.assertEqual(launchers.locate('App'),'app:')
                uri.assert_called_with('app')
                exe.return_value=str(APP/'server.py')
                self.assertEqual(launchers.locate('App'),str(APP/'server.py'))
                exe.return_value=None
                uri.return_value=False
                self.assertIsNone(launchers.locate('App'))
                launchers.APPS['App']=str(APP/'server.py')
                self.assertEqual(launchers.locate('App'),str(APP/'server.py'))

    def test_launcher_has_no_ids_from_one_account(self):
        # Browsers installed for one user add a code made from the Windows account to their app ID.
        self.assertNotRegex((APP/'launchers.py').read_text('utf-8'),r'\.[A-Z2-7]{26}\b')

    def test_missing_app_is_reported(self):
        with patch.object(wc,'main_window',return_value=None), patch.object(wc,'locate',return_value=None):
            with self.assertRaisesRegex(RuntimeError,'Brave is not installed'):
                wc.launch('Brave')
        with self.assertRaises(KeyError):
            wc.launch('C:/Windows/notepad.exe')

    def test_launch_follows_a_replaced_window(self):
        with patch.object(wc,'main_window',side_effect=[None,None,1,2]), patch.object(wc,'locate',return_value='app:'), \
                patch.object(wc.os,'startfile',create=True) as start, patch.object(wc,'activate',side_effect=lambda h:h==2) as activate:
            self.assertIsNone(wc.launch('Settings'))
            start.assert_called_once_with('app:')
            self.assertEqual([call.args for call in activate.call_args_list],[(1,),(2,)])

    def test_windows_targets(self):
        self.assertTrue(launchers.locate('Files').lower().endswith('explorer.exe'))
        self.assertEqual(launchers.locate('Settings'),'ms-settings:')
        self.assertFalse(launchers.start_app(launchers.START+'PawDeck.NotInstalled'))
        self.assertFalse(launchers.registered_uri('pawdeck-not-installed'))

    def test_address_ignores_vpn_and_virtual_adapters(self):
        def adapter(ip,mask='255.255.255.0'):
            return [SimpleNamespace(family=socket.AF_INET,address=ip,netmask=mask)]
        adapters={'Ethernet':adapter('192.168.1.20'),'VPN':adapter('10.5.0.2','255.255.0.0'),
                  'vEthernet (WSL)':adapter('172.28.16.1','255.255.240.0'),'Loopback':adapter('127.0.0.1','255.0.0.0'),
                  'Unused':adapter('169.254.7.7','255.255.0.0')}
        router=[ipaddress.IPv4Address('192.168.1.1')]
        with patch.object(network.psutil,'net_if_addrs',return_value=adapters), \
                patch.object(network,'default_address',return_value='10.5.0.2'):
            with patch.object(network,'gateways',return_value=router):
                self.assertEqual(network.lan_addresses(),['192.168.1.20'])
                adapters['Wi-Fi']=adapter('192.168.1.33')
                self.assertEqual(network.lan_addresses(),['192.168.1.20','192.168.1.33'])
            with patch.object(network,'gateways',return_value=[]):
                self.assertEqual(network.lan_addresses(),['10.5.0.2'])
        for address in network.gateways():
            self.assertIsInstance(address,ipaddress.IPv4Address)
        for ip in network.lan_addresses():
            self.assertTrue(network.private(ip))

    def test_server_follows_the_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            server=sandbox(Path(tmp))
            servers={}
            try:
                with socket.socket() as probe:
                    probe.bind(('127.0.0.1',0))
                    server.PORT=probe.getsockname()[1]
                for wanted, expected in [(['127.0.0.2'],{'127.0.0.2'}),([],{'127.0.0.2'}),
                                         (['127.0.0.2','127.0.0.3'],{'127.0.0.2','127.0.0.3'}),(['127.0.0.3'],{'127.0.0.3'})]:
                    with patch.object(server,'lan_addresses',return_value=wanted):
                        server.follow_network(servers)
                    self.assertEqual(set(servers),expected)
                    for ip in ('127.0.0.2','127.0.0.3'):
                        self.assertEqual(f'{ip}:{server.PORT}' in server.allowed_hosts,ip in expected)
            finally:
                for old in servers.values():
                    old.shutdown()
                    old.server_close()
                server.log.removeHandler(server._file)
                server._file.close()

    def test_gpu_reading_uses_the_driver(self):
        class Driver:
            def __init__(self):
                self.broken=False
                for name in ('nvmlDeviceGetHandleByIndex_v2','nvmlDeviceGetUtilizationRates','nvmlDeviceGetTemperature'):
                    setattr(self,name,Mock(side_effect=getattr(self,'_'+name)))
            def nvmlInit_v2(self):return 0
            def _nvmlDeviceGetHandleByIndex_v2(self,index,device):return 0
            def _nvmlDeviceGetUtilizationRates(self,device,rates):
                rates[0]=42
                return 15 if self.broken else 0
            def _nvmlDeviceGetTemperature(self,device,sensor,temp):
                temp._obj.value=61
                return 0
        driver=Driver()
        backend=wc.Backend({})
        with patch.object(wc.os.path,'isfile',return_value=True), \
                patch.object(wc.ctypes,'WinDLL',return_value=driver) as load, patch.object(wc.subprocess,'run') as run:
            self.assertEqual(backend._nvidia(),(42.0,61.0))
            self.assertEqual(backend._nvidia(),(42.0,61.0))
            load.assert_called_once()
            run.assert_not_called()
            driver.broken=True
            self.assertIsNone(backend._nvidia())
            driver.broken=False
            self.assertIsNone(backend._nvidia())
            backend._gpu_retry=0
            self.assertEqual(backend._nvidia(),(42.0,61.0))
        backend=wc.Backend({})
        with patch.object(wc.os.path,'isfile',return_value=False):
            self.assertIsNone(backend._nvidia())

    def test_prism_installed_portable_or_moved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            installed, portable, elsewhere = root/'AppData'/'PrismLauncher', root/'Documents'/'PrismLauncher', root/'Games'
            profiles=[installed/'instances'/'A'/'minecraft', portable/'instances'/'B'/'.minecraft', elsewhere/'C'/'minecraft']
            for folder in profiles:
                folder.mkdir(parents=True)
                (folder.parent/'instance.cfg').touch()
            with patch.multiple(mc,PRISM_DATA=(installed,portable),PRISM_PROGRAM=(root/'Programs'/'prismlauncher.exe',portable/'prismlauncher.exe'),
                                DEFAULT_GAME=root/'none',GAME_FOLDERS=root/'none.json'):
                self.assertEqual(set(mc._folders()),set(profiles[:2]))
                self.assertIsNone(mc._prism_program())
                (portable/'prismlauncher.exe').touch()
                self.assertEqual(mc._prism_program(),portable/'prismlauncher.exe')
                (installed/'prismlauncher.cfg').write_text('[General]\nInstanceDir='+elsewhere.as_posix()+'\n')
                self.assertEqual(set(mc._folders()),set(profiles[1:]))
                self.assertEqual(mc._instance_dir(profiles[2]),profiles[2])
                self.assertIsNone(mc._instance_dir(profiles[0]))

    def test_preferences_persist_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            server=sandbox(Path(tmp))
            try:
                wanted=dict(name='Studio',theme='light',accentMode='fixed',color='#b7a3ff',language='en')
                self.assertEqual(server.customize(wanted),{**server.sources.DEFAULTS,**wanted})
                for key,val in [('theme','bad'),('name','  '),('color','url(x)'),('accentMode','invalid'),
                                ('language','xx'),('musicStyle','3d'),('prefer_player','file:address'),('truckGame','unknown'),
                                ('webSession','any'),('mcLauncher','path.exe'),('homeMedia','random')]:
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
            with patch.multiple(mc, PRISM_DATA=(root,), DEFAULT_GAME=default, GAME_FOLDERS=folders):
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
            shutil.copytree(APP/'web',work/'web')
            server = sandbox(work)
            with server.Server(('127.0.0.1',0),server.Handler) as httpd:
                port = httpd.server_port
                server.allowed_hosts.add(f'127.0.0.1:{port}')
                thread = threading.Thread(target=httpd.serve_forever,daemon=True)
                thread.start()
                client = HTTPConnection('127.0.0.1',port,timeout=5)
                try:
                    client.request('GET','/')
                    self.assertIn(b'Windows clock',client.getresponse().read())
                    client.request('GET','/dashboard.js')
                    reply = client.getresponse()
                    reply.read()
                    self.assertEqual(reply.status,401)
                    client.request('POST','/api/local',json.dumps({'key':server.auth.ticket('/devices').split('#')[1]}),{'X-Deck':'1'})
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


    def test_language_changes_without_a_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            shutil.copytree(APP/'web',work/'web')
            server=sandbox(work)
            try:
                server.config['language']='en'
                server.translate=server.Language(server.WEB,'en')
                body={'name':'Desk','theme':'dark','accentMode':'cover','color':server.PALETTE[0]}
                version=server.page_version()
                self.assertEqual(server.customize(body)['language'],'en')
                self.assertEqual(server.page_version(),version)
                self.assertEqual(server.customize({**body,'language':'it'})['language'],'it')
                self.assertNotEqual(server.page_version(),version)
                self.assertEqual(json.loads(server.CONFIG_FILE.read_bytes())['language'],'it')
                self.assertEqual(server.localized({'id':'ram','label':'RAM','note':'of 16 GB'}),{'id':'ram','label':'RAM','note':'di 16 GB'})
                self.assertEqual(server.localized({'id':'net','label':'Network'})['label'],'Rete')
                self.assertEqual(server.translate('Site: The local target is unavailable.'),'Site: Destinazione locale non disponibile.')
                with self.assertRaises(ValueError):server.customize({**body,'language':'xx'})
            finally:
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
