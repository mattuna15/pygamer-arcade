# ROAD RASCAL, part 3 of 5: traffic, road items and explosions.
# Everything lives in fixed pools; slots are reused.
import random
from games.rascal_data import (
    TOP, BOT, CAR_W, CAR_H, MAX_CARS, MAX_ITEMS, MAX_BOOMS, NONE, CIVIL, HOG, SLASHER,
    ARMOUR, WRECK, CAR_HP, CAR_POINTS, CIVIL_PENALTY, SIDE_PUSH, F_CIVIL, F_HOG,
    F_SLASHER, F_ARMOUR, F_WRECK, I_NONE, I_OIL, I_BARREL, I_FUEL, I_MYOIL, I_SMOKE,
    F_BOOM1, F_BOOM2, F_SPARK, FUEL_MAX, FUEL_CAN, V_NONE, VAN_W, VAN_H, F_SPIKES, BARGE,
    ALONGSIDE, WINDUP, RAM_TIME, SPIKE_TIME,)


class Cars:
    """Traffic methods of the game (mixed into Game)."""

    # --- spawning ----------------------------------------------------------
    def _add_car(self, kind, y, speed, lane):
        """Put a car on the road; returns its slot or -1."""
        slot = -1
        for i in range(MAX_CARS):
            if not self.c_kind[i]:
                slot = i
            elif abs(self.c_y[i] - y) < CAR_H + 6:
                return -1                       # too close to another car
        if slot < 0:
            return -1
        i = slot
        left, right = self.left_at(int(y) + 7), self.right_at(int(y) + 7)
        lat = lane * (right - left - CAR_W - 6) // 2
        self.c_kind[i] = kind
        self.c_lat[i] = float(lat)
        self.c_x[i] = float((left + right - CAR_W) // 2 + lat)
        self.c_y[i] = float(y)
        self.c_v[i] = float(speed)
        self.c_vx[i] = 0.0
        self.c_hp[i] = CAR_HP[kind]
        self.c_t[i] = 8.0                       # how long an enemy stays keen
        self.c_s[i] = 0.0                       # time alongside, for its attack
        if kind == CIVIL:
            frame = F_CIVIL + random.randint(0, 1)
        else:
            frame = (F_HOG, F_SLASHER, F_ARMOUR)[kind - HOG]
        s = self.c_spr[i]
        s[0] = frame
        s.x = int(self.c_x[i])
        s.y = int(y)
        s.hidden = False
        return i

    def _free_car(self, i):
        self.c_kind[i] = NONE
        self.c_spr[i].hidden = True

    def _spawn_traffic(self, dt):
        self.car_t -= dt * self._pace()
        if self.car_t > 0 or self.van != V_NONE:
            return
        level = self.level
        self.car_t = max(0.7, 1.9 - 0.18 * level) + random.random() * 0.8
        r = random.random()
        enemy = 0.34 + 0.05 * level
        if self.free_t > 0:
            kind = HOG if r < 0.12 else CIVIL
        elif r > enemy:
            kind = CIVIL
        else:
            r = random.random()
            if r < 0.15 + 0.04 * level and level > 0:
                kind = ARMOUR
            elif r < 0.45:
                kind = SLASHER
            else:
                kind = HOG
        lane = random.randint(-1, 1)
        if kind != CIVIL and random.random() < 0.5:
            # comes up from behind, on the side away from the player
            lane = -1 if self.px > self.centre_at(int(self.py)) else 1
            self._add_car(kind, BOT + 2, self.speed + 26.0, lane)
        else:
            self._add_car(kind, TOP - CAR_H, 28.0 if kind == CIVIL else 34.0, lane)

    def _add_item(self, kind, x, y):
        for i in range(MAX_ITEMS):
            if not self.i_kind[i]:
                self.i_kind[i] = kind
                self.i_x[i] = x
                self.i_y[i] = y
                s = self.i_spr[i]
                s[0] = kind
                s.x = x
                s.y = y
                s.hidden = False
                return i
        return -1

    def _free_item(self, i):
        self.i_kind[i] = I_NONE
        self.i_spr[i].hidden = True

    def _spawn_items(self, dt):
        self.fuel_t -= dt
        self.hazard_t -= dt * self._pace()
        if self.fuel_t <= 0:
            self.fuel_t = 6.0 if self.fuel < 45 else 10.0
            self._drop_ahead(I_FUEL)
        if self.hazard_t <= 0:
            self.hazard_t = max(2.5, 6.0 - 0.6 * self.level) + random.random() * 3.0
            if self.free_t <= 0 and self.van == V_NONE:
                self._drop_ahead(I_OIL if random.random() < 0.55 else I_BARREL)

    def _drop_ahead(self, kind):
        y = TOP - 8
        left, right = self.left_at(y) + 4, self.right_at(y) - 12
        self._add_item(kind, random.randint(left, right), y)

    # --- explosions ----------------------------------------------------------
    def _boom(self, x, y):
        i = self.k_next
        self.k_next = (i + 1) % MAX_BOOMS
        self.k_t[i] = 0.36
        s = self.k_spr[i]
        s[0] = F_BOOM1
        s.x = x - 4
        s.y = y - 4
        s.hidden = False

    def _spark(self, x, y):
        """A brief glint, clearly not an explosion."""
        i = self.k_next
        self._boom(x, y)
        self.k_t[i] = 0.1
        self.k_spr[i][0] = F_SPARK

    def _update_booms(self, dt, step=0):
        for i in range(MAX_BOOMS):
            if self.k_t[i] > 0:
                self.k_t[i] -= dt
                s = self.k_spr[i]
                if self.k_t[i] <= 0:
                    s.hidden = True
                else:
                    if s[0] != F_SPARK:
                        s[0] = F_BOOM2 if self.k_t[i] < 0.24 else F_BOOM1
                    s.y = s.y + step

    # --- wrecking ----------------------------------------------------------------
    def _wreck(self, i):
        """Destroy a car, scoring (or paying) for it."""
        kind = self.c_kind[i]
        if kind == WRECK or not kind:
            return
        self.c_kind[i] = WRECK
        self.c_t[i] = 0.7
        self.c_v[i] = 0.0
        self.c_vx[i] = 0.0
        self.c_spr[i][0] = F_WRECK
        self._boom(int(self.c_x[i]) + 5, int(self.c_y[i]) + 7)
        self.sound.play("boom")
        if kind == CIVIL:
            self.add_score(-CIVIL_PENALTY)
            self._flash_text("CIVILIAN -%d" % CIVIL_PENALTY)
        else:
            self.kills += 1
            self.add_score(CAR_POINTS[kind])
            self.lights.flash((255, 140, 0), 0.25)

    def _hit_car(self, i, damage):
        if self.c_kind[i] == CIVIL:
            self._wreck(i)
            return
        self.c_hp[i] -= damage
        if self.c_hp[i] <= 0:
            self._wreck(i)
        else:
            self._spark(int(self.c_x[i]) + 5, int(self.c_y[i]) + CAR_H - 3)
            self.sound.play("hit")

    # --- driving ------------------------------------------------------------------
    def _update_cars(self, dt):
        px, py = self.px, self.py
        spd = self.speed
        for i in range(MAX_CARS):
            kind = self.c_kind[i]
            if not kind:
                continue
            x, y = self.c_x[i], self.c_y[i]
            y += (spd - self.c_v[i]) * dt
            if kind == WRECK:
                self.c_t[i] -= dt
                if self.c_t[i] <= 0 or y > BOT:
                    self._free_car(i)
                    continue
            elif kind != CIVIL:
                self._think(i, dt, x, y, px, py)
            if y > BOT + 12 or y < TOP - 40:
                self._free_car(i)
                continue
            vx = self.c_vx[i]
            iy = int(y) + 7
            left, right = self.left_at(iy), self.right_at(iy)
            if kind != WRECK:
                if vx:
                    # shoved: slides sideways and may leave the road
                    x += vx * dt
                    vx = max(0.0, abs(vx) - 90.0 * dt) * (1.0 if vx > 0 else -1.0)
                    self.c_vx[i] = vx if abs(vx) > 6.0 else 0.0
                    self.c_lat[i] = x - (left + right - CAR_W) // 2
                    if x < left - 3 or x + CAR_W > right + 3:
                        self.c_x[i], self.c_y[i] = x, y
                        self._wreck(i)
                        continue
                else:
                    want = (left + right - CAR_W) // 2 + self.c_lat[i]
                    want = max(left + 2, min(want, right - CAR_W - 2))
                    move = (34.0 if kind == CIVIL else
                            70.0 if self._attacking(i) else 28.0) * dt
                    x += max(-move, min(want - x, move))
                    x = max(left, min(x, right - CAR_W))
            self.c_x[i], self.c_y[i] = x, y
            s = self.c_spr[i]
            s.x = int(x)
            s.y = int(y)

    def _attacking(self, i):
        """True while a car is mid-barge, or has its blades out."""
        kind = self.c_kind[i]
        return (kind == HOG or kind == SLASHER or kind == ARMOUR) and \
            self.c_s[i] >= self._windup(kind)

    def _windup(self, kind):
        t = max(0.45, WINDUP[kind] - 0.05 * self.level)
        return t * 0.8 if self.high else t      # high gear: they strike sooner

    def _think(self, i, dt, x, y, px, py):
        """Enemies close in alongside the player, then attack: hogs and the
        armoured car swing out and barge, the black car pops its blades."""
        self.c_t[i] -= dt
        spd = self.speed
        if self.c_t[i] <= 0:
            want = spd - 34.0            # gives up and drops back
        elif y > py + 6:
            want = spd + 24.0
        elif y < py - 8:
            want = spd - 22.0
        else:
            want = spd
        v = self.c_v[i]
        self.c_v[i] = v + max(-60.0 * dt, min(want - v, 60.0 * dt))
        kind = self.c_kind[i]
        attack = False
        if self.c_t[i] > 0 and -ALONGSIDE < y - py < ALONGSIDE and not self.c_vx[i]:
            self.c_s[i] += dt
            windup = self._windup(kind)
            attack = self.c_s[i] >= windup
            if self.c_s[i] > windup + (SPIKE_TIME if kind == SLASHER else RAM_TIME):
                self.c_s[i] = 0.0
                attack = False
            # sit out to one side, then close right in
            iy = int(y) + 7
            mine = px - (self.left_at(iy) + self.right_at(iy) - CAR_W) // 2
            side = 1.0 if x > px else -1.0
            if kind == SLASHER:
                gap, rate = (9.0, 16.0) if attack else (15.0, 26.0)
            else:
                gap, rate = (3.0, 70.0) if attack else (16.0, 26.0)
            rate *= dt
            self.c_lat[i] += max(-rate, min(mine + side * gap - self.c_lat[i], rate))
        else:
            self.c_s[i] = 0.0
        if kind == SLASHER:
            # the blades flicker for a moment before they stay out: a warning
            t = self.c_s[i]
            warn = t > self._windup(kind) - 0.3 and int(t * 12) & 1
            frame = F_SPIKES if attack or warn else F_SLASHER
            if self.c_spr[i][0] != frame:
                self.c_spr[i][0] = frame

    # --- items --------------------------------------------------------------------
    def _update_items(self, dt, step):
        px, py = int(self.px), int(self.py)
        for i in range(MAX_ITEMS):
            kind = self.i_kind[i]
            if not kind:
                continue
            y = self.i_y[i] + step
            if y >= BOT:
                self._free_item(i)
                continue
            self.i_y[i] = y
            self.i_spr[i].y = y
            x = self.i_x[i]
            if kind >= I_MYOIL:
                # our own slick or smoke: enemies behind lose control
                for j in range(MAX_CARS):
                    c = self.c_kind[j]
                    if (c and c != WRECK and not self.c_vx[j] and
                            -CAR_W < self.c_x[j] - x < 8 and -CAR_H < self.c_y[j] - y < 8):
                        if kind == I_SMOKE:
                            self._wreck(j)
                        else:
                            side = -1.0 if self.c_x[j] < self.centre_at(y) else 1.0
                            self.c_vx[j] = side * 90.0
                continue
            if self.docked or px + CAR_W - 2 <= x or px + 2 >= x + 8 or \
                    py + CAR_H - 1 <= y or py + 1 >= y + 8:
                continue
            if kind == I_FUEL:
                self.fuel = min(FUEL_MAX, self.fuel + FUEL_CAN)
                self.add_score(50)
                self._free_item(i)
                self.sound.play("bonus")
                self.lights.flash((0, 200, 0), 0.2)
            elif self.armour_t > 0 or self.invuln > 0:
                continue
            elif kind == I_OIL:
                if self.skid_t <= 0:
                    self.skid_t = 0.7
                    self.skid_v = 46.0 if random.random() < 0.5 else -46.0
                    self.sound.play("hit")
            elif kind == I_BARREL:
                self._boom(x + 4, y + 4)
                self._free_item(i)
                self._die("SMASH!")
                return

    # --- the player against the traffic ----------------------------------------
    def _collide(self):
        for i in range(MAX_CARS):
            kind = self.c_kind[i]
            if not kind or kind == WRECK:
                continue
            px, py = self.px, self.py
            dx = self.c_x[i] - px
            dy = self.c_y[i] - py
            attack = self._attacking(i)
            # closing very fast on its tail is a rear-end, however far in we got
            beside = -9 < dy < 9 and not (
                dy < 0 and -6 < dx < 6 and self.speed - self.c_v[i] > 70.0)
            # the black car's blades reach further than its body
            reach = CAR_W + 2 if attack and beside and kind == SLASHER else CAR_W - 1
            if not (-reach < dx < reach and -CAR_H + 1 < dy < CAR_H - 1):
                continue
            if self.armour_t > 0:
                self._wreck(i)
                continue
            if self.invuln > 0:
                continue
            side = 1.0 if dx > 0 else -1.0
            if beside:
                if kind == SLASHER and attack:
                    self._die("SLASHED!")
                    return
                self._barge(i, kind, side, attack)
            elif dy < 0 and self.speed > self.c_v[i]:
                self._boom(int(px) + 5, int(py))
                self._die("CRASH!")
                return
            else:
                # something nudged us from behind: it falls back
                self.c_y[i] = py + CAR_H if dy > 0 else py - CAR_H
                self.c_v[i] = self.speed - (18.0 if dy > 0 else -18.0)

    def _barge(self, i, kind, side, attack):
        """Side by side. Whoever is swinging in wins the shove."""
        mine = self.input.x * side > 0.3          # steering into it
        if attack:
            # they barge us; steering back into them takes some of the sting
            self.push_v = -side * SIDE_PUSH[kind] * (0.6 if mine else 1.0)
            self.c_s[i] = 0.0
            self.c_lat[i] += side * 8.0
            if mine:
                self.c_vx[i] = side * BARGE[kind] * 0.5
        elif mine:
            self.c_vx[i] = side * BARGE[kind]
            self.push_v = -side * SIDE_PUSH[kind] * 0.25
            self.lights.flash((255, 255, 255), 0.1)
        else:
            self.c_vx[i] = side * 36.0
            self.push_v = -side * SIDE_PUSH[kind] * 0.4
        self.px -= side * 1.0
        self.c_x[i] = self.px + side * (CAR_W - 1)
        self.sound.play("hit")

    def _clear_road(self):
        for i in range(MAX_CARS):
            self._free_car(i)
        for i in range(MAX_ITEMS):
            self._free_item(i)
