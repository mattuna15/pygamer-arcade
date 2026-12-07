# THE BLUE BARON, enemy aircraft, their formations and their bullets.
# Everything lives in fixed pools: nothing is created while the game runs.
import math
import random
from games.baron_data import (SW, TOP, BOT, PW, PH, EW, EH, SCOUT, FOKKER, GREY3, TWOSEAT,
                              MARKED, F_FLASH, FOE_HP, FOE_PTS, STRAIGHT, DIVE, LOOP,
                              STRAFE, REAR, S_EDOT, X_BOOM, X_SPARK, P_GUNS, MAX_FOES,
                              MAX_EBULLETS)

LOOP_SPEED = 46.0
LOOP_RATE = 4.4            # radians a second


class Foes:
    """Enemy methods of the game (mixed into Game)."""

    def _init_foes(self, sheet, shots):
        n = MAX_FOES
        self.e_spr = self._pool(sheet, n)
        self.e_kind = [0] * n
        self.e_mode = [0] * n
        self.e_state = [0] * n
        self.e_x = [0.0] * n
        self.e_y = [0.0] * n
        self.e_vx = [0.0] * n
        self.e_vy = [0.0] * n
        self.e_t = [0.0] * n
        self.e_hp = [0] * n
        self.e_fire = [0.0] * n
        self.e_hit = [0.0] * n
        self.b_spr = self._pool(shots, MAX_EBULLETS)
        for s in self.b_spr:
            s[0] = S_EDOT
        self.b_on = bytearray(MAX_EBULLETS)
        self.b_x = [0.0] * MAX_EBULLETS
        self.b_y = [0.0] * MAX_EBULLETS
        self.b_vx = [0.0] * MAX_EBULLETS
        self.b_vy = [0.0] * MAX_EBULLETS

    # --- spawning -------------------------------------------------------------
    def _add_foe(self, kind, mode, x, y, vx, vy):
        for i in range(MAX_FOES):
            if not self.e_kind[i]:
                self.e_kind[i] = kind
                self.e_mode[i] = mode
                self.e_state[i] = 0
                self.e_x[i] = float(x)
                self.e_y[i] = float(y)
                self.e_vx[i] = float(vx)
                self.e_vy[i] = float(vy)
                self.e_t[i] = 0.0
                self.e_hp[i] = FOE_HP[kind]
                self.e_fire[i] = 0.8 + random.random() * 2.0
                self.e_hit[i] = 0.0
                s = self.e_spr[i]
                s[0] = kind - 1
                s.flip_y = vy < 0
                s.x = int(x)
                s.y = int(y)
                s.hidden = False
                return i
        return -1

    def _free_foe(self, i):
        self.e_kind[i] = 0
        self.e_spr[i].hidden = True

    def _free_slots(self):
        n = 0
        for k in self.e_kind:
            if not k:
                n += 1
        return n

    def _wave(self):
        """Send in one formation."""
        stage = self.stage
        self.wave_n += 1
        kinds = 4 if stage == 0 and self.stage_t < 16 else 6
        w = random.randrange(kinds)
        if self.wave_n % 4 == 2:
            w = 6                                    # carries a power-up
        v = 34.0 + 4.0 * min(stage, 5)
        mid = random.randint(30, SW - 30 - EW)
        if w == 0:                                   # vee of scouts
            mid = random.randint(34, SW - 34 - EW)
            for dx, dy in ((0, 0), (-16, -10), (16, -10), (-32, -20), (32, -20)):
                self._add_foe(SCOUT, STRAIGHT, mid + dx, -EH + dy, 0, v)
        elif w == 1:                                 # snaking line
            for k in range(4):
                i = self._add_foe(SCOUT, STRAIGHT, mid, -EH - k * 15, 0, v)
                if i >= 0:
                    self.e_state[i] = 28 if mid < SW // 2 else -28
                    self.e_t[i] = -k * 0.4
        elif w == 2:                                 # triplanes dive on you
            for k in range(3):
                self._add_foe(FOKKER, DIVE, 18 + k * 56 + random.randint(-8, 8),
                              -EH - k * 18, 0, v)
        elif w == 3:                                 # strafing two-seaters
            side = random.randint(0, 1)
            for k in range(2):
                x = -EW - k * 30 if side == 0 else SW + k * 30
                self._add_foe(TWOSEAT, STRAFE, x, 16 + k * 18,
                              v if side == 0 else -v, 5)
        elif w == 4:                                 # looping grey triplanes
            side = 1 if mid < SW // 2 else -1
            for k in range(3):
                i = self._add_foe(GREY3, LOOP, mid, -EH - k * 20, 0, v + 8)
                if i >= 0:
                    self.e_state[i] = side
        elif w == 5:                                 # from behind
            for k in range(2):
                x = random.randint(8, 70) + k * 74
                self._add_foe(SCOUT, REAR, x, BOT + 6 + k * 22, 0, -v)
        else:                                        # marked leader and escorts
            self._add_foe(MARKED, STRAIGHT, mid, -EH, 0, v - 6)
            self._add_foe(SCOUT, STRAIGHT, mid - 22, -EH - 14, 0, v - 6)
            self._add_foe(SCOUT, STRAIGHT, mid + 22, -EH - 14, 0, v - 6)

    # --- bullets --------------------------------------------------------------
    def _enemy_shot(self, x, y, vx, vy):
        for i in range(MAX_EBULLETS):
            if not self.b_on[i]:
                self.b_on[i] = 1
                self.b_x[i] = float(x)
                self.b_y[i] = float(y)
                self.b_vx[i] = vx
                self.b_vy[i] = vy
                s = self.b_spr[i]
                s.x = int(x) - 3
                s.y = int(y) - 3
                s.hidden = False
                return

    def _aim(self, x, y, speed, spread=0.0):
        """A bullet from (x, y) towards the player."""
        dx = self.px + PW // 2 - x
        dy = self.py + PH // 2 - y
        d = math.sqrt(dx * dx + dy * dy) or 1.0
        self._enemy_shot(x, y, dx * speed / d + spread, dy * speed / d)

    def _free_bullet(self, i):
        self.b_on[i] = 0
        self.b_spr[i].hidden = True

    def _clear_bullets(self):
        for i in range(MAX_EBULLETS):
            self._free_bullet(i)

    def _update_bullets(self, dt):
        px = self.px + PW // 2
        py = self.py + PH // 2
        for i in range(MAX_EBULLETS):
            if not self.b_on[i]:
                continue
            x = self.b_x[i] + self.b_vx[i] * dt
            y = self.b_y[i] + self.b_vy[i] * dt
            if y < TOP - 4 or y > BOT + 2 or x < -2 or x > SW + 2:
                self._free_bullet(i)
                continue
            self.b_x[i] = x
            self.b_y[i] = y
            if -5 < x - px < 5 and -5 < y - py < 5 and self._hurt():
                self._free_bullet(i)
                continue
            s = self.b_spr[i]
            s.x = int(x) - 3
            s.y = int(y) - 3

    # --- flying ---------------------------------------------------------------
    def _update_foes(self, dt):
        px = self.px
        py = self.py
        for i in range(MAX_FOES):
            kind = self.e_kind[i]
            if not kind:
                continue
            mode = self.e_mode[i]
            x = self.e_x[i]
            y = self.e_y[i]
            t = self.e_t[i] + dt
            self.e_t[i] = t
            spr = self.e_spr[i]
            vx = self.e_vx[i]
            vy = self.e_vy[i]
            if mode == STRAIGHT:
                if self.e_state[i]:                  # weaving
                    vx = self.e_state[i] * math.sin(t * 2.6) * 1.4
            elif mode == DIVE:
                if not self.e_state[i] and y > 24:
                    self.e_state[i] = 1
                    vx = max(-40.0, min((px - x) * 0.8, 40.0))
                    vy += 22.0
                    self.e_vx[i] = vx
                    self.e_vy[i] = vy
            elif mode == LOOP:
                side = self.e_state[i]
                if side:
                    if y < 50:
                        self.e_t[i] = t = 0.0        # still on the way in
                    else:
                        a = t * LOOP_RATE
                        if a >= 6.28:
                            self.e_state[i] = 0
                        else:
                            vx = side * LOOP_SPEED * math.sin(a)
                            vy = LOOP_SPEED * math.cos(a)
                            spr.flip_y = vy < 0
                elif spr.flip_y:
                    spr.flip_y = False
            x += vx * dt
            y += vy * dt
            self.e_x[i] = x
            self.e_y[i] = y
            # gone for good?
            if ((y > BOT + 4 and vy > 0) or (y < -EH and vy < 0 and mode == REAR)
                    or (x < -EW - 4 and vx < 0) or (x > SW + 4 and vx > 0)):
                if mode != STRAFE or t > 2.0:
                    self._free_foe(i)
                    continue
            if self.e_hit[i] > 0:
                self.e_hit[i] -= dt
                if self.e_hit[i] <= 0:
                    spr[0] = kind - 1
            if TOP < y < 78 and 0 < x < SW - EW:
                self.e_fire[i] -= dt
                if self.e_fire[i] <= 0:
                    rate = 1.1 if mode == STRAFE else 3.4 - 0.3 * min(self.stage, 5)
                    self.e_fire[i] = rate * (0.7 + random.random() * 0.6)
                    if y < py - 20 and (kind != SCOUT or random.random() < 0.5):
                        self._aim(x + EW // 2, y + EH - 2,
                                  48.0 + 5.0 * min(self.stage, 5))
            spr.x = int(x)
            spr.y = int(y)
            if (-11 < x + EW // 2 - (px + PW // 2) < 11 and
                    -9 < y + EH // 2 - (py + PH // 2) < 9 and self._hurt()):
                self._kill_foe(i)

    def _hit_foe(self, i, damage):
        self.e_hp[i] -= damage
        if self.e_hp[i] <= 0:
            self._kill_foe(i)
        else:
            self.e_hit[i] = 0.08
            self.e_spr[i][0] = F_FLASH
            self._effect(X_SPARK, int(self.e_x[i]) + 1, int(self.e_y[i]) + 3)

    def _kill_foe(self, i):
        kind = self.e_kind[i]
        x = int(self.e_x[i])
        y = int(self.e_y[i])
        self._free_foe(i)
        self._effect(X_BOOM, x + 1, y)
        self.kills += 1
        self.add_score(FOE_PTS[kind])
        if kind == MARKED:
            self._drop(x + 2, y, P_GUNS if not self.spread else 0)
        self.sound.play("boom")
