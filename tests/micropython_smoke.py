"""Unix MicroPython 1.29 smoke test. Run in the extracted project root."""
import sys
import time
sys.path.insert(0, "board")

class Pin:
    OUT = 1
    def __init__(self, number, mode=None, value=0):
        self.level = value
    def value(self, new=None):
        if new is not None:
            self.level = new
        return self.level

class TouchPad:
    def __init__(self, pin):
        self.reading = 100
    def read(self):
        return self.reading

# radio and hardware import these ESP32-only names on the real board.
class Machine:
    pass
Machine.Pin = Pin
Machine.TouchPad = TouchPad
sys.modules["machine"] = Machine
sys.modules["network"] = Machine
import config_example as config
import hardware, server, service
controller = hardware.Controller(config)
controller.sensor.reading = 50
controller.sample()
controller.sample()
assert controller.touches == 1

class AP:
    def status(self, name):
        return [(b"123456", "192.168.4.2")]

class Wire:
    def __init__(self):
        self.incoming = [b'POST /api/led HTTP/1.1\r\nContent-Len', b'gth: 14\r\n\r\n{"state":"on"}']
        self.out = b''
    def recv(self,n):
        return self.incoming.pop(0)
    def send(self,data):
        n = min(len(data), 7)
        self.out += bytes(data[:n])
        return n

wire = Wire()
client = server.Client(wire, "192.168.4.2", 0)
while client.step(0, (AP(), {"31:32:33:34:35:36"}, controller, b"<html>")):
    pass
assert controller.led() == "on"
assert wire.out.startswith(b"HTTP/1.1 200")
assert service.json.loads(wire.out.split(b"\r\n\r\n")[1])["led"] == "on"
print("PASS", sys.implementation.version)
