"""Run from Thonny on the ESP32 after uploading config.py and radio.py."""
import os
import time
from machine import Pin, TouchPad
import config
from radio import start

print(os.uname())
led = Pin(2, Pin.OUT)
for level in (0, 1):
    led.value(level)
    print("GPIO 2 =", level, "observe LED now")
    time.sleep(2)
led.value(1-config.LED_ON_LEVEL)
touch = TouchPad(Pin(4))
for instruction in ("Leave wire untouched", "Touch and hold", "Release"):
    print(instruction)
    time.sleep(2)
    for _ in range(10):
        print(touch.read())
        time.sleep_ms(100)
ap = start(config)
print("Join CN-Team" + config.TEAM_NUMBER + "; compare phone IP with paired MAC. Ctrl+C to finish.")
try:
    while True:
        print(ap.ifconfig(), ap.status("stations"))
        time.sleep(2)
finally:
    ap.active(False)
