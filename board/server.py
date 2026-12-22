"""Fair, bounded socket loop: one small I/O operation per client per turn."""
import socket
import time
import errno
from service import headers, route, HEADER_LIMIT

WOULD_BLOCK = (errno.EAGAIN, getattr(errno, "EWOULDBLOCK", errno.EAGAIN))


class Client:
    def __init__(self, sock, peer, now):
        self.sock = sock
        self.peer = peer
        self.started = now
        self.data = bytearray()
        self.request = None
        self.reply = None
        self.sent = 0
        self.log = None

    def close(self):
        self.sock.close()

    def step(self, now, app):
        # A fixed deadline prevents a client keeping a slot by trickling bytes.
        if time.ticks_diff(now, self.started) >= 3000:
            return False
        if self.reply is not None:
            chunk = memoryview(self.reply)[self.sent:self.sent+1024]
            written = self.sock.send(chunk)
            if written is None:
                return True
            if written <= 0:
                return False
            self.sent += written
            if self.sent == len(self.reply):
                print(*self.log)
                return False
            return True

        chunk = self.sock.recv(512)
        if chunk is None:
            return True
        if not chunk:
            return False
        self.data.extend(chunk)
        try:
            if self.request is None:
                end = self.data.find(b"\r\n\r\n")
                if end < 0 and len(self.data) <= HEADER_LIMIT:
                    return True
                if end < 0 or end > HEADER_LIMIT:
                    raise ValueError("header limit")
                self.request = headers(self.data[:end])
                self.data = self.data[end+4:]
            method, path, length = self.request
            if len(self.data) < length:
                return True
        except ValueError:
            method, path, length = None, "<malformed>", 0
        self.log, self.reply = route(self.peer, method, path, self.data[:length], *app)
        self.data = None
        return True


def serve(ap, allowed, device, page):
    listener = socket.socket()
    clients = []
    next_sample = time.ticks_ms()
    try:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("192.168.4.1", 80))
        listener.listen(6)
        listener.setblocking(False)
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, next_sample) >= 0:
                device.sample()
                next_sample = time.ticks_add(now, 100)
            if len(clients) < 8:
                try:
                    sock, address = listener.accept()
                except OSError as exc:
                    if exc.args[0] not in WOULD_BLOCK:
                        raise
                else:
                    sock.setblocking(False)
                    clients.append(Client(sock, address[0], now))
            for client in clients[:]:
                try:
                    keep = client.step(now, (ap, allowed, device, page))
                except OSError as exc:
                    keep = exc.args[0] in WOULD_BLOCK
                if not keep:
                    if client.log and client.sent < len(client.reply):
                        print(*client.log, "delivery-incomplete")
                    elif client.log is None:
                        print("TCP closed before complete request", client.peer)
                    client.close()
                    clients.remove(client)
            time.sleep_ms(5)
    finally:
        for client in clients:
            client.close()
        listener.close()
