# THE BLUE BARON, the Red Baron and the big machines at the end of a stage.
# Only one of them is ever in the air, so they share one set of state.
import math
import random
from games.baron_data import (SW, TOP, BOT, PW, PH, BIG_NONE, BARON, GOTHA, ZEPPELIN, X_BOOM,
                              X_SPARK, X_SMOKE)

BIG_W = (0, 17, 43, 21)
BIG_H = (0, 13, 19, 54)
BIG_PTS = (0, 3000, 5000, 6000)
BIG_NAME = ("", "THE RED BARON!", "GOTHA BOMBER!", "ZEPPELIN!")

# what the Red Baron is doing
ENTER, STALK, FAN, SWOOP, BEHIND = 0, 1, 2, 3, 4


class Boss:
    """Big enemy methods of the game (mixed into Game)."""

    def _init_boss(self, baron, gotha, zep):
        zs = zep.sprite(0, 0, 0)
        gs = gotha.sprite(0, 0, 0)
        bs = baron.sprite(0, 0, 0)
        self.big_sprs = (None, bs, gs, zs)
        for s in (zs, gs, bs):
            s.hidden = True
            self.root.append(s)
        self.big = BIG_NONE
        self.big_x = self.big_y = 0.0
        self.big_hp = self.big_max = 0
        self.big_mode = ENTER
        self.big_t = 0.0
        self.big_fire = self.big_fire2 = 0.0
        self.big_roll = self.big_wait = self.big_dead = self.big_flash = 0.0
        self.big_vx = 0.0
        self.big_side = 0

    def _start_big(self, kind):
        stage = min(self.stage, 6)
        self.big = kind
        self.big_x = float((SW - BIG_W[kind]) // 2)
        self.big_y = float(TOP - BIG_H[kind])
        self.big_max = self.big_hp = (0, 18 + 5 * stage, 45 + 10 * stage,
                                      60 + 12 * stage)[kind]
        self.big_mode = ENTER
        self.big_t = 0.0
        self.big_fire = 1.0
        self.big_fire2 = 3.5
        self.big_roll = self.big_wait = self.big_dead = self.big_flash = 0.0
        s = self.big_sprs[kind]
        if kind == BARON:
            s[0] = 0
            s.flip_y = False
        s.x = int(self.big_x)
        s.y = int(self.big_y)
        s.hidden = False
        self._note(BIG_NAME[kind])
        self._draw_boss_bar()
        self.sound.play("ufo")

    def _clear_big(self):
        if self.big:
            self.big_sprs[self.big].hidden = True
        self.big = BIG_NONE
        self._draw_boss_bar()

    def _shot_hits_big(self, cx, y, reach):
        kind = self.big
        if self.big_dead > 0 or self.big_roll > 0:
            return False
        dx = cx - self.big_x - BIG_W[kind] // 2
        half = BIG_W[kind] // 2 + reach - 1
        if -half < dx < half and self.big_y - 4 < y < self.big_y + BIG_H[kind] - 3 and y > TOP:
            self._hit_big(1)
            return True
        return False

    def _hit_big(self, damage):
        if self.big_dead > 0 or self.big_roll > 0 or not self.big:
            return
        self.big_hp -= damage
        kind = self.big
        self._draw_boss_bar()
        if self.big_hp <= 0:
            self.big_dead = 0.8 if kind == BARON else 1.7
            self.big_fire = 0.0
            self.sound.play("boom")
            return
        self.big_flash = 0.1
        self._effect(X_SPARK, int(self.big_x) + random.randint(0, BIG_W[kind] - 11),
                     int(self.big_y) + BIG_H[kind] - 12)
        # the Baron rolls out of your fire when he can
        if kind == BARON and self.big_wait <= 0 and random.random() < 0.3:
            self.big_roll = 0.7
            self.big_wait = 2.5
            self.big_vx = 70.0 if self.big_x < self.px else -70.0
            if not 20 < self.big_x < SW - 37:
                self.big_vx = 70.0 if self.big_x < SW // 2 else -70.0

    def _update_big(self, dt):
        kind = self.big
        if not kind:
            return
        spr = self.big_sprs[kind]
        w = BIG_W[kind]
        h = BIG_H[kind]
        if self.big_dead > 0:
            self._dying_big(dt, kind, w, h)
            return
        self.big_t += dt
        if kind == BARON:
            self._fly_baron(dt, spr)
        else:
            self._fly_bomber(dt, kind, w)
        if self.big_flash > 0:
            self.big_flash -= dt
            # a flicker shows the hit without another set of art
            spr.hidden = self.big_flash > 0.05
        x = int(self.big_x)
        y = int(self.big_y)
        spr.x = x
        spr.y = y
        px = self.px + PW // 2
        py = self.py + PH // 2
        if x + 2 < px < x + w - 2 and y + 2 < py < y + h - 2:
            self._hurt()

    def _dying_big(self, dt, kind, w, h):
        self.big_dead -= dt
        self.big_fire -= dt
        if self.big_fire <= 0:
            self.big_fire = 0.13
            self._effect(X_BOOM if random.random() < 0.7 else X_SMOKE,
                         int(self.big_x) + random.randint(0, w - 11),
                         int(self.big_y) + random.randint(0, h - 11))
            self.lights.flash((255, 120, 20), 0.2)
        self.big_y += 7.0 * dt
        s = self.big_sprs[kind]
        s.y = int(self.big_y)
        if self.big_dead <= 0:
            x = int(self.big_x) + w // 2 - 4
            y = int(self.big_y) + h // 2
            self._clear_big()
            self.add_score(BIG_PTS[kind])
            self.kills += 1
            self.sound.play("boom")
            self._drop(x, y)
            self._big_done(kind)

    def _fly_baron(self, dt, spr):
        x = self.big_x
        y = self.big_y
        px = self.px - 1.0
        quick = 34.0 + 4.0 * min(self.stage, 5)
        mode = self.big_mode
        self.big_wait -= dt
        if self.big_roll > 0:
            self.big_roll -= dt
            x += self.big_vx * dt
            frame = int(self.big_roll * 14) & 1 if self.big_roll > 0 else 0
            if spr[0] != frame:
                spr[0] = frame
        elif mode == ENTER:
            y += 30.0 * dt
            if y >= 20:
                self.big_mode = STALK
                self.big_t = 0.0
        elif mode == STALK:
            x += max(-quick * dt, min(px - x, quick * dt))
            y = 20.0 + 6.0 * math.sin(self.big_t * 2.0)
            self.big_fire -= dt
            if self.big_fire <= 0:
                self.big_fire2 -= 1.0
                if self.big_fire2 > 0.4:
                    self.big_fire = 0.16            # a short burst
                else:
                    self.big_fire = 1.3
                    self.big_fire2 = 3.5
                self._aim(x + 8, y + 12, 66.0)
            if self.big_t > 4.5:
                self.big_t = 0.0
                self.big_mode = FAN if random.random() < 0.4 else SWOOP
                self.big_fire = 0.5
        elif mode == FAN:
            self.big_fire -= dt
            if self.big_fire <= 0:
                for k in (-36.0, -18.0, 0.0, 18.0, 36.0):
                    self._enemy_shot(x + 8, y + 12, k, 52.0)
                self.big_mode = STALK
                self.big_t = 2.0
                self.big_fire = 0.9
        elif mode == SWOOP:
            x += max(-22.0 * dt, min(px - x, 22.0 * dt))
            y += (20.0 + 130.0 * self.big_t) * dt if self.big_t < 0.6 else 98.0 * dt
            if y > BOT:
                # round the loop and back up behind you
                self.big_mode = BEHIND
                x = max(4.0, min(px + (26 if px < SW // 2 else -26), SW - 21.0))
                spr.flip_y = True
                self.big_fire = 0.5
        else:
            y -= 46.0 * dt
            self.big_fire -= dt
            if self.big_fire <= 0 and y > self.py + 10:
                self.big_fire = 0.35
                self._enemy_shot(x + 8, y, 0.0, -70.0)
            if y <= 22:
                spr.flip_y = False
                self.big_mode = STALK
                self.big_t = 0.0
                self.big_fire = 0.8
        self.big_x = max(2.0, min(x, SW - 19.0))
        self.big_y = y

    def _fly_bomber(self, dt, kind, w):
        if self.big_mode == ENTER:
            self.big_y += 16.0 * dt
            target = 15.0 if kind == GOTHA else 9.0
            if self.big_y >= target:
                self.big_y = target
                self.big_mode = STALK
                self.big_t = 0.0
            return
        reach = (SW - w) / 2 - 4
        speed = 0.7 if kind == GOTHA else 0.35
        x = (SW - w) / 2 + reach * math.sin(self.big_t * speed)
        self.big_x = x
        y = self.big_y
        angry = self.big_hp * 2 < self.big_max
        pace = 0.7 if angry else 1.0
        stage = min(self.stage, 5)
        self.big_fire -= dt
        self.big_fire2 -= dt
        if kind == GOTHA:
            if self.big_fire <= 0:                   # the engines take turns
                self.big_side ^= 1
                self.big_fire = (0.8 - 0.05 * stage) * pace
                self._aim(x + (13 if self.big_side else 30), y + 16, 54.0)
            if self.big_fire2 <= 0:                  # nose gunner
                self.big_fire2 = 3.8 * pace
                for k in (-30.0, 0.0, 30.0):
                    self._enemy_shot(x + 21, y + 19, k, 50.0)
        else:
            if self.big_fire <= 0:                   # gondola guns
                self.big_side = (self.big_side + 1) & 3
                self.big_fire = (0.75 - 0.05 * stage) * pace
                gx = x + (2 if self.big_side & 1 else 19)
                self._aim(gx, y + (18 if self.big_side & 2 else 40), 50.0)
            if self.big_fire2 <= 0:                  # a shower from the belly
                self.big_fire2 = 4.2 * pace
                for k in (-44.0, -22.0, 0.0, 22.0, 44.0):
                    self._enemy_shot(x + 10, y + 50, k, 40.0)
