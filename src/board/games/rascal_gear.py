# ROAD RASCAL, part 4 of 5: guns, special weapons and the weapons van.
import random
from games.rascal_data import (
    SW, TOP, BOT, CAR_W, CAR_H, MAX_CARS, MAX_BULLETS, MAX_MISSILES, WRECK, I_MYOIL,
    I_SMOKE, W_NONE, W_OIL, W_SMOKE, W_MISSILE, W_ARMOUR, W_SHORT, W_LONG, W_AMMO,
    ARMOUR_TIME, VAN_W, VAN_H, VAN_Y, V_NONE, V_ARRIVE, V_WAIT, V_DOCKED, V_LEAVE,
    FUEL_MAX,)
from arcade.inputs import A, B


class Gear:
    """Weapon and van methods of the game (mixed into Game)."""

    # --- guns -----------------------------------------------------------------
    def _fire(self, dt):
        self.cool -= dt
        inp = self.input
        if (inp.pressed[A] or inp.held[A]) and self.cool <= 0:
            for i in range(MAX_BULLETS):
                if self.s_y[i] < 0:
                    self.cool = 0.18
                    self.s_y[i] = self.py - 4
                    self.s_x[i] = int(self.px) + (1 if self.gun_side else 7)
                    self.gun_side = not self.gun_side
                    s = self.s_spr[i]
                    s.x = self.s_x[i]
                    s.y = int(self.s_y[i])
                    s.hidden = False
                    self.sound.play("shoot")
                    break
        if inp.pressed[B]:
            self._special()

    def _free_bullet(self, i):
        self.s_y[i] = -99.0
        self.s_spr[i].hidden = True

    def _car_in(self, x0, x1, y0, y1):
        """The lowest car overlapping the box, or -1."""
        best, low = -1, -999.0
        for i in range(MAX_CARS):
            kind = self.c_kind[i]
            if (kind and kind != WRECK and x1 > self.c_x[i] and x0 < self.c_x[i] + CAR_W
                    and y1 > self.c_y[i] and y0 < self.c_y[i] + CAR_H and self.c_y[i] > low):
                best, low = i, self.c_y[i]
        return best

    def _van_in(self, x0, x1, y0, y1):
        return (self.van != V_NONE and x1 > self.van_x and x0 < self.van_x + VAN_W
                and y1 > self.van_y and y0 < self.van_y + VAN_H)

    def _update_bullets(self, dt):
        move = 190.0 * dt
        for i in range(MAX_BULLETS):
            y = self.s_y[i]
            if y < 0:
                continue
            x = self.s_x[i]
            ny = y - move
            # test the whole stretch swept this frame so nothing is skipped
            j = self._car_in(x, x + 2, ny, y + 4)
            if j >= 0:
                self._hit_car(j, 1)
                self._free_bullet(i)
            elif ny < TOP or self._van_in(x, x + 2, ny, y + 4):
                self._free_bullet(i)
            else:
                self.s_y[i] = ny
                self.s_spr[i].y = int(ny)

    # --- special weapons --------------------------------------------------------
    def _special(self):
        w = self.weapon
        if w == W_NONE or self.ammo <= 0:
            return
        px, py = int(self.px), int(self.py)
        y = min(py + CAR_H - 2, BOT - 8)
        if w == W_OIL:
            if self._add_item(I_MYOIL, px - 3, y) < 0:
                return
            self._add_item(I_MYOIL, px + 5, y + 3)
        elif w == W_SMOKE:
            if self._add_item(I_SMOKE, px - 7, y) < 0:
                return
            self._add_item(I_SMOKE, px + 1, y + 2)
            self._add_item(I_SMOKE, px + 9, y)
        elif w == W_MISSILE:
            for i in range(MAX_MISSILES):
                if self.m_y[i] < 0:
                    self.m_y[i] = float(py - 6)
                    self.m_x[i] = px + 1
                    s = self.m_spr[i]
                    s.x = px + 1
                    s.y = py - 6
                    s.hidden = False
                    break
            else:
                return
        elif w == W_ARMOUR:
            if self.armour_t > 0:
                return
            self.armour_t = ARMOUR_TIME
        self.ammo -= 1
        self.sound.play("start" if w == W_ARMOUR else "shoot")
        self._show_weapon()

    def _free_missile(self, i):
        self.m_y[i] = -99.0
        self.m_spr[i].hidden = True

    def _update_missiles(self, dt):
        move = 130.0 * dt
        for i in range(MAX_MISSILES):
            y = self.m_y[i]
            if y < 0:
                continue
            x = self.m_x[i]
            ny = y - move
            j = self._car_in(x + 2, x + 6, ny, y + 8)
            if j >= 0:
                self._hit_car(j, 99)
                self._free_missile(i)
            elif ny < TOP or self._van_in(x + 2, x + 6, ny, y + 8):
                self._boom(x + 4, int(y))
                self._free_missile(i)
            else:
                self.m_y[i] = ny
                self.m_spr[i].y = int(ny)

    def _show_weapon(self):
        if self.weapon == W_NONE:
            self.weapon_text.set(W_SHORT[0])
        else:
            self.weapon_text.set("%s %d" % (W_SHORT[self.weapon], self.ammo))
        self.weapon_text.color(0x707070 if not self.ammo else 0x40E0FF)

    # --- the weapons van ----------------------------------------------------------
    def _call_van(self):
        """The van drives in from behind or from the verge."""
        mid = self.centre_at(VAN_Y + 16)
        side = -1 if self.px + 5 > mid else 1       # the lane the player isn't in
        self.van_lat = float(side * 12)
        self.from_side = random.random() < 0.5
        if self.from_side:
            self.van_y = float(VAN_Y)
            self.van_x = float(-VAN_W if side < 0 else SW)
        else:
            self.van_y = float(BOT + 2)
            self.van_x = float(mid + self.van_lat - VAN_W // 2)
            # clear a path up the lane
            for i in range(MAX_CARS):
                if abs(self.c_x[i] - self.van_x - 4) < 16:
                    self._free_car(i)
        self.van = V_ARRIVE
        self.van_t = 0.0
        self._flash_text("WEAPONS VAN!")
        self._place_van()
        self.van_spr.hidden = False

    def _place_van(self):
        self.van_spr.x = int(self.van_x)
        self.van_spr.y = int(self.van_y)

    def _van_home(self):
        iy = int(self.van_y) + VAN_H // 2
        left, right = self.left_at(iy), self.right_at(iy)
        x = (left + right - VAN_W) // 2 + self.van_lat
        return max(left + 1, min(x, right - VAN_W - 1))

    def _drive_van(self, dt):
        if self.van == V_NONE:
            self.van_wait -= dt
            if self.van_wait <= 0:
                self._call_van()
            return
        if self.van == V_LEAVE:
            self.van_y -= 52.0 * dt
            if self.van_y + VAN_H < TOP:
                self.van = V_NONE
                self.van_spr.hidden = True
                self.van_wait = random.uniform(18.0, 28.0)
                return
        home = self._van_home()
        if self.van == V_ARRIVE:
            move = 40.0 * dt
            self.van_x += max(-move, min(home - self.van_x, move))
            self.van_y = max(float(VAN_Y), self.van_y - 36.0 * dt)
            if abs(self.van_x - home) < 1.5 and self.van_y <= VAN_Y:
                self.van = V_WAIT
                self.van_t = 14.0
        else:
            move = 34.0 * dt
            self.van_x += max(-move, min(home - self.van_x, move))
        if self.van == V_WAIT:
            self.van_t -= dt
            if self.van_t <= 0:
                self.van = V_LEAVE
        elif self.van == V_DOCKED:
            self.van_t -= dt
            if self.van_t <= 0:
                self._undock()
        self._place_van()

    def _van_contact(self):
        """Dock if the player drives up the ramp, otherwise bounce off."""
        if self.van != V_ARRIVE and self.van != V_WAIT:
            return
        dx = self.px + CAR_W / 2 - (self.van_x + VAN_W / 2)
        back = self.van_y + VAN_H
        py = self.py
        if not (-13 < dx < 13 and self.van_y - CAR_H < py <= back):
            return
        if self.van == V_WAIT and -5 <= dx <= 5 and py > back - 6:
            self._dock()
        elif py > back - 5:
            # clipped a rear door: drop back
            self.py = back + 1
        else:
            side = 1.0 if dx > 0 else -1.0
            self.px = self.van_x + VAN_W / 2 + side * 13 - CAR_W / 2

    def _dock(self):
        self.van = V_DOCKED
        self.van_t = 1.8
        self.docked = True
        self.player.hidden = True
        self.weapon = self.weapon % W_ARMOUR + 1       # next in the sequence
        self.ammo = W_AMMO[self.weapon]
        self.fuel = FUEL_MAX
        self.push_v = 0.0
        self.skid_t = 0.0
        self._show_weapon()
        self.add_score(250)
        for i in range(MAX_CARS):
            self._free_car(i)
        self.banner.set("WEAPONS VAN", W_LONG[self.weapon], "B TO USE", cy=88)
        self.sound.play("bonus")
        self.lights.flash((0, 120, 255), 0.8)

    def _undock(self):
        self.banner.set("")
        self.docked = False
        self.player.hidden = False
        self.px = self.van_x + (VAN_W - CAR_W) // 2
        self.py = self.van_y + VAN_H + 1
        self.invuln = 1.2
        self.van = V_LEAVE

    def _free_van(self):
        self.van = V_NONE
        self.docked = False
        self.van_spr.hidden = True
