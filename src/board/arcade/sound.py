# Optional, non-blocking sound. Every failure just turns sound off silently.
import array
import board
import digitalio

# Effects: tuple of (frequency Hz, milliseconds). Frequency 0 = rest.
EFFECTS = {
    "shoot": ((1400, 25), (900, 25), (600, 30)),
    "hit": ((300, 40), (200, 60)),
    "boom": ((180, 80), (120, 100), (80, 140)),
    "die": ((500, 80), (400, 80), (300, 80), (200, 150)),
    "ufo": ((900, 50), (1100, 50)),
    "bonus": ((800, 50), (1000, 50), (1300, 80)),
    "start": ((523, 90), (659, 90), (784, 90), (1047, 160)),
    "over": ((400, 150), (330, 150), (260, 300)),
    "blip": ((1000, 30),),
    "step0": ((90, 40),), "step1": ((80, 40),), "step2": ((70, 40),), "step3": ((60, 40),),
}
RATE = 16000


class Sound:
    def __init__(self, enabled=False):
        self.enabled = enabled
        self._ok = None  # unknown until first use
        self._audio = None
        self._amp = None
        self._cache = {}
        self._queue = []
        self._left = 0.0
        self._playing = False

    def _init(self):
        try:
            self._amp = digitalio.DigitalInOut(board.SPEAKER_ENABLE)
            self._amp.direction = digitalio.Direction.OUTPUT
            self._amp.value = False
            import audioio
            self._audio = audioio.AudioOut(board.SPEAKER)
            self._ok = True
        except Exception:
            self._ok = False

    def _sample(self, freq):
        s = self._cache.get(freq)
        if s is None:
            import audiocore
            n = max(2, RATE // freq)
            half = n // 2
            wave = array.array("H", [52000 if i < half else 13000 for i in range(n)])
            s = audiocore.RawSample(wave, sample_rate=RATE)
            if len(self._cache) > 24:
                self._cache.clear()
            self._cache[freq] = s
        return s

    def play(self, name):
        if not self.enabled or self._ok is False:
            return
        fx = EFFECTS.get(name)
        if fx:
            self._queue = list(fx)
            self._left = 0.0

    def update(self, dt):
        if not self.enabled or self._ok is False:
            return
        if self._left > 0:
            self._left -= dt
            if self._left > 0:
                return
        try:
            if self._ok is None:
                self._init()
                if not self._ok:
                    return
            if self._queue:
                freq, ms = self._queue.pop(0)
                self._left = ms / 1000.0
                if freq:
                    self._amp.value = True
                    self._audio.play(self._sample(freq), loop=True)
                    self._playing = True
                else:
                    self._stop()
            else:
                self._stop()
        except Exception:
            self._ok = False
            self._queue = []

    def _stop(self):
        if self._playing:
            self._audio.stop()
            self._amp.value = False
            self._playing = False
