"""Tests for the version with an icon near the clock."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))


@unittest.skipUnless(os.name=='nt','needs Windows')
class TrayTests(unittest.TestCase):
    def test_sign_in_can_be_turned_on_and_off(self):
        import tray
        import winreg
        import uuid
        path=r'Software\PawDeckTest-'+uuid.uuid4().hex
        self.addCleanup(winreg.DeleteKey,winreg.HKEY_CURRENT_USER,path)
        with patch.object(tray,'RUN',path):
            self.assertFalse(tray.starts_at_sign_in())
            tray.toggle_sign_in()
            self.assertTrue(tray.starts_at_sign_in())
            self.assertIn('tray.py',tray.command())
            with patch.object(tray.sys,'frozen',True,create=True):
                self.assertEqual(tray.command(),f'"{sys.executable}"')
                self.assertFalse(tray.starts_at_sign_in())
            tray.toggle_sign_in()
            self.assertFalse(tray.starts_at_sign_in())

    def test_menu(self):
        import tray
        server=SimpleNamespace(PORT=8787,WEB=APP/'web',DATA=APP,auth=SimpleNamespace(ticket=lambda page:'/local#ticket'),custom=SimpleNamespace(cancel=Mock()))
        with patch.object(tray,'notify') as notify, patch.object(tray.webbrowser,'open') as browser, patch.object(tray,'post',Mock()) as post:
            icon=tray.Tray(server)
            self.assertTrue(icon.window)
            self.assertEqual(notify.call_args.args[0],0)
            actions={name:action for name,action,_ in icon.items()}
            actions['Pair a tablet']()
            browser.assert_called_once_with('http://127.0.0.1:8787/local#ticket')
            self.assertEqual('Edit your buttons' in actions,(APP/'web'/'buttons.html').is_file())
            browser.reset_mock()
            server.translate = lambda message: message
            with patch.object(tray.user, "MessageBoxW", return_value=7) as prompt:
                icon.handle(icon.window, tray.PAIR_REQUEST, 0, 0)
                browser.assert_not_called()
                prompt.return_value = 6
                icon.handle(icon.window, tray.PAIR_REQUEST, 0, 0)
                browser.assert_called_once_with('http://127.0.0.1:8787/local#ticket')
            actions['Quit PawDeck']()
            post.assert_called_once_with(icon.window,tray.CLOSE,0,0)
            self.assertEqual(icon.handle(icon.window,tray.CLOSE,0,0),0)
            self.assertEqual(notify.call_args.args[0],2)


if __name__=='__main__':unittest.main()
