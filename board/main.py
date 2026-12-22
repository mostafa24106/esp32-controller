"""MicroPython runs main.py automatically when the ESP32 starts."""
import config
from radio import start
from hardware import Controller
from server import serve


def run():
    allowed = {mac.strip().upper().replace("-", ":") for mac in config.ALLOWED_MACS}
    device = Controller(config)
    with open("index.html", "rb") as source:
        page = source.read()
    ap = start(config)
    print("Ready at http://192.168.4.1/")
    try:
        serve(ap, allowed, device, page)
    finally:
        ap.active(False)


if __name__ == "__main__":
    run()
