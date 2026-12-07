# Base class for every game: frame timing, pause, HUD helpers.
import time
import displayio
import vectorio
from . import gfx
from .inputs import A, START, SELECT


class FrameClock:
    def __init__(self, fps):
        self.step = int(1000000000 / fps)
        self._last = time.monotonic_ns()
        self._next = self._last + self.step

    def tick(self):
        """Sleep to hold the frame rate; return dt in seconds (capped)."""
        wait = self._next - time.monotonic_ns()
        if wait > 0:
            time.sleep(wait / 1e9)
        now = time.monotonic_ns()
        dt = (now - self._last) / 1e9
        self._last = now
        self._next = max(self._next + self.step, now)
        return 0.1 if dt > 0.1 else dt


class Hud:
    """Score, hi-score and lives, drawn along the top / bottom of the screen."""

    def __init__(self, parent, lives_sheet=None, colour=gfx.WHITE, lives_y=121, max_lives=5):
        pal = displayio.Palette(1)
        pal[0] = gfx.BLACK
        parent.append(vectorio.Rectangle(pixel_shader=pal, width=gfx.W, height=9, x=0, y=0))
        parent.append(vectorio.Rectangle(pixel_shader=pal, width=gfx.W, height=gfx.H - lives_y + 2,
                                         x=0, y=lives_y - 2))
        self.score = gfx.Text(2, 1, 11, colour)
        self.hi = gfx.Text(W_HI_X, 1, 8, gfx.YELLOW)
        parent.append(self.score.group)
        parent.append(self.hi.group)
        self.icons = []
        if lives_sheet:
            for i in range(max_lives):
                s = lives_sheet.sprite(0, 2 + i * (lives_sheet.w + 3), lives_y)
                s.hidden = True
                parent.append(s)
                self.icons.append(s)

    def set_score(self, n):
        self.score.set("SCORE %05d" % n)

    def set_hi(self, n):
        self.hi.set("HI %05d" % n)

    def set_lives(self, n):
        for i, ic in enumerate(self.icons):
            ic.hidden = i >= n


W_HI_X = 160 - 8 * 6 - 2


class Game:
    ID = "game"
    TITLE = "GAME"
    FPS = 30

    def __init__(self, arcade):
        self.arcade = arcade
        self.screen = arcade.screen
        self.input = arcade.input
        self.sound = arcade.sound
        self.lights = arcade.lights
        self.store = arcade.store
        self.root = displayio.Group()
        self.running = False
        self.paused = False
        # --- score handling is shared by every game (see add_score / finish) ---
        self.score = 0
        self.hi = self.store.get_hi(self.ID)   # best score saved so far
        self.new_hi = False
        self.hud = None

    # --- override these ---
    def setup(self):
        pass

    def update(self, dt):
        pass

    def teardown(self):
        pass

    # --- provided ---
    def quit(self):
        self.running = False

    # --- scores: games only call attach_hud(), add_score() and finish() ---
    def attach_hud(self, hud):
        """Use this instead of self.hud = Hud(...): shows score and hi-score."""
        self.hud = hud
        hud.set_score(self.score)
        hud.set_hi(self.hi)
        return hud

    def add_score(self, n):
        """Add n points; a negative n is a penalty (never below zero)."""
        self.score = max(0, self.score + n)
        hi = self.hi
        if n < 0:      # the best shown is the saved one or the score as it is now
            hi = max(self.store.get_hi(self.ID), self.score)
        elif self.score > hi:
            hi = self.score
        if hi != self.hi:
            self.hi = hi
            if self.hud:
                self.hud.set_hi(self.hi)
        if self.hud:
            self.hud.set_score(self.score)
        self.on_score(n)

    def on_score(self, n):
        """Override for extra-life rules and the like."""
        pass

    def commit_score(self):
        """Save the score if it beats the saved hi-score. Safe to call any
        number of times. Returns True if this game set a new high score."""
        if self.score > 0:
            try:
                if self.store.submit(self.ID, self.score):
                    self.new_hi = True
            except Exception:
                pass  # a failed save must never crash the game
        return self.new_hi

    def finish(self, overlay, cy=64):
        """Game over: save the score and show the standard GAME OVER panel
        (an Overlay whose 2nd line is at least 15 characters wide)."""
        newhi = self.commit_score()
        overlay.color(1, gfx.WHITE)
        overlay.set("GAME OVER", "NEW HIGH SCORE!" if newhi else "A: MENU", cy=cy)
        if newhi:
            overlay.color(1, gfx.YELLOW)
        self.sound.play("over")

    def run(self):
        self.setup()
        self._pause = gfx.Overlay([(6, gfx.YELLOW, 2), (9, gfx.WHITE, 1), (12, gfx.GREY, 1)])
        self._pause.set("PAUSED", "A: RESUME", "SELECT: QUIT")
        self._pause.hidden = True
        self.root.append(self._pause.group)
        self.screen.show(self.root)
        inp = self.input
        clock = FrameClock(self.FPS)
        self.running = True
        try:
            while self.running:
                dt = clock.tick()
                inp.update(dt)
                if inp.pressed[START] or (self.paused and inp.pressed[A]):
                    self.paused = not self.paused
                    self._pause.hidden = not self.paused
                    if not self.paused:
                        inp.pressed[A] = False   # A that resumed is used up
                if self.paused:
                    if inp.pressed[SELECT]:
                        self.running = False
                else:
                    self.update(dt)
                self.sound.update(dt)
                self.lights.update(dt)
                self.screen.refresh()
        finally:
            # however the game ends (game over, quit from pause, crash) keep the score
            self.commit_score()
            self.lights.off()
        self.teardown()
