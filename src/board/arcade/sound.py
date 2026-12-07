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
VOICE_BUFFER = 1024   # bytes; speech is streamed from flash through this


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
        self._voice_file = None   # open while a spoken clip is playing
        # made once at start-up: made during a game it would sit in the middle
        # of memory afterwards and stop the next big game from loading
        self._voice_buf = bytearray(VOICE_BUFFER)
        if enabled:
            self._init()      # likewise: set the audio up while memory is empty

    def _init(self):
        try:
            self._amp = digitalio.DigitalInOut(board.SPEAKER_ENABLE)
            self._amp.direction = digitalio.Direction.OUTPUT
            self._amp.value = False
            import audiocore
            import audioio
            try:   # both headphone ears for speech (A1 is the right one)
                self._audio = audioio.AudioOut(board.SPEAKER, right_channel=board.A1)
            except Exception:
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

    def say(self, path):
        """Play a spoken WAV clip, streamed from the file. Effects are
        skipped until it ends. Returns False if nothing could be played."""
        if not self.enabled or self._ok is False:
            return False
        if self._ok is None:
            self._init()
            if not self._ok:
                return False
        try:
            self._queue = []
            self._left = 0.0
            self.hush()
            self._stop()
            import audiocore
            self._voice_file = open(path, "rb")
            self._amp.value = True
            self._audio.play(audiocore.WaveFile(self._voice_file, self._voice_buf))
            self._playing = True
            return True
        except Exception as e:   # e.g. the clip is missing: effects still work
            print("Voice:", repr(e))
            self.hush()
            return False

    def hush(self):
        """Cut off any speech and close its file."""
        if self._voice_file is None:
            return
        try:
            self._stop()
        except Exception:
            self._ok = False
        self._voice_file.close()
        self._voice_file = None

    def release(self):
        """Stop all sound and free the effect samples. The menu calls this
        after a game, so they do not stay scattered through memory."""
        self.hush()
        self._queue = []
        self._left = 0.0
        try:
            if self._ok:
                self._stop()
        except Exception:
            self._ok = False
        self._cache = {}      # a new one: a cleared dict keeps its big table

    @property
    def speaking(self):
        return self._voice_file is not None

    def play(self, name):
        if not self.enabled or self._ok is False or self.speaking:
            return
        fx = EFFECTS.get(name)
        if fx:
            self._queue = list(fx)
            self._left = 0.0

    def update(self, dt):
        if not self.enabled or self._ok is False:
            return
        if self._voice_file is not None:
            try:
                if self._audio.playing:
                    return
            except Exception:
                pass
            self.hush()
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
