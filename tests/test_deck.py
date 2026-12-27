"""Run with the project venv on Windows. Do not initialize a live server."""
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import litematica as mc
import truck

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

    def test_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'config').mkdir()
            state=folder/'config'/'timodeck-123.json'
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
        with self.assertRaises(KeyError):truck.command('send_keys')
        self.assertEqual(len(truck.KEYS),47)
        for crop in ([0,0,1,1],[0.9,0,0.5,0.5],[-1,0,1,1]):
            with self.assertRaises(ValueError):truck.gps({'region':crop})

if __name__=='__main__':unittest.main()
