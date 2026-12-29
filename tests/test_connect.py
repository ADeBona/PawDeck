"""Tests for the page that shows the PC how to pair a tablet."""
import importlib.util
from http.client import HTTPConnection
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))


class ConnectTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        work=Path(folder.name)
        shutil.copytree(APP/'web',work/'web')
        shutil.copyfile(APP/'server.py',work/'server.py')
        spec=importlib.util.spec_from_file_location('connect_server',work/'server.py')
        self.server=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.server)
        self.addCleanup(self.server._file.close)
        self.addCleanup(self.server.log.removeHandler,self.server._file)

    def get(self,url,handler=None,host=None):
        with self.server.Server(('127.0.0.1',0),handler or self.server.Handler) as httpd:
            self.server.allowed_hosts.add(f'127.0.0.1:{httpd.server_port}')
            thread=threading.Thread(target=httpd.serve_forever,daemon=True)
            thread.start()
            client=HTTPConnection('127.0.0.1',httpd.server_port,timeout=5)
            try:
                client.request('GET',url,headers={'Host':host} if host else {})
                reply=client.getresponse()
                return reply.status,reply.read().decode()
            finally:
                client.close()
                httpd.shutdown()
                thread.join()

    def test_page_shows_every_address_with_the_pin(self):
        self.server.auth.redeem(self.server.auth.ticket('/connect').split('#')[1])
        pin=self.server.auth.current_pin()
        page=self.server.connect_page()
        self.assertIn('Connect this PC to your network',page)
        self.assertIn(pin,page)
        self.server.lan_servers.update({'192.168.1.20':None})
        page=self.server.connect_page()
        self.assertIn(f'https://192.168.1.20:{self.server.PORT}/',page)
        self.assertNotIn('more than one network',page)
        self.assertEqual(page.count('<svg'),1)
        self.server.lan_servers.update({'10.0.0.14':None})
        page=self.server.connect_page()
        self.assertEqual(page.count('<svg'),2)
        self.assertIn('more than one network',page)
        self.assertNotIn('__',page)
        self.server.segno=None
        page=self.server.connect_page()
        self.assertNotIn('<svg',page)
        self.assertIn('https://10.0.0.14:',page)

    def test_only_the_pc_sees_the_page(self):
        class FromTablet(self.server.Handler):
            def setup(self):
                super().setup()
                self.client_address=('192.168.1.50',5000)
        self.server.auth.redeem(self.server.auth.ticket('/connect').split('#')[1])
        pin=self.server.auth.current_pin()
        self.assertTrue(self.server.first_start)
        status,page=self.get('/connect')
        self.assertEqual((status,pin in page),(403,False))
        status,page=self.get('/connect',FromTablet)
        self.assertEqual((status,pin in page),(403,False))
        status,page=self.get('/connect',host='example.com')
        self.assertEqual((status,pin in page),(403,False))
        status,page=self.get('/',FromTablet)
        self.assertEqual((status,pin in page),(403,False))


if __name__=='__main__':unittest.main()
