# PINBALL WIZARD - the rules: plunger, scoring, spell lanes, cauldron and multiball.
import random
from arcade.inputs import A, B, SELECT
from games.pin_data import (BALLS, LANE_X, FLOOR, R, SAVE_TIME, PTS_BUMP, PTS_SLING, PTS_STAR,
                            PTS_STARS, PTS_LANE, PTS_SPELL, PTS_POT, PTS_JACKPOT, MAX_MULT,
                            EXTRA_AT, EXTRA_EVERY, POT_X, POT_Y, POT_HOLD, LANE_N, BUMPERS,
                            STARS)
from games.pin_phys import (OFF, LANE, PLAY, POT, E_BUMP, E_SLING, E_STAR, E_LANE, E_POT,
                            E_DRAIN)

PULL_TIME = 0.55          # seconds to pull the plunger all the way back
FLASH = 0.14
STALL_TIME = 2.5          # a ball that has hardly moved for this long gets a kick
ALL_LANES = (1 << LANE_N) - 1


class Rules:
    def _init_rules(self):
        self.mult = 1
        self.lanes = 0          # spell letters lit, one bit each
        self.stars = 0
        self.pot_n = 0          # balls the cauldron has caught
        self.multi = False
        self.jackpot = False
        self.balls_left = BALLS
        self.ball_no = 1
        self.state = "ready"    # ready (waiting to plunge), play, drain, over
        self.charge = 0.0
        self.save_t = 0.0
        self.bonus = 0
        self.next_extra = EXTRA_AT
        self.note_t = 0.0
        self.timer = 0.0
        self.nudge_t = 0.0
        self.kicks = 0          # how often a stuck ball was kicked
        self.saved = False      # the ball save was used for this ball
        self.flash = [0.0] * (len(BUMPERS) + len(STARS))
        self.was = [False, False]
        self.balls_in = 0

    # --- balls ---------------------------------------------------------------
    def _serve(self):
        """Put a ball on the plunger."""
        for b in self.balls:
            if b.mode == OFF:
                b.mode = LANE
                b.x = LANE_X
                b.y = FLOOR - R
                b.vx = b.vy = 0.0
                b.age = b.still = 0.0
                b.lane = -1
                break
        self.state = "ready"
        self.charge = 0.0

    def _launch(self, power):
        for b in self.balls:
            if b.mode == LANE:
                b.mode = PLAY
                b.vx = 0.0
                b.vy = -power
                b.ax = b.x
                b.ay = b.y
                b.still = 0.0
        self.state = "play"
        self.charge = 0.0
        self.save_t = 0.0 if self.saved else SAVE_TIME
        self.sound.play("shoot")

    def _plunger(self, dt):
        inp = self.input
        if inp.pressed[SELECT]:
            self._launch(self.power(0.7))
            return
        if inp.down:
            self.charge += dt / PULL_TIME
            if self.charge >= 1.0:
                self._launch(self.power(1.0))
        elif self.charge > 0:
            self._launch(self.power(self.charge))

    @staticmethod
    def power(c):
        return 255.0 + 75.0 * c

    def _nudge(self):
        if self.input.dir_pressed[2] and self.nudge_t <= 0 and self.state == "play":
            self.nudge_t = 1.2
            for b in self.balls:
                if b.mode == PLAY:
                    b.vx += random.uniform(-45, 45)
                    b.vy -= 55
            self.sound.play("hit")

    # --- scoring -------------------------------------------------------------
    def _pts(self, n):
        self.bonus += n // 5
        n = min(n * self.mult, 99999 - self.score)       # the score shows five digits
        if n > 0:
            self.add_score(n)

    def on_score(self, n):
        if n > 0 and self.score >= self.next_extra:
            self.next_extra = self.score + EXTRA_EVERY
            self.balls_left += 1
            self._say("EXTRA BALL!", 1.6)

    def _say(self, text, secs=1.3):
        self.note.set(text, cy=27)
        self.note_t = secs

    def _events(self, events):
        for kind, i in events:
            if kind == E_BUMP:
                self.flash[i] = FLASH
                self._pts(PTS_BUMP)
                self.sound.play("blip")
                self.lights.flash((200, 40, 255), 0.15)
            elif kind == E_SLING:
                self._pts(PTS_SLING)
                self.sound.play("hit")
            elif kind == E_STAR:
                self.flash[len(BUMPERS) + i] = FLASH
                if not self.stars & (1 << i):
                    self.stars |= 1 << i
                    self._pts(PTS_STAR)
                    self.sound.play("ufo")
                    if self.stars == 7:
                        self._pts(PTS_STARS)
                        self._say("STAR BONUS!")
                        self.sound.play("bonus")
                        self.stars = 0
            elif kind == E_LANE:
                if not self.lanes & (1 << i):
                    self.lanes |= 1 << i
                    self._pts(PTS_LANE)
                    self.sound.play("blip")
                    if self.lanes == ALL_LANES:
                        self.lanes = 0
                        self._pts(PTS_SPELL)
                        if self.mult < MAX_MULT:
                            self.mult += 1
                        self._say("WIZARD! X%d" % self.mult, 1.6)
                        self.sound.play("start")
                        self.lights.flash((255, 200, 40), 0.5)
            elif kind == E_POT:
                self._caught()
        del events[:]

    def _caught(self):
        self.pot_n += 1
        self.sound.play("bonus")
        self.lights.flash((60, 255, 90), 0.4)
        if self.multi and self.jackpot:
            self.jackpot = False
            self._pts(PTS_JACKPOT)
            self._say("JACKPOT!", 1.6)
        elif not self.multi and self.pot_n % 3 == 0:
            self.multi = True
            self.jackpot = True
            self._pts(PTS_POT)
            self._say("MULTIBALL!", 1.8)
            self.sound.play("start")
            k = 0
            for b in self.balls:
                if b.mode == OFF:
                    b.mode = POT
                    b.x = POT_X
                    b.y = POT_Y
                    b.vx = b.vy = 0.0
                    k += 1
                    b.t = -0.55 * k
                    b.age = b.still = 0.0
                    b.lane = -1
        else:
            self._pts(PTS_POT)

    # --- each frame ----------------------------------------------------------
    def _keep(self, dt):
        """Cauldron timers, stuck balls, drained balls, the end of a ball."""
        n = 0
        for b in self.balls:
            if b.mode == POT:
                b.t += dt
                n += 1
                if b.t >= POT_HOLD:
                    b.mode = PLAY
                    b.x = POT_X
                    b.y = POT_Y - 5
                    b.vx = random.uniform(55, 110)
                    b.vy = -random.uniform(150, 200)
                    b.ax = b.x
                    b.ay = b.y
                    b.still = 0.0
                    self.sound.play("boom")
            elif b.mode == PLAY:
                n += 1
                b.age += dt
                b.still += dt
                if abs(b.x - b.ax) + abs(b.y - b.ay) > 7:
                    b.ax = b.x
                    b.ay = b.y
                    b.still = 0.0
                elif b.still > STALL_TIME:
                    b.still = 0.0
                    b.vx += random.uniform(-70, 70)
                    b.vy -= 170
                    self.kicks += 1
            elif b.mode == LANE:
                n += 1
        self.balls_in = n
        if self.state != "play":
            return
        if self.save_t > 0:
            self.save_t -= dt
        if n == 1 and self.multi:
            self.multi = False
            self.jackpot = False
        if n == 0:
            if self.save_t > 0:
                self.saved = True
                self._say("BALL SAVED!", 1.4)
                self.sound.play("start")
                self._serve()
                return
            self.state = "drain"
            self.timer = 0.0
            self.sound.play("die")
            self.lights.flash((255, 30, 30), 0.4)
            if self.bonus:
                pts = min(self.bonus * self.mult, 99999 - self.score)
                if pts > 0:
                    self.add_score(pts)
                    self._say("BONUS %d" % pts, 1.5)
            self.bonus = 0

    def _next_ball(self, dt):
        self.timer += dt
        if self.timer < 1.7:
            return
        self.balls_left -= 1
        if self.balls_left > 0:
            self.ball_no += 1
            self.saved = False
            self.multi = self.jackpot = False
            self._serve()
        else:
            self._game_over()
