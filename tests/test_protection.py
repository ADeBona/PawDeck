"""Regression tests. Isolated profiles, ephemeral loopback listeners and simulated inputs."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPSConnection
import json
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_deck import APP, sandbox
import access
import custom
from jobs import Worker
import minecraft
import transport
import windows_controls as wc


class Protection(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.store = self.folder/"devices.json"
        self.auth = access.Access(self.store)

    def enroll(self):
        ticket = self.auth.ticket("/connect").split("#")[1]
        admin,page = self.auth.redeem(ticket)
        self.assertEqual(page,"/connect")
        self.assertIsNone(self.auth.redeem(ticket))
        self.assertIsNone(self.auth.session(admin))
        self.assertEqual(self.auth.session(admin,True)["role"],"admin")
        return self.auth.current_pin()

    def test_language_keeps_protocol_keys(self):
        from language import Language
        language=Language(APP/"web","it")
        self.assertIn('lang="it"',language.page("dashboard.html"))
        self.assertIn('Scegli app',language.page("dashboard.html"))
        self.assertIn("Settings:'Impostazioni'",language.page("dashboard.js"))
        self.assertIn("/api/apps",language.page("dashboard.js"))
        self.assertEqual(language("Pair a tablet"),"Collega un tablet")

    def test_scoped_pairing_and_revocation(self):
        self.assertEqual(self.auth.current_pin(),"")
        pin = self.enroll()
        bad = str((int(pin)+1)%1000000).zfill(6)
        self.assertEqual(self.auth.pair("first",bad)[0],403)
        self.assertEqual(self.auth.pair("first",pin)[0],429)
        status,token = self.auth.pair("second",pin)
        self.assertEqual(status,200)
        self.assertEqual(self.auth.pair("third",pin)[0],403)
        self.assertNotIn(token,self.store.read_text())
        self.assertFalse(self.auth.session(token)["macros"])
        device = self.auth.session(token)["id"]
        self.assertEqual(self.auth.pair("third",self.enroll())[0],200)
        self.auth.change(device,"enable")
        self.assertTrue(self.auth.session(token)["macros"])
        self.auth.change(device,"preview")
        self.assertTrue(self.auth.take(device,"preview"))
        self.assertFalse(self.auth.take(device,"preview"))
        area=[.5,.5,.25,.25]
        self.assertFalse(self.auth.crop_allowed(self.auth.session(token),area))
        self.auth.open_crop(device)
        self.auth.set_crop(device,"ets2",area)
        with self.assertRaises(ValueError):self.auth.set_crop(device,"ats",area)
        self.assertTrue(self.auth.crop_allowed(access.Access(self.store).session(token),area))
        self.auth.change(device,"view")
        self.assertFalse(self.auth.session(token)["macros"])
        self.auth.change(device,"revoke")
        self.assertIsNone(access.Access(self.store).session(token))
        self.assertEqual(len(self.auth.listed()),1)
        with patch.object(time,"time",return_value=time.time()+access.LIFETIME+1):
            self.assertEqual(self.auth.listed(),[])

    def test_pairing_deadline_and_races(self):
        pin = self.enroll()
        with patch.object(time,"monotonic",return_value=time.monotonic()+121):
            self.assertEqual(self.auth.pair("a",pin)[0],403)
        pin = self.enroll()
        with ThreadPoolExecutor(4) as pool:
            codes=list(pool.map(lambda i:self.auth.pair(str(i),pin)[0],range(8)))
        self.assertEqual(codes.count(200),1)

    def test_config_legacy_files_and_sensor_policy(self):
        self.store.write_text('{"pin":"123456","token":"old"}')
        self.assertIsNone(access.Access(self.store).session("old"))
        self.store.write_text('{"devices":{"bad":false}}')
        self.assertEqual(access.Access(self.store).listed(),[])
        for url in ("file:///a","http://192.168.0.5:8085/data.json","http://localhost:80/data.json","https://example.com/data.json"):
            with self.assertRaises(ValueError):
                access.sensor_url(url)
        defaults={"name":"Test","port":8787}
        for data in ('[]','{"port":true,"hot":1,"name":[]}','invalid'):
            self.store.write_text(data)
            self.assertEqual(access.settings(self.store,defaults),defaults)

    def test_macro_targets_rechecked_and_cancelled(self):
        for target in ("file:///example","shell:AppsFolder","search-ms:test","unknown:thing",r"\\example\share"):
            with self.assertRaises(ValueError):
                custom.target_path(target)
        with patch.object(custom,"foreground",side_effect=[23,42]),patch.object(custom,"type_text") as typing:
            with self.assertRaisesRegex(RuntimeError,"Focus"):
                custom.run({"name":"Example","steps":[{"text":"example"}]})
            typing.assert_not_called()
        with patch.object(custom,"foreground",return_value=42),patch.object(custom,"press_keys",side_effect=lambda _:custom.cancel()):
            with self.assertRaisesRegex(RuntimeError,"stopped"):
                custom.run({"name":"Example","steps":[{"keys":["KeyA"]},{"wait":1}]})

    def test_atomic_buttons(self):
        with patch.object(custom,"FILE",self.folder/"buttons.json"),patch.object(custom,"_stamp",None):
            with ThreadPoolExecutor(5) as pool:
                list(pool.map(lambda n:custom.save([{"name":str(n),"steps":[{"wait":1}]}]),range(12)))
            self.assertEqual(custom.buttons()[0]['name'],json.loads(custom.FILE.read_bytes())[0]['name'])
            self.assertFalse(list(self.folder.glob("*.tmp")))

    def test_worker_stays_bounded(self):
        worker=Worker("test")
        gate=threading.Event()
        entered=threading.Event()
        def block():
            entered.set()
            gate.wait(5)
        future=worker.submit(block,key="read")
        self.assertTrue(entered.wait(2))
        try:
            self.assertIs(future,worker.submit(block,key="read"))
            queued=[worker.submit(lambda:None) for i in range(4)]
            with self.assertRaises(RuntimeError):worker.submit(lambda:None)
            self.assertTrue(queued[0].cancel())
        finally:
            gate.set()
        future.result(2)
        queued[-1].result(2)

    def test_no_blind_hotkey(self):
        with patch.object(wc,"app_window",return_value=1),patch.object(wc,"probe",return_value={}),patch.object(wc,"discord_hotkey") as hotkey:
            with self.assertRaises(RuntimeError):wc.change_voice("mute")
            hotkey.assert_not_called()

    def test_other_java_process_is_not_an_instance(self):
        def blocked():
            raise minecraft.psutil.AccessDenied(123)
        other=SimpleNamespace(info=dict(name="java.exe"),cwd=blocked,cmdline=blocked)
        game=SimpleNamespace(info=dict(name="javaw.exe"),cwd=lambda:str(self.folder))
        with patch.object(minecraft.psutil,"process_iter",return_value=[other,game]):
            self.assertTrue(minecraft._busy(self.folder))
            self.assertFalse(minecraft._busy(self.folder/"other"))

    def test_encrypted_device_and_local_boundary(self):
        shutil.copytree(APP/"web",self.folder/"web")
        server=sandbox(self.folder)
        self.addCleanup(server._file.close)
        self.addCleanup(server.log.removeHandler,server._file)
        server.auth=self.auth
        addr="127.0.0.2"
        ctx,fp=transport.context(self.folder,addr)
        self.assertEqual(transport.context(self.folder,addr)[1],fp)
        client_ctx=ssl.create_default_context(cafile=str(self.folder/(addr+".pem")))
        with server.Server((addr,0),server.Handler) as httpd, patch.object(server,'unlocked',return_value=True):
            httpd.tls=ctx
            host=f"{addr}:{httpd.server_port}"
            server.allowed_hosts.add(host)
            thread=threading.Thread(target=httpd.serve_forever,daemon=True)
            thread.start()
            conn=HTTPSConnection(addr,httpd.server_port,context=client_ctx,timeout=4)
            def ask(path,body=None,**headers):
                conn.request('POST' if body is not None else 'GET',path,json.dumps(body) if body is not None else None,
                             {'X-Deck':'1',**headers})
                res=conn.getresponse()
                res.read()
                return res
            try:
                typed=HTTPConnection(addr,httpd.server_port,timeout=4)
                typed.request('GET','/api/state',headers={'Cookie':'__Host-paw=x'})
                res=typed.getresponse()
                self.assertEqual((res.status,res.getheader('Location'),res.read()),(307,f'https://{host}/',b''))
                typed.close()
                self.assertEqual(ask('/connect').status,403)
                self.assertEqual(ask('/',Host="example.org").status,403)
                res=ask('/api/pair',{'pin':self.enroll()})
                self.assertEqual(res.status,200)
                cookie=res.getheader("Set-Cookie")
                for attr in ('__Host-paw=','Secure','HttpOnly','SameSite=Strict'):
                    self.assertIn(attr,cookie)
                auth={'Cookie':cookie.split(';')[0]}
                self.assertEqual(ask('/api/editor',**auth).status,403)
                self.assertEqual(ask('/api/action',{'id':'button'},**auth).status,403)
                self.assertEqual(ask('/api/gps',{'preview':True},**auth).status,403)
                self.assertEqual(ask('/api/gps',{'preview':True},**auth).status,429)
                self.assertEqual(ask('/api/litematica',{'apply':'test'},**auth).status,403)
                with patch.object(server.minecraft,"status",side_effect=AssertionError),patch.object(server.ets2,"status",side_effect=AssertionError):
                    self.assertEqual(ask('/api/state?v='+server.page_version(),**auth).status,200)
                device=self.auth.listed()[0]["id"]
                self.auth.change(device,"view")
                self.assertEqual(ask('/api/action',{'id':'launch'},**auth).status,403)
                self.auth.change(device,"revoke")
                self.assertEqual(ask('/api/buttons',**auth).status,401)
                conn.putrequest("POST","/api/pair")
                conn.putheader("Content-Length","bad")
                conn.endheaders()
                self.assertEqual(conn.getresponse().status,400)
            finally:
                conn.close()
                httpd.shutdown()
                thread.join()
