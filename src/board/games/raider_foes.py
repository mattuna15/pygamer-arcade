# CANYON RAIDER, part 3 of 4: ground targets, saucers, shots, the base.
import math
import random
from games.raider_data import (
    SW, TOP, SPLAT, PUDDLE, SPLAT_PENALTY, SPLAT_TIME, CITY, SHIP_W, SHIP_H, FUEL_MAX, FUEL_TANK, EMPTY, FUEL, SILO, GUN, FLYING, POINTS,
    MAX_GROUND, MAX_LASERS, MAX_BOMBS, MAX_SAUCERS, MAX_ESHOTS, MAX_BOOMS, BOSS_H,
    BOSS_STOP, BOSS_CORE_Y, BOSS_CORE_H, PERSON, WAVING, RESCUE_GROUP, RESCUE_BONUS, RESCUE_MAX,)


class Foes:
    """Enemy, base and explosion methods of the game (mixed into Game)."""

    # --- ground objects ------------------------------------------------------------
    def _add_ground(self, kind, x, y):
        for i in range(MAX_GROUND):
            if not self.g_kind[i]:
                self.g_kind[i] = kind
                self.g_x[i] = x
                self.g_y[i] = float(y)
                self.g_t[i] = 0.8 + random.random()
                s = self.g_spr[i]
                s[0] = kind
                s.x = x
                s.y = y
                s.hidden = False
                return i
        return -1

    def _free_ground(self, i):
        if i == self.splat_slot:
            self.splat_slot = -1
            self.splat_text.hidden = True
        self.g_kind[i] = EMPTY
        self.g_spr[i].hidden = True

    def _kill_ground(self, i):
        kind = self.g_kind[i]
        if kind == PERSON:
            self._splat(i)
            return
        self._boom(self.g_x[i] + 4, int(self.g_y[i]) + 4)
        self._free_ground(i)
        self.add_score(POINTS[kind])
        if kind == FUEL:
            self.fuel = min(FUEL_MAX, self.fuel + FUEL_TANK)
            self.sound.play("bonus")
            self.lights.flash((255, 200, 0), 0.25)
        else:
            self.sound.play("hit")

    def _ground_hit(self, x0, y0, x1, y1, people=False):
        """Index of the ground target overlapping the box, or -1. Weapons pass
        people=True; the hull does not, so flying into one is a rescue."""
        for i in range(MAX_GROUND):
            kind = self.g_kind[i]
            if kind == PERSON and (not people or self.g_x[i] > SW - 20):
                continue          # (just appeared: nobody could have seen them)
            if kind and kind != SPLAT:
                gx = self.g_x[i]
                gy = int(self.g_y[i])
                if x1 > gx and x0 < gx + 8 and y1 > gy and y0 < gy + 8:
                    return i
        return -1

    # --- people to rescue ------------------------------------------------------------
    def _person_touch(self, i, x, y):
        """Is a ship at (x, y) close enough to pick up person i? Generous, so
        skimming just over their head counts."""
        gx = self.g_x[i]
        gy = int(self.g_y[i])
        return (x + SHIP_W > gx and x < gx + 8 and
                y + SHIP_H > gy - 6 and y < gy + 8)

    def _check_rescue(self):
        x, y = int(self.px), int(self.py)
        for i in range(MAX_GROUND):
            if self.g_kind[i] == PERSON and self._person_touch(i, x, y):
                self._rescue(i)

    def _rescue(self, i):
        self._free_ground(i)
        self.rescued += 1
        self.rescue_text.set("%d" % self.rescued)
        self.add_score(POINTS[PERSON])
        self.sound.play("blip")
        self.lights.flash((0, 200, 255), 0.25)
        if self.rescued % RESCUE_GROUP == 0:
            bonus = min(RESCUE_MAX, RESCUE_BONUS * (self.rescued // RESCUE_GROUP))
            self.add_score(bonus)
            self.banner.set("%d RESCUED!" % self.rescued, "BONUS %d" % bonus, cy=30)
            self.banner_t = 1.5
            self.sound.play("bonus")

    # --- ... or to hit by mistake ---------------------------------------------------
    def _splat(self, i):
        """A person was shot or bombed. The splat stays in the person's slot,
        so it scrolls with the ground."""
        if self.splat_slot >= 0:
            self._free_ground(self.splat_slot)
        self.g_kind[i] = SPLAT
        self.g_spr[i][0] = SPLAT
        self.g_t[i] = SPLAT_TIME
        self.splat_slot = i
        self.splat_text.move(self._splat_x(i), max(TOP + 1, int(self.g_y[i]) - 10))
        self.splat_text.hidden = False
        self.add_score(-SPLAT_PENALTY)
        self.sound.play("die")
        self.lights.flash((255, 0, 0), 0.4)

    def _splat_x(self, i):
        return max(0, min(SW - 36, self.g_x[i] - 14))

    def _update_ground(self, dt):
        px = int(self.px)
        for i in range(MAX_GROUND):
            kind = self.g_kind[i]
            if not kind:
                continue
            x = self.g_x[i]
            if kind == SPLAT:
                self.g_t[i] -= dt
                if self.g_t[i] <= 0:
                    self._free_ground(i)
                    continue
                if self.g_t[i] < SPLAT_TIME - 0.2 and self.g_spr[i][0] != PUDDLE:
                    self.g_spr[i][0] = PUDDLE
                self.splat_text.group.x = self._splat_x(i)
            elif kind == PERSON:
                self.g_t[i] += dt
                frame = WAVING if int(self.g_t[i] * 3) & 1 else PERSON
                if self.g_spr[i][0] != frame:
                    self.g_spr[i][0] = frame
            elif kind == SILO:
                ahead = x - px
                if 0 < ahead < 80 and x < SW - 8:
                    if random.random() < (0.6 + 0.3 * self.loop) * dt:
                        self.g_kind[i] = FLYING
                        self.g_spr[i][0] = FLYING
                        self.g_t[i] = 20.0          # climb speed
            elif kind == FLYING:
                self.g_t[i] = min(self.g_t[i] + 60.0 * dt, 55.0 + 8.0 * self.loop)
                self.g_y[i] -= self.g_t[i] * dt
                y = int(self.g_y[i])
                if y < self.ceil_y(x + 4):
                    self._boom(x + 4, y + 2)
                    self._free_ground(i)
                else:
                    self.g_spr[i].y = y
            elif kind == GUN:
                self.g_t[i] -= dt
                if self.g_t[i] <= 0:
                    self.g_t[i] = max(1.1, 2.4 - 0.3 * self.loop) + random.random()
                    if px + 20 < x < SW - 6:
                        self._enemy_shot(x, int(self.g_y[i]))

    # --- saucers and enemy shots -------------------------------------------------
    def _spawn_saucer(self):
        for i in range(MAX_SAUCERS):
            if not self.u_on[i]:
                top = self.ceil_y(SW - 1) + 8
                bottom = self.floor_y(SW - 1) - 14
                if bottom <= top:
                    return
                self.u_on[i] = True
                self.u_x[i] = float(SW)
                self.u_base[i] = float(random.randint(top, bottom))
                self.u_y[i] = self.u_base[i]
                self.u_t[i] = random.random() * 6.0
                s = self.u_spr[i]
                s.x = SW
                s.y = int(self.u_y[i])
                s.hidden = False
                self.sound.play("ufo")
                return

    def _free_saucer(self, i):
        self.u_on[i] = False
        self.u_spr[i].hidden = True

    def _kill_saucer(self, i):
        self._boom(int(self.u_x[i]) + 5, int(self.u_y[i]) + 3)
        self._free_saucer(i)
        self.add_score(250)
        self.sound.play("boom")

    def _saucer_hit(self, x0, y0, x1, y1):
        for i in range(MAX_SAUCERS):
            if self.u_on[i]:
                ux = int(self.u_x[i])
                uy = int(self.u_y[i])
                if x1 > ux and x0 < ux + 10 and y1 > uy and y0 < uy + 6:
                    return i
        return -1

    def _update_saucers(self, dt):
        if self.stage <= CITY and not self.boss_on:
            self.saucer_t -= dt
            if self.saucer_t <= 0:
                self.saucer_t = max(1.5, 4.5 - self.stage - 0.6 * self.loop) + random.random() * 2
                self._spawn_saucer()
        for i in range(MAX_SAUCERS):
            if not self.u_on[i]:
                continue
            self.u_t[i] += dt
            self.u_x[i] -= (48.0 + 6.0 * self.loop) * dt
            x = int(self.u_x[i])
            if x <= -10:
                self._free_saucer(i)
                continue
            y = self.u_base[i] + 14.0 * math.sin(self.u_t[i] * 3.0)
            # swoop, but never into the rock
            mid = min(SW - 1, max(0, x + 5))
            y = max(self.ceil_y(mid) + 1, min(y, self.floor_y(mid) - 7))
            self.u_y[i] = y
            s = self.u_spr[i]
            s.x = x
            s.y = int(y)
            s[0] = int(self.u_t[i] * 8) & 1
            if x > self.px + 40 and random.random() < 0.25 * (1 + self.loop) * dt:
                self._enemy_shot(x, int(y) + 3)

    def _enemy_shot(self, x, y):
        for i in range(MAX_ESHOTS):
            if not self.e_on[i]:
                dx = self.px + SHIP_W / 2.0 - x
                dy = self.py + SHIP_H / 2.0 - y
                d = math.sqrt(dx * dx + dy * dy) or 1.0
                v = min(52.0 + 9.0 * self.loop, 85.0)
                self.e_on[i] = True
                self.e_x[i] = float(x)
                self.e_y[i] = float(y)
                self.e_vx[i] = dx / d * v
                self.e_vy[i] = dy / d * v
                s = self.e_spr[i]
                s.x = x
                s.y = y
                s.hidden = False
                return

    def _free_eshot(self, i):
        self.e_on[i] = False
        self.e_spr[i].hidden = True

    def _update_eshots(self, dt):
        for i in range(MAX_ESHOTS):
            if not self.e_on[i]:
                continue
            self.e_x[i] += self.e_vx[i] * dt
            self.e_y[i] += self.e_vy[i] * dt
            x = int(self.e_x[i])
            y = int(self.e_y[i])
            if (x < -3 or x >= SW or y < self.ceil_y(x + 1) - 2 or
                    y > self.floor_y(x + 1)):
                self._free_eshot(i)
            else:
                s = self.e_spr[i]
                s.x = x
                s.y = y

    # --- the base -------------------------------------------------------------------
    def _spawn_boss(self):
        self.boss_on = True
        self.boss_hp = 16 + 6 * self.loop
        self.boss_t = 1.5
        self.boss_flash = 0.0
        self.boss.x = SW
        self.boss.hidden = False
        self.fuel = max(self.fuel, 70.0)       # enough to finish the fight
        self.banner.set("DESTROY", "THE CORE", cy=30)
        self.banner_t = 1.8
        self.sound.play("ufo")

    def _boss_box(self, y0, y1):
        return y1 > self.boss.y and y0 < self.boss.y + BOSS_H

    def _hit_boss(self, y0, y1, bomb=False):
        """Lasers only hurt the core; a bomb on the tower always counts."""
        core = self.boss.y + BOSS_CORE_Y
        if not bomb and not (y1 > core and y0 < core + BOSS_CORE_H):
            self.sound.play("blip")
            return
        if self.boss_hp <= 0:
            return
        self.boss_hp -= 1
        self.boss_flash = 0.12
        self.add_score(50)
        self.sound.play("hit")
        if self.boss_hp <= 0:
            self._boss_down()

    def _boss_down(self):
        bx, by = self.boss.x, self.boss.y
        self.boss.hidden = True
        self.boss_flash = 0.0
        for i in range(MAX_LASERS):
            self._free_laser(i)
        for i in range(MAX_BOMBS):
            self._free_bomb(i)
        for dx, dy in ((6, 8), (20, 20), (8, 32), (22, 6)):
            self._boom(bx + dx, by + dy)
        for i in range(MAX_ESHOTS):
            self._free_eshot(i)
        for i in range(MAX_SAUCERS):
            self._free_saucer(i)
        bonus = 2000 + 1000 * self.loop
        self.add_score(bonus)
        self.state = "clear"
        self.timer = 0.0
        self.banner_t = 0.0
        self.banner.set("BASE WRECKED!", "BONUS %d" % bonus, cy=34)
        self.sound.play("bonus")
        self.lights.flash((0, 255, 80), 1.0)

    def _update_boss(self, dt):
        if not self.boss_on or self.boss_hp <= 0:
            return
        if self.boss_flash > 0:
            self.boss_flash -= dt
            self.boss.hidden = int(self.boss_flash * 30) & 1 == 1 and self.boss_flash > 0
        if self.boss.x > BOSS_STOP:
            return
        self.boss_t -= dt
        if self.boss_t <= 0:
            self.boss_t = max(0.7, 1.5 - 0.2 * self.loop)
            self._enemy_shot(self.boss.x - 2, self.boss.y + 4 + random.randrange(24))
            if random.random() < 0.3:
                self._spawn_saucer()

    # --- explosions ---------------------------------------------------------------
    def _boom(self, x, y):
        i = self.k_next
        self.k_next = (i + 1) % MAX_BOOMS
        self.k_t[i] = 0.36
        s = self.k_spr[i]
        s[0] = 0
        s.x = int(x) - 4
        s.y = int(y) - 4
        s.hidden = False

    def _update_booms(self, dt, step=0):
        for i in range(MAX_BOOMS):
            t = self.k_t[i]
            if t <= 0:
                continue
            t -= dt
            self.k_t[i] = t
            s = self.k_spr[i]
            if t <= 0:
                s.hidden = True
            else:
                s[0] = 0 if t > 0.24 else (1 if t > 0.12 else 2)
                s.x -= step
