"""Desktop tests only. Real project modules; simulated GPIO, clock and station table."""
import sys
import time
import types
import socket
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'board'))


class Pin:
    OUT = 1

    def __init__(self, number, mode=None, value=0):
        self.level = value

    def value(self, new=None):
        if new is not None:
            self.level = new
        return self.level


class Pad:
    reading = 100

    def __init__(self, pin):
        pass

    def read(self):
        return self.reading


sys.modules['machine'] = types.SimpleNamespace(Pin=Pin, TouchPad=Pad)
sys.modules['network'] = types.SimpleNamespace()
time.sleep_ms = lambda ms: time.sleep(ms/1000)
time.ticks_ms = lambda: int(time.monotonic()*1000)
time.ticks_diff = lambda a,b: a-b
time.ticks_add = lambda a,b: a+b
import config_example as cfg
import hardware
import service
import server

MAC = bytes.fromhex('020000000001')
ADDRESS = '127.0.0.1'
ALLOWED = {'02:00:00:00:00:01'}


class AP:
    def __init__(self):
        self.rows = [(MAC, ADDRESS)]

    def status(self, name):
        assert name == 'stations'
        return self.rows


def device():
    with patch.object(time, 'sleep_ms', lambda ms: None):
        return hardware.Controller(cfg)


class Logic(unittest.TestCase):
    def setUp(self):
        self.d = device()
        self.ap = AP()

    def route(self, verb='GET', path='/api/status', body=b'', allowed=ALLOWED):
        return service.route(ADDRESS, verb, path, body, self.ap, allowed, self.d, b'page')

    def test_led(self):
        for state in ('on','on','off','off'):
            log, reply = self.route('POST','/api/led', ('{"state":"%s"}'%state).encode())
            self.assertEqual(log[-1], 200)
            self.assertEqual(self.d.led(), state)
        for bad in (b'hello', b'{}', b'[]', b'{"state":null}', b'{"state":"ON"}',
                    b'{"state":"on",}', b'{"x":1}', b'{"state":"on"} junk', b'\xff'):
            self.assertEqual(self.route('POST','/api/led',bad)[0][-1],400)
            self.assertEqual(self.d.led(),'off')

    def test_routing(self):
        for method,path in [('POST','/'),('GET','/nothing-here'),('GET','/api/led')]:
            self.assertEqual(self.route(method,path)[0][-1],404)
        for path in ('/','/api/status','/api/led','/api/clients','/nothing'):
            log,reply=self.route(path=path,allowed=set())
            self.assertEqual(log[-1],403)
            self.assertIn(b'02:00:00:00:00:01',reply)
        for listing in ([],[(MAC,None)],[(MAC,)],[(MAC,ADDRESS),(bytes(6),ADDRESS)]):
            self.ap.rows=listing
            self.assertEqual(self.route()[0][2:],('UNKNOWN','/api/status',403))
        self.ap.rows=[(MAC,ADDRESS)]
        self.assertEqual(self.route(allowed=set())[0][-1],403)
        self.assertEqual(self.route()[0][-1],200)

    def test_touch_and_reset(self):
        for sample in (65,64,70,80,100,140,145):
            self.d.sensor.reading=sample
            self.d.sample()
        self.assertEqual(self.d.touches,2)
        self.route(path='/')
        self.assertEqual(self.d.touches,2)
        self.assertEqual(device().touches,0)

    def test_header_bounds(self):
        for raw in (b'bad',b'POST / HTTP/1.1\r\nContent-Length: -2',
                    b'POST / HTTP/1.1\r\nContent-Length: 300',
                    b'POST / HTTP/1.1\r\nTransfer-Encoding: chunked',
                    b'POST / HTTP/1.1\r\nContent-Length: 1\r\nContent-Length: 2'):
            with self.assertRaises(ValueError):
                service.headers(raw)

    def test_short_writes(self):
        class Wire:
            data = b''
            chunks = iter([b'POST /api/', b'led HTTP/1.1\r\nContent-Length: 14\r\n\r\n{"s', b'tate":"on"}'])
            def recv(self,n):
                return next(self.chunks)
            def send(self,data):
                self.data += data[:4]
                return len(data[:4])
        w=Wire()
        c=server.Client(w,ADDRESS,0)
        while c.step(0,(self.ap,ALLOWED,self.d,b'page')):
            pass
        head,body=w.data.split(b'\r\n\r\n')
        self.assertIn(('Content-Length: %d'%len(body)).encode(),head)
        self.assertEqual(service.json.loads(body),{'led':'on'})
        self.assertFalse(server.Client(w,ADDRESS,0).step(3001,()))


# Redirect only the listening address; accepted sockets and HTTP traffic are real.
class LocalListener(socket.socket):
    ready = threading.Event()
    port = None
    def bind(self, addr):
        super().bind((ADDRESS,0))
        LocalListener.port=self.getsockname()[1]
    def listen(self,n):
        super().listen(n)
        self.ready.set()


def launch():
    ap=AP()
    d=device()
    page=(ROOT/'board/index.html').read_bytes()
    proxy=types.SimpleNamespace(socket=LocalListener,SOL_SOCKET=socket.SOL_SOCKET,SO_REUSEADDR=socket.SO_REUSEADDR)
    server.socket=proxy
    thread=threading.Thread(target=server.serve,args=(ap,ALLOWED,d,page),daemon=True)
    thread.start()
    assert LocalListener.ready.wait(3)
    return ap,d,LocalListener.port


class Network(unittest.TestCase):
    def test_concurrent_clients(self):
        import http.client
        import concurrent.futures
        ap,d,port=launch()
        def get():
            conn=http.client.HTTPConnection(ADDRESS,port,timeout=2)
            conn.request('GET','/api/status')
            resp=conn.getresponse()
            result=resp.status, service.json.loads(resp.read())
            conn.close()
            return result
        with socket.create_connection((ADDRESS,port)) as partial:
            partial.sendall(b'GET /')
            d.sensor.reading=45
            time.sleep(.25)
            with concurrent.futures.ThreadPoolExecutor(3) as pool:
                for code,body in pool.map(lambda _:get(), range(3)):
                    self.assertEqual((code,body['touches']),(200,1))
        self.assertEqual(get()[0],200)
        ap.rows=[]
        self.assertEqual(get()[0],403)
        ap.rows=[(MAC,ADDRESS)]
        self.assertEqual(get()[0],200)


if __name__ == '__main__':
    if '--browser' in sys.argv:
        ap,d,port=launch()
        print('BROWSER_PORT',port,flush=True)
        while True:
            time.sleep(1)
    else:
        unittest.main()
