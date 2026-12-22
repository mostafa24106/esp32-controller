"""GPIO output and edge-based touch counting. Sampling is scheduled by the server."""
from machine import Pin, TouchPad
import time


class Controller:
    def __init__(self, cfg):
        if cfg.LED_ON_LEVEL not in (0, 1) or not 0 < cfg.RELEASE_PERCENT < cfg.PRESS_PERCENT:
            raise ValueError("Check LED polarity and touch thresholds")
        self.on_level = cfg.LED_ON_LEVEL
        self.pin = Pin(2, Pin.OUT, value=1-self.on_level)
        self.sensor = TouchPad(Pin(4))
        print("Calibrating: leave GPIO 4 untouched for one second")
        samples = []
        for _ in range(20):
            samples.append(self.sensor.read())
            time.sleep_ms(50)
        self.baseline = sorted(samples)[10]
        if self.baseline <= 0:
            raise ValueError("Invalid baseline; inspect GPIO 4")
        self.press = self.baseline * cfg.PRESS_PERCENT / 100
        self.release = self.baseline * cfg.RELEASE_PERCENT / 100
        self.held = False
        self.touches = 0

    def sample(self):
        # Absolute deviation works with either direction of capacitance change.
        delta = abs(self.sensor.read() - self.baseline)
        if self.held:
            if delta <= self.release:
                self.held = False
        elif delta >= self.press:
            self.touches += 1
            self.held = True

    def set_led(self, state):
        self.pin.value(self.on_level if state == "on" else 1-self.on_level)

    def led(self):
        return "on" if self.pin.value() == self.on_level else "off"
