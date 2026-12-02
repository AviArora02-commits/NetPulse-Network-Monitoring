import unittest
import threading
import socket
import tempfile
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from unittest.mock import patch
from netpulse import probe, save, run

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path=='/' else 503)
        self.end_headers()
    def log_message(self,*args): pass

class Tests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.port=self.server.server_port
        self.target={'host':'127.0.0.1','port':self.port,'url':f'http://127.0.0.1:{self.port}/'}
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def test_up(self):
        r=probe(self.target); self.assertEqual(r['status'],'UP'); self.assertEqual(r['http_status'],200); self.assertEqual(r['successes'],3)
    def test_http_failure(self):
        r=probe(dict(self.target,url=self.target['url']+'fail')); self.assertEqual(r['status'],'DEGRADED'); self.assertEqual(r['http_status'],503)
    def test_tcp_failure(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0)); r=probe({'host':'127.0.0.1','port':s.getsockname()[1]},1)
        self.assertEqual(r['status'],'DOWN'); self.assertEqual(r['failure_pct'],100)
    def test_dns_failure(self):
        with patch('socket.getaddrinfo',side_effect=socket.gaierror('test failure')):
            r=probe(self.target | {'url':None})
        self.assertEqual(r['status'],'DOWN'); self.assertIsNotNone(r['dns_error'])
    def test_reports(self):
        with tempfile.TemporaryDirectory() as d:
            prefix=str(Path(d)/'report'); save(run([self.target]),prefix)
            self.assertIn('UP',Path(prefix+'.json').read_text()); self.assertIn('successes',Path(prefix+'.csv').read_text())
