# NeoPixel flashes. Fails silently if anything is missing.
import board
import digitalio
import neopixel_write
from . import config

N = 5


class Lights:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self._pin = None
        self._buf = bytearray(N * 3)
        self._rgb = (0, 0, 0)
        self._t = 0.0
        self._dur = 0.0
        self._dirty = False
        try:
            self._pin = digitalio.DigitalInOut(board.NEOPIXEL)
            self._pin.direction = digitalio.Direction.OUTPUT
        except Exception:
            self._pin = None
        self.off()

    def flash(self, rgb, secs=0.25):
        if self.enabled and self._pin:
            self._rgb = rgb
            self._t = self._dur = secs
            self._dirty = True

    def _write(self, r, g, b):
        try:
            f = config.NEOPIXEL_BRIGHTNESS
            row = bytes((int(g * f), int(r * f), int(b * f)))
            self._buf[:] = row * N
            neopixel_write.neopixel_write(self._pin, self._buf)
        except Exception:
            self._pin = None

    def off(self):
        if self._pin:
            self._write(0, 0, 0)

    def update(self, dt):
        if not self._pin or not (self._t > 0 or self._dirty):
            return
        self._dirty = False
        if not self.enabled:
            self._t = 0
            self.off()
            return
        self._t -= dt
        if self._t <= 0:
            self._t = 0
            self.off()
            return
        k = self._t / self._dur
        r, g, b = self._rgb
        self._write(int(r * k), int(g * k), int(b * k))
