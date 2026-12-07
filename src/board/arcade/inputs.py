# Buttons (shift register) and joystick, with edge detection and key repeat.
import board
import keypad
import analogio
from . import config

B, A, START, SELECT = 0, 1, 2, 3

# What the buttons mean, the same in every game:
#   START   start, pause, resume, leave GAME OVER (all done by arcade/game.py)
#   SELECT  quit to the menu from the start or pause screen; a game's extra
#           action while playing
#   A       the main action (and "choose" in the menu)
#   B       the second action
# Games read only A, B and (as an extra) SELECT; they never read START.


class Input:
    def __init__(self):
        self._keys = keypad.ShiftRegisterKeys(
            clock=board.BUTTON_CLOCK, data=board.BUTTON_OUT, latch=board.BUTTON_LATCH,
            key_count=8, value_when_pressed=True)
        self._jx = analogio.AnalogIn(board.JOYSTICK_X)
        self._jy = analogio.AnalogIn(board.JOYSTICK_Y)
        self.held = [False] * 4       # B, A, START, SELECT
        self.pressed = [False] * 4    # went down this frame
        self.x = 0.0                  # -1..1 (left..right)
        self.y = 0.0                  # -1..1 (up..down)
        # directions: left, right, up, down -> held / pressed (with repeat)
        self.dir = [False] * 4
        self.dir_pressed = [False] * 4
        self._dir_t = [0.0] * 4
        self._cx = 32768
        self._cy = 32768
        self.calibrate()

    def calibrate(self):
        sx = sy = 0
        for _ in range(8):
            sx += self._jx.value
            sy += self._jy.value
        self._cx = sx // 8
        self._cy = sy // 8

    def _axis(self, raw, centre, invert):
        span = 32768.0
        v = (raw - centre) / span
        if v > 1:
            v = 1.0
        elif v < -1:
            v = -1.0
        dz = config.JOY_DEADZONE
        if -dz < v < dz:
            return 0.0
        v = (v - dz) / (1 - dz) if v > 0 else (v + dz) / (1 - dz)
        return -v if invert else v

    def update(self, dt=0.033):
        p = self.pressed
        for i in range(4):
            p[i] = False
        ev = self._keys.events.get()
        while ev:
            k = ev.key_number
            if k < 4:
                self.held[k] = ev.pressed
                if ev.pressed:
                    p[k] = True
            ev = self._keys.events.get()
        self.x = self._axis(self._jx.value, self._cx, config.JOY_INVERT_X)
        self.y = self._axis(self._jy.value, self._cy, config.JOY_INVERT_Y)
        states = (self.x < -0.5, self.x > 0.5, self.y < -0.5, self.y > 0.5)
        for i in range(4):
            on = states[i]
            self.dir_pressed[i] = False
            if on:
                if not self.dir[i]:
                    self.dir_pressed[i] = True
                    self._dir_t[i] = -0.35  # delay before repeating
                else:
                    self._dir_t[i] += dt
                    if self._dir_t[i] >= 0.12:
                        self._dir_t[i] = 0.0
                        self.dir_pressed[i] = True
            self.dir[i] = on

    @property
    def left(self):
        return self.dir[0]

    @property
    def right(self):
        return self.dir[1]

    @property
    def up(self):
        return self.dir[2]

    @property
    def down(self):
        return self.dir[3]
