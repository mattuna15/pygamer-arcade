# THE BLUE BARON, your guns, explosions, ground targets and power-ups.
import math
import random
from games.baron_data import (SW, TOP, BOT, PW, PH, EW, EH, SCROLL, G_GUN, G_TENT, G_FUEL,
                              G_BALLOON, G_LOCO, G_WAGON, G_WRECK, G_HP, G_PTS, X_BOOM,
                              X_SPARK, X_SMOKE, S_TWIN, S_ONE, P_GUNS, P_SPEED, P_LIFE,
                              P_BOMB, P_ROLL, P_NAMES, MAX_SHOTS, MAX_FX, MAX_GROUND,
                              MAX_FOES, MAX_ROLLS, MAX_BOMBS, FIELDS, RIVER, VILLAGE, RAILWAY,
                              FOREST, FRONT)

TARGETS = {FIELDS: (G_TENT, G_TENT, G_BALLOON), RIVER: (G_GUN, G_BALLOON),
           VILLAGE: (G_FUEL, G_GUN, G_TENT), RAILWAY: (G_FUEL, G_GUN),
           FOREST: (G_GUN, G_TENT), FRONT: (G_GUN, G_GUN, G_BALLOON)}


class War:
    """Weapon, effect, ground target and pickup methods (mixed into Game)."""

    def _init_ground(self, sheet):
        self.g_spr = self._pool(sheet, MAX_GROUND)
        self.g_on = bytearray(MAX_GROUND)
        self.g_kind = bytearray(MAX_GROUND)
        self.g_half = bytearray(MAX_GROUND)
        self.g_hp = bytearray(MAX_GROUND)
        self.g_y = [0.0] * MAX_GROUND
        self.g_fire = [0.0] * MAX_GROUND
        self.train = sheet.sprite(G_LOCO, 0, 0, rows=3)
        self.train[1] = self.train[2] = G_WAGON
        self.train.hidden = True
        self.root.append(self.train)
        self.train_hp = 0
        self.train_on = False
        self.train_half = 0
        self.train_y = 0.0
        self.ground_t = 2.0

    def _init_arms(self, shots, fx, pickups):
        self.s_spr = self._pool(shots, MAX_SHOTS)
        self.s_on = bytearray(MAX_SHOTS)
        self.s_x = [0.0] * MAX_SHOTS
        self.s_y = [0.0] * MAX_SHOTS
        self.s_vx = [0.0] * MAX_SHOTS
        self.k_spr = self._pool(fx, MAX_FX)
        self.k_t = [0.0] * MAX_FX
        self.k_kind = bytearray(MAX_FX)
        self.k_next = 0
        self.pick = self._pool(pickups, 1)[0]
        self.pick_kind = 0
        self.pick_x = 0.0
        self.pick_y = 0.0
        self.pick_t = 0.0
        self.drop_n = 0

    # --- your guns --------------------------------------------------------------
    def _shot(self, frame, x, y, vx):
        for i in range(MAX_SHOTS):
            if not self.s_on[i]:
                self.s_on[i] = 1 if frame == S_TWIN else 2
                self.s_x[i] = float(x)
                self.s_y[i] = float(y)
                self.s_vx[i] = vx
                s = self.s_spr[i]
                s[0] = frame
                s.x = int(x)
                s.y = int(y)
                s.hidden = False
                return

    def _shoot(self):
        x = int(self.px) + PW // 2 - 3
        y = int(self.py) - 4
        self._shot(S_TWIN, x, y, 0.0)
        if self.spread:
            self._shot(S_ONE, x - 3, y + 2, -48.0)
            self._shot(S_ONE, x + 3, y + 2, 48.0)
        self.sound.play("shoot")

    def _free_shot(self, i):
        self.s_on[i] = 0
        self.s_spr[i].hidden = True

    def _update_shots(self, dt):
        for i in range(MAX_SHOTS):
            on = self.s_on[i]
            if not on:
                continue
            x = self.s_x[i] + self.s_vx[i] * dt
            y = self.s_y[i] - 150.0 * dt
            if y < TOP - 5 or x < -6 or x > SW:
                self._free_shot(i)
                continue
            self.s_x[i] = x
            self.s_y[i] = y
            cx = int(x) + 3
            iy = int(y)
            reach = 4 if on == 1 else 1              # twin guns are wide
            if self._shot_hits(cx, iy, reach):
                self._free_shot(i)
                continue
            s = self.s_spr[i]
            s.x = int(x)
            s.y = iy

    def _shot_hits(self, cx, y, reach):
        for j in range(MAX_FOES):
            if not self.e_kind[j]:
                continue
            dy = y - self.e_y[j]
            dx = cx - self.e_x[j] - EW // 2
            if -6 < dy < EH and -reach - 6 < dx < reach + 6 and self.e_y[j] > TOP - 6:
                self._hit_foe(j, 1)
                return True
        if self.big and self._shot_hits_big(cx, y, reach):
            return True
        for j in range(MAX_GROUND):
            if not self.g_on[j] or self.g_kind[j] == G_WRECK:
                continue
            dy = y - self.g_y[j]
            dx = cx - self.g_spr[j].x - 6
            if 0 < dy < 11 and -reach - 5 < dx < reach + 5:
                self._hit_ground(j, 1)
                return True
        if self.train_on and self.train_hp:
            dy = y - self.train_y
            dx = cx - self.train.x - 6
            if 0 < dy < 38 and -reach - 4 < dx < reach + 4 and y > TOP:
                self._hit_train(1)
                return True
        return False

    # --- ground targets -----------------------------------------------------------
    def _add_ground(self, kind, x, half):
        for j in range(MAX_GROUND):
            if not self.g_on[j]:
                self.g_on[j] = 1
                self.g_kind[j] = kind
                self.g_hp[j] = G_HP[kind]
                self.g_half[j] = half
                self.g_y[j] = float(TOP - 13)
                self.g_fire[j] = 1.0 + random.random() * 2.0
                s = self.g_spr[j]
                s[0] = kind
                s.x = x
                s.y = TOP - 13
                s.hidden = False
                return j
        return -1

    def _free_ground(self, j):
        self.g_on[j] = 0
        self.g_spr[j].hidden = True

    def _hit_ground(self, j, damage):
        kind = self.g_kind[j]
        x = self.g_spr[j].x
        y = int(self.g_y[j])
        if self.g_hp[j] > damage:
            self.g_hp[j] -= damage
            self._effect(X_SPARK, x + 1, y + 1)
            return
        self.g_kind[j] = G_WRECK
        self.g_spr[j][0] = G_WRECK
        self._effect(X_BOOM, x + 1, y + 1)
        self.add_score(G_PTS[kind])
        self.sound.play("boom")

    def _add_train(self):
        self.train_half = self.line_half
        self.train.x = 110 if self.line_half else 38
        self.train_y = float(TOP - 39)
        self.train.y = TOP - 39
        self.train[0] = G_LOCO
        self.train[1] = self.train[2] = G_WAGON
        self.train.hidden = False
        self.train_on = True
        self.train_hp = G_HP[G_LOCO]

    def _hit_train(self, damage):
        x = self.train.x
        y = int(self.train_y)
        if self.train_hp > damage:
            self.train_hp -= damage
            self._effect(X_SPARK, x + 1, y + 14)
            return
        self.train_hp = 0
        self.train[0] = self.train[1] = self.train[2] = G_WRECK
        for k in range(3):
            self._effect(X_BOOM, x + 1, y + 2 + k * 13)
        self.add_score(G_PTS[G_LOCO])
        self.sound.play("boom")

    def _update_ground(self, dt, half):
        """half is the side of the land that just moved down, or -1."""
        self.ground_t -= dt
        if self.ground_t <= 0:
            self.ground_t = 2.0 + random.random() * 2.5
            self._spawn_ground()
        for j in range(MAX_GROUND):
            if not self.g_on[j]:
                continue
            if self.g_half[j] == half:
                y = self.g_y[j] + SCROLL
                if y > BOT:
                    self._free_ground(j)
                    continue
                self.g_y[j] = y
                self.g_spr[j].y = int(y)
            if self.g_kind[j] == G_GUN and TOP < self.g_y[j] < 66:
                self.g_fire[j] -= dt
                if self.g_fire[j] <= 0:
                    self.g_fire[j] = 3.2 - 0.25 * min(self.stage, 5) + random.random()
                    self._aim(self.g_spr[j].x + 6, self.g_y[j] + 5, 44.0)
        if self.train_on:
            y = self.train_y - 5.0 * dt              # it steams slowly up the line
            if self.train_half == half:
                y += SCROLL
            self.train_y = y
            if y > BOT:
                self.train_on = False
                self.train.hidden = True
            else:
                self.train.y = int(y)

    def _spawn_ground(self):
        if (self.line == 3 and not self.train_on and 12 < self.sec_left < 22):
            self._add_train()
            return
        half = random.randint(0, 1)
        for j in range(MAX_GROUND):                  # not on top of the last one
            if self.g_on[j] and self.g_half[j] == half and self.g_y[j] < TOP + 6:
                return
        kinds = TARGETS[self.section]
        x = random.randint(82, 98) if half else random.randint(48, 66)
        self._add_ground(kinds[random.randrange(len(kinds))], x, half)

    # --- effects ------------------------------------------------------------------
    def _effect(self, kind, x, y):
        k = self.k_next
        self.k_next = (k + 1) % MAX_FX
        self.k_kind[k] = kind
        self.k_t[k] = 0.36 if kind == X_BOOM else 0.1 if kind == X_SPARK else 0.4
        s = self.k_spr[k]
        s[0] = kind
        s.x = x
        s.y = y
        s.hidden = False

    def _update_fx(self, dt):
        for k in range(MAX_FX):
            t = self.k_t[k]
            if t <= 0:
                continue
            t -= dt
            self.k_t[k] = t
            if t <= 0:
                self.k_spr[k].hidden = True
            elif self.k_kind[k] == X_BOOM:
                frame = 0 if t > 0.24 else 1 if t > 0.12 else 2
                if self.k_spr[k][0] != frame:
                    self.k_spr[k][0] = frame

    # --- power-ups ------------------------------------------------------------------
    def _drop(self, x, y, kind=0):
        if self.pick_kind:
            return
        if not kind:
            self.drop_n += 1
            if self.drop_n % 6 == 0:
                kind = P_LIFE
            else:
                kind = (P_ROLL, P_SPEED if not self.fast else P_BOMB, P_BOMB)[self.drop_n % 3]
        self.pick_kind = kind
        self.pick_x = float(max(8, min(x, SW - 17)))
        self.pick_y = float(max(y, TOP))
        self.pick_t = 0.0
        self.pick[0] = kind - 1
        self.pick.x = int(self.pick_x)
        self.pick.y = int(self.pick_y)
        self.pick.hidden = False

    def _clear_pick(self):
        self.pick_kind = 0
        self.pick.hidden = True

    def _update_pick(self, dt):
        if not self.pick_kind:
            return
        self.pick_t += dt
        y = self.pick_y + 17.0 * dt
        self.pick_y = y
        if y > BOT - 2:
            self._clear_pick()
            return
        x = int(self.pick_x + 7.0 * math.sin(self.pick_t * 3.0))
        self.pick.x = x
        self.pick.y = int(y)
        if (-11 < x + 4 - (self.px + PW // 2) < 11 and
                -10 < y + 4 - (self.py + PH // 2) < 10):
            kind = self.pick_kind
            self._clear_pick()
            self._collect(kind)

    def _collect(self, kind):
        self.add_score(500)
        self._note(P_NAMES[kind])
        self.sound.play("bonus")
        self.lights.flash((60, 160, 255), 0.4)
        if kind == P_GUNS:
            self.spread = True
        elif kind == P_SPEED:
            self.fast = True
        elif kind == P_LIFE:
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
        elif kind == P_BOMB:
            self.bombs = min(MAX_BOMBS, self.bombs + 1)
        elif kind == P_ROLL:
            self.rolls = min(MAX_ROLLS, self.rolls + 2)
        self._show_status()

    def _bomb(self):
        """SELECT: everything on screen is hit."""
        self.lights.flash((255, 200, 80), 0.7)
        self._clear_bullets()
        for i in range(MAX_FOES):
            if self.e_kind[i] and TOP - 4 < self.e_y[i] < BOT:
                self._kill_foe(i)
        for j in range(MAX_GROUND):
            if self.g_on[j] and self.g_kind[j] != G_WRECK and self.g_y[j] > TOP - 4:
                self._hit_ground(j, 9)
        if self.train_on and self.train_hp and self.train_y > TOP - 20:
            self._hit_train(9)
        if self.big:
            self._hit_big(8)
