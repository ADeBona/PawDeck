"""Tests for the launcher row chosen from the tablet."""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import launchers
import start_menu
import windows_controls as wc

WINDOWS = os.name=='nt'
FILES = r'C:\Program Files'

def listed(*entries):
    """Make a Start menu from (name, app ID, target, arguments, package)."""
    return [app for app in (start_menu.describe(*entry) for entry in entries) if app]


@contextlib.contextmanager
def running(folder):
    """Load the server from a temporary folder, away from the real settings."""
    shutil.copyfile(APP/'server.py',Path(folder)/'server.py')
    spec=importlib.util.spec_from_file_location('apps_server',Path(folder)/'server.py')
    server=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    try:
        yield server
    finally:
        server.log.removeHandler(server._file)
        server._file.close()


class AppTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr,wc,'chosen',wc.chosen)

    def test_start_menu_keeps_programs_and_games(self):
        kept=[('OBS Studio','{6D8}\\obs-studio\\bin\\64bit\\obs64.exe',FILES+r'\obs-studio\bin\64bit\obs64.exe'),
              ('Discord','com.squirrel.Discord.Discord',r'C:\Users\Me\AppData\Local\Discord\Update.exe','--processStart Discord.exe'),
              ('Calculator','Microsoft.WindowsCalculator_8wekyb3d8bbwe!App','','','Microsoft.WindowsCalculator_8wekyb3d8bbwe'),
              ('A game','steam://rungameid/227300'),
              ('Notepad','{1AC}\\notepad.exe',os.environ['WINDIR']+r'\system32\notepad.exe'),
              ('Command Prompt','{1AC}\\cmd.exe',os.environ['WINDIR']+r'\system32\cmd.exe'),
              ('YouTube','Chrome._crx_abc',FILES+r'\Google\Chrome\Application\chrome_proxy.exe','--profile-directory=Default --app-id=abc')]
        dropped=[('Manual','x',FILES+r'\App\manual.chm'),('Website','https://example.com/'),('Notes','file://C:/notes.html'),
                 ('Control Panel','Microsoft.Windows.ControlPanel','::{26EE0668-A00A-44D7-9371-BEB064C98683}'),
                 ('Remove App','x',FILES+r'\App\unins000.exe'),('Uninstall App','x',FILES+r'\App\setup.exe'),('','x',FILES+r'\App\app.exe')]
        self.assertEqual(listed(*dropped),[])
        with patch.object(start_menu, 'steam_folder', return_value=''):
            apps={app['name']:app for app in listed(*kept)}
        self.assertEqual(len(apps),len(kept))
        self.assertEqual((apps['OBS Studio']['exe'],apps['OBS Studio']['folder']),('obs64',r'c:\program files\obs-studio\bin\64bit'))
        self.assertEqual(apps['Discord']['exe'],'discord')
        self.assertEqual((apps['Notepad']['exe'],apps['Notepad']['folder']),('notepad',''))
        for name in ('Command Prompt','YouTube','Calculator','A game'):
            self.assertEqual((apps[name]['exe'],apps[name]['folder']),('',''),name)

    def test_steam_game_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            library=Path(tmp)/'Library'/'steamapps'
            library.mkdir(parents=True)
            (Path(tmp)/'steamapps').mkdir()
            escaped=str(library.parent).replace('\\','\\\\')
            (Path(tmp)/'steamapps'/'libraryfolders.vdf').write_text('"libraryfolders"\n{\n "0"\n {\n  "path"\t\t"D:\\\\Missing"\n }\n "1"\n {\n  "path"\t\t"'+escaped+'"\n }\n}\n')
            (library/'appmanifest_10.acf').write_text('"AppState"\n{\n "appid"\t\t"10"\n "installdir"\t\t"Some Game"\n}\n')
            with patch.object(start_menu.winreg,'OpenKey'), \
                    patch.object(start_menu.winreg,'QueryValueEx',create=True,return_value=(tmp.replace('\\','/'),1)):
                self.assertTrue(start_menu.steam_folder('10').endswith(r'\library\steamapps\common\some game'))
                self.assertEqual(start_menu.steam_folder('11'),'')

    def test_windows_belong_to_the_right_app(self):
        apps=listed(('Word','word',FILES+r'\Office\winword.exe'),('Excel','excel',FILES+r'\Office\excel.exe'),
                    ('Chrome','Chrome',FILES+r'\Chrome\chrome.exe'),('YouTube','Chrome._crx_abc',FILES+r'\Chrome\chrome_proxy.exe','--app-id=abc'),
                    ('Launcher','launcher',r'D:\Games\Game\launcher.exe'),('Terminal','Vendor.Terminal_x!App','','','Vendor.Terminal_x'))
        names={app['id']:app['name'] for app in apps}
        def owner(path,window='',process=''):
            with patch.object(start_menu,'apps',return_value=apps), patch.object(start_menu,'window_app_id',return_value=window), \
                    patch.object(start_menu,'process_app_id',return_value=process), patch.object(start_menu.psutil,'Process') as proc:
                proc.return_value.exe.return_value=path
                return {names[key] for key in start_menu.owners(1)}
        self.assertEqual(owner(FILES+r'\Office\EXCEL.EXE'),{'Excel'})
        self.assertEqual(owner(FILES+r'\Chrome\chrome.exe'),{'Chrome'})
        self.assertEqual(owner(FILES+r'\Chrome\chrome.exe','Chrome._crx_abc'),{'YouTube'})
        self.assertEqual(owner(FILES+r'\Chrome\chrome.exe','Chrome.UserData.Profile1'),{'Chrome'})
        self.assertEqual(owner(FILES+r'\WindowsApps\Terminal.exe','','Vendor.Terminal_x!App'),{'Terminal'})
        self.assertEqual(owner(r'D:\Games\Game\bin\game.exe'),{'Launcher'})
        self.assertEqual(owner(r'D:\Games\Game 2\game.exe'),set())

    def test_row_is_saved_and_only_listed_apps_are_accepted(self):
        apps=listed(('OBS Studio','obs',FILES+r'\obs\obs64.exe'),('Brave','Brave.ABC',FILES+r'\Brave\brave.exe'))
        obs=apps[0]['id']
        with tempfile.TemporaryDirectory() as tmp, patch.object(start_menu,'apps',return_value=apps), \
                patch.object(wc,'locate',side_effect=lambda name:name if name=='Brave' else None):
            with running(tmp) as server:
                self.assertEqual([app['id'] for app in server.backend.row],list(server.backend.default_row))
                self.assertEqual([app['name'] for app in server.backend.app_choices()],['Brave','OBS Studio'])
                self.assertEqual(server.choose_apps([obs,'Steam']),{'row':[obs,'Steam']})
                for ids in ([],['Steam','Steam'],['C:\\Windows\\notepad.exe'],[obs]*9,'Steam',[['Steam']],[{'app':'cmd.exe'}]):
                    with self.assertRaises((KeyError,ValueError,TypeError)):
                        server.choose_apps(ids)
                saved=json.loads(server.CONFIG_FILE.read_bytes())['apps']
                self.assertEqual(saved,[{'name':'OBS Studio','app':'obs'},'Steam'])
            with running(tmp) as server:
                self.assertEqual(server.backend.row[0],{'id':obs,'name':'OBS Studio','icon':f'/appicon/{obs}.png'})
                self.assertEqual(server.choose_apps(None),{'row':list(server.backend.default_row)})
                server.backend.show_row(['Unknown',{'name':'x'},7])
                self.assertEqual(len(server.backend.row),len(server.backend.default_row))

    def test_only_paired_browsers_see_and_change_the_row(self):
        apps=listed(('OBS Studio','obs',FILES+r'\obs\obs64.exe'))
        with tempfile.TemporaryDirectory() as tmp, patch.object(start_menu,'apps',return_value=apps), \
                patch.object(start_menu,'icon',return_value=b'png'), patch.object(wc,'locate',return_value=None), \
                running(tmp) as server, server.Server(('127.0.0.1',0),server.Handler) as httpd:
            server.allowed_hosts.add(f'127.0.0.1:{httpd.server_port}')
            thread=threading.Thread(target=httpd.serve_forever,daemon=True)
            thread.start()
            client=HTTPConnection('127.0.0.1',httpd.server_port,timeout=5)
            def ask(method,url,body=None,**headers):
                client.request(method,url,None if body is None else json.dumps(body),headers)
                reply=client.getresponse()
                return reply.status,reply.read()
            try:
                icon=f'/appicon/{apps[0]["id"]}.png'
                post={'X-Deck':'1'}
                self.assertEqual([ask('GET','/api/apps')[0],ask('GET',icon)[0],ask('POST','/api/apps',{'apps':None},**post)[0]],[401]*3)
                paired={'Cookie':'paw_admin='+server.auth.redeem(server.auth.ticket('/devices').split('#')[1])[0]}
                status,data=ask('GET','/api/apps',**paired)
                self.assertEqual((status,[app['name'] for app in json.loads(data)['apps']]),(200,['OBS Studio']))
                self.assertNotIn(b'obs64',data)
                self.assertEqual(ask('GET',icon,**paired),(200,b'png'))
                self.assertEqual(ask('GET','/appicon/unknown.png',**paired)[0],404)
                self.assertEqual(ask('POST','/api/apps',{'apps':[apps[0]['id']]},**paired)[0],403)
                self.assertEqual(ask('POST','/api/apps',{'apps':['obs']},**paired,**post)[0],400)
                self.assertEqual(ask('POST','/api/apps',{},**paired,**post)[0],400)
                self.assertEqual(ask('POST','/api/apps',{'apps':[apps[0]['id']]},**paired,**post)[0],200)
                self.assertEqual(server.backend.row[0]['name'],'OBS Studio')
            finally:
                client.close()
                httpd.shutdown()
                thread.join()

    def test_chosen_app_starts_from_the_start_menu(self):
        key=start_menu.key('obs')
        wc.chosen={key:{'name':'OBS Studio','app':'obs'}}
        with patch.object(wc,'main_window',side_effect=[None,5]), patch.object(wc,'start_app',return_value=True), \
                patch.object(wc,'activate',return_value=True), patch.object(wc.subprocess,'Popen') as run:
            self.assertIsNone(wc.launch(key))
            self.assertEqual(run.call_args.args[0][1],launchers.START+'obs')
        with patch.object(wc,'main_window',return_value=None), patch.object(wc,'start_app',return_value=False):
            wc.recent_launch.clear()
            with self.assertRaisesRegex(RuntimeError,'OBS Studio is not installed'):
                wc.launch(key)
            with self.assertRaisesRegex(RuntimeError,'No open window for OBS Studio'):
                wc.window_action('close_app',key)
        with self.assertRaises(KeyError):
            wc.launch(start_menu.key('cmd'))

    @unittest.skipUnless(WINDOWS,'needs the Windows Start menu')
    def test_real_start_menu(self):
        apps={app['name']:app for app in start_menu.apps()}
        self.assertGreater(len(apps),5)
        notepad=next(app for app in apps.values() if app['exe']=='notepad' or 'Notepad' in app['app'])
        self.assertTrue(launchers.start_app(launchers.START+notepad['app']))
        picture=start_menu.icon(notepad['app'])
        self.assertTrue(picture.startswith(b'\x89PNG'))
        self.assertGreater(len(picture),500)


if __name__=='__main__':unittest.main()
