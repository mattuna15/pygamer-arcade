# ROAD RASCAL - top-down road combat with a weapons van (original art).
# Joystick: steer, up to speed up, down to brake.  A: machine guns (hold).
# B: special weapon.  SELECT: change gear (low / high).  START: pause.
# Drive up the back of the van to dock.
# Part 5 of 5 (the others are rascal_data, _road, _cars and _gear).
import random
import displayio
import vectorio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet
from games.rascal_data import (
    SW, TOP, BOT, CW, OX, COLS, ROWS, CAR_W, CAR_H, PY_MIN, PY_MAX, PY_MID, GRASS_RGB,
    MAX_CARS, MAX_ITEMS, MAX_BULLETS, MAX_MISSILES, MAX_BOOMS, F_PLAYER, F_SHIELD,
    F_MISSILE, W_NONE, V_NONE, FREE_TIME, FUEL_MAX, FUEL_BURN, FUEL_BAR_W, EXTRA_LIFE,
    DIST_STEP, LEVEL_PX, CRUISE, CRUISE_MAX, BOOST, BRAKE, STEER, GRIP, DIST_POINTS,
    GEAR_RGB, PACE_SPEED, PACE_MAX, CAR_ART, CAR_COL, ITEM_ART, ITEM_COL, ICON_ART, VAN_COL,
    ROAD_COL, van_art, road_bitmap,)
from games.rascal_road import Road
from games.rascal_cars import Cars
from games.rascal_gear import Gear

NOTE_Y = TOP + 8           # short messages at the top of the road


class Game(Road, Cars, Gear, Game):
    ID = "rascal"
    TITLE = "ROAD RASCAL"
    FPS = 20               # scrolling redraws most of the screen

    def setup(self):
        root = self.root
        pal = displayio.Palette(len(ROAD_COL))
        for i in range(len(ROAD_COL)):
            pal[i] = ROAD_COL[i]
        tiles = road_bitmap()
        strips = []
        for c in range(COLS):
            strips.append(displayio.TileGrid(tiles, pixel_shader=pal, width=1, height=ROWS,
                                             tile_width=CW, tile_height=CW,
                                             x=OX + c * CW, y=TOP - CW))
            root.append(strips[c])
        # plain verges at the sides never move, so they cost nothing to redraw
        verge = displayio.Palette(1)
        verge[0] = GRASS_RGB
        for x in (0, OX + COLS * CW):
            root.append(vectorio.Rectangle(pixel_shader=verge, width=OX, height=BOT - TOP,
                                           x=x, y=TOP))
        self.level = 0
        self._init_road(strips)

        items = SpriteSheet(ITEM_ART, ITEM_COL)
        self.i_spr = self._pool(items, MAX_ITEMS)
        self.i_kind = [0] * MAX_ITEMS
        self.i_x = [0] * MAX_ITEMS
        self.i_y = [0] * MAX_ITEMS

        self.van_spr = SpriteSheet([van_art()], VAN_COL).sprite(0, 0, 0)
        self.van_spr.hidden = True
        root.append(self.van_spr)

        cars = SpriteSheet(CAR_ART, CAR_COL)
        self.c_spr = self._pool(cars, MAX_CARS)
        self.c_kind = [0] * MAX_CARS
        self.c_x = [0.0] * MAX_CARS
        self.c_y = [0.0] * MAX_CARS
        self.c_v = [0.0] * MAX_CARS       # its speed along the road
        self.c_vx = [0.0] * MAX_CARS      # sideways shove
        self.c_lat = [0.0] * MAX_CARS     # wanted distance from the road centre
        self.c_hp = [0] * MAX_CARS
        self.c_t = [0.0] * MAX_CARS
        self.c_s = [0.0] * MAX_CARS       # time alongside (see _think)

        self.player = cars.sprite(F_PLAYER, 0, 0)
        root.append(self.player)

        shot = SpriteSheet([("yy", "yy", "ww", "ww")], {"y": gfx.YELLOW, "w": gfx.WHITE})
        self.s_spr = self._pool(shot, MAX_BULLETS)
        self.s_x = [0] * MAX_BULLETS
        self.s_y = [-99.0] * MAX_BULLETS
        self.m_spr = self._pool(items, MAX_MISSILES)
        for s in self.m_spr:
            s[0] = F_MISSILE
        self.m_x = [0] * MAX_MISSILES
        self.m_y = [-99.0] * MAX_MISSILES
        self.k_spr = self._pool(items, MAX_BOOMS)
        self.k_t = [0.0] * MAX_BOOMS
        self.k_next = 0

        icon = SpriteSheet([ICON_ART], CAR_COL)
        self.attach_hud(Hud(root, icon, gfx.WHITE, lives_y=121))
        label = gfx.Text(44, 121, 4, gfx.ORANGE)
        label.set("FUEL")
        root.append(label.group)
        frame = SpriteSheet([("#" * (FUEL_BAR_W + 2),)], {"#": gfx.GREY})
        for y in (121, 127):
            root.append(frame.sprite(0, 69, y))
        # fuel bar: a row of 2 px cells, so draining only flips single tiles
        cell = SpriteSheet([("..",) * 5, ("gg",) * 5, ("yy",) * 5, ("rr",) * 5],
                           {"g": gfx.GREEN, "y": gfx.YELLOW, "r": gfx.RED})
        self.fuel_bar = cell.sprite(0, 70, 122, cols=FUEL_BAR_W // 2)
        root.append(self.fuel_bar)
        self.weapon_text = gfx.Text(SW - 6 * 6, 121, 6, gfx.GREY)
        root.append(self.weapon_text.group)
        # gear box in the top strip, between the score and the hi-score
        self.gear_pal = displayio.Palette(1)
        self.gear_pal[0] = GEAR_RGB[0]
        root.append(vectorio.Rectangle(pixel_shader=self.gear_pal, width=17, height=9,
                                       x=80, y=0))
        self.gear_text = gfx.Text(83, 1, 2, gfx.BLACK)
        self.gear_text.set("LO")
        root.append(self.gear_text.group)
        self.note = gfx.Overlay([(15, gfx.YELLOW, 1)], border=gfx.GREY, pad=1)
        root.append(self.note.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (17, gfx.WHITE, 1), (13, gfx.GREY, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.extra_at = EXTRA_LIFE
        self.hud.set_lives(self.lives)
        self.kills = 0
        self.speed = 0.0
        self.high = 0              # gear: 0 low, 1 high
        self.shift_t = 0.0         # time the gear box keeps flashing
        self.steer_v = 0.0
        self.dist = 0              # pixels driven
        self.dist_acc = 0
        self.fuel = FUEL_MAX
        self.fuel_cells = -1
        self.fuel_colour = 0
        self.free_t = FREE_TIME
        self.free_shown = -1
        self.note_t = 0.0
        self.weapon = W_NONE
        self.ammo = 0
        self.armour_t = 0.0
        self.invuln = 0.0
        self.skid_t = 0.0
        self.skid_v = 0.0
        self.grass_t = 0.0
        self.push_v = 0.0
        self.cool = 0.0
        self.gun_side = False
        self.car_t = 1.5
        self.fuel_t = 7.0
        self.hazard_t = 8.0
        self.van = V_NONE
        self.van_x = 0.0
        self.van_y = 0.0
        self.van_lat = 0.0
        self.van_t = 0.0
        self.van_wait = 12.0
        self.from_side = False
        self.docked = False
        self.timer = 0.0
        self.state = "ready"
        self.px = float(self.centre_at(PY_MID) - CAR_W // 2)
        self.py = float(PY_MID)
        self._place_player()
        self._show_weapon()
        self._draw_fuel()
        self.banner.set("ROAD RASCAL", "A:GUNS SEL:GEAR", "A: START", cy=40)
        self.sound.play("start")

    def _pool(self, sheet, n):
        out = []
        for _ in range(n):
            s = sheet.sprite(0, 0, 0)
            s.hidden = True
            self.root.append(s)
            out.append(s)
        return out

    def on_score(self, n):
        if self.score >= self.extra_at:
            self.extra_at += EXTRA_LIFE
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self._flash_text("EXTRA CAR!")

    def _flash_text(self, s):
        self.note.set(s, cy=NOTE_Y)
        self.note_t = 1.4
        self.free_shown = -1

    def _notes(self, dt):
        if self.free_t > 0:
            self.free_t -= dt
            if self.free_t <= 0:
                self._flash_text("FREE PLAY OVER")
        if self.note_t > 0:
            self.note_t -= dt
            if self.note_t <= 0:
                self.note.hidden = True
        elif self.free_t > 0:
            secs = int(self.free_t) + 1
            if secs != self.free_shown:
                self.free_shown = secs
                self.note.set("FREE PLAY %d" % secs, cy=NOTE_Y)

    # --- gears -------------------------------------------------------------------
    def _shift(self, high):
        if high == self.high:
            return
        self.high = high
        self.gear_text.set("HI" if high else "LO")
        self.gear_pal[0] = gfx.WHITE
        self.shift_t = 0.5
        self.lights.flash((255, 120, 0) if high else (0, 200, 0), 0.2)

    def _blink_gear(self, dt):
        if self.shift_t > 0:
            self.shift_t -= dt
            white = self.shift_t > 0 and int(self.shift_t * 10) & 1
            colour = gfx.WHITE if white else GEAR_RGB[self.high]
            if self.gear_pal[0] != colour:
                self.gear_pal[0] = colour

    def _pace(self):
        """How much faster than usual things come up the road."""
        return max(1.0, min(self.speed / PACE_SPEED, PACE_MAX))

    # --- the player's car --------------------------------------------------------
    def _place_player(self):
        self.player.x = int(self.px)
        self.player.y = int(self.py)

    def _steer(self, dt):
        inp = self.input
        gear = self.high
        cruise = min(CRUISE[gear] + 4.0 * self.level, CRUISE_MAX[gear])
        up = -inp.y                            # joystick up is negative
        want = cruise + up * (BOOST[gear] if up > 0 else BRAKE[gear])
        if self.grass_t > 0:
            want = 34.0
        gap = want - self.speed
        self.speed += max(-80.0 * dt, min(gap, 55.0 * dt))
        want_y = PY_MID - up * ((PY_MID - PY_MIN) if up > 0 else (PY_MAX - PY_MID))
        move = 30.0 * dt
        self.py += max(-move, min(want_y - self.py, move))
        grip = GRIP[gear] * dt
        self.steer_v += max(-grip, min(inp.x * STEER[gear] - self.steer_v, grip))
        vx = self.steer_v
        if self.skid_t > 0:
            self.skid_t -= dt
            vx = vx * 0.25 + self.skid_v
        if self.push_v:
            vx += self.push_v
            left = abs(self.push_v) - 110.0 * dt
            self.push_v = 0.0 if left <= 0 else (left if self.push_v > 0 else -left)
        self.px = max(2.0, min(self.px + vx * dt, SW - CAR_W - 2.0))

    def _check_road(self, dt):
        """Brushing the grass slows you; going further wrecks the car."""
        x = int(self.px)
        y = int(self.py)
        out = max(self.left_at(y + 3) - x, self.left_at(y + 11) - x,
                  x + CAR_W - self.right_at(y + 3), x + CAR_W - self.right_at(y + 11))
        if out <= 2:
            self.grass_t = 0.0
            return
        if self.invuln > 0 or self.armour_t > 0:
            # protected: held at the kerb instead
            self.px = max(self.left_at(y + 7) - 1.0,
                          min(self.px, self.right_at(y + 7) - CAR_W + 1.0))
            self.grass_t = 0.0
            return
        self.grass_t += dt
        if out > 6 or self.grass_t > 0.5:
            self._die("OFF ROAD!")

    def _die(self, why):
        if self.state != "play":
            return
        free = self.free_t > 0
        if not free:
            self.lives -= 1
            self.hud.set_lives(self.lives)
        self._boom(int(self.px) + 5, int(self.py) + 7)
        self._boom(int(self.px) + 2, int(self.py) + 3)
        self.player.hidden = True
        self.state = "dying"
        self.timer = 0.0
        self._shift(0)             # every wreck puts you back in low
        self.steer_v = 0.0
        if free:
            line = "FREE PLAY"
        else:
            line = "%d LEFT" % self.lives if self.lives else ""
        self.banner.set(why, line, cy=40)
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)

    def _respawn(self):
        self._clear_road()
        self._free_van()
        for i in range(MAX_BULLETS):
            self._free_bullet(i)
        for i in range(MAX_MISSILES):
            self._free_missile(i)
        self.van_wait = max(self.van_wait, 8.0)
        self.fuel = max(self.fuel, 60.0)
        self.py = float(PY_MID)
        self.px = float(self.centre_at(PY_MID + 7) - CAR_W // 2)
        self.speed = 40.0
        self.skid_t = self.push_v = self.grass_t = self.armour_t = 0.0
        self.invuln = 2.0
        self.car_t = 2.0
        self._place_player()
        self.player[0] = F_PLAYER
        self.player.hidden = False
        self.banner.set("")
        self.state = "play"

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.note.hidden = True
        self.finish(self.banner)

    # --- fuel -----------------------------------------------------------------------
    def _draw_fuel(self):
        cells = FUEL_BAR_W // 2
        n = int(self.fuel * cells / FUEL_MAX + 0.99)
        colour = 1 if self.fuel > 40 else (2 if self.fuel > 20 else 3)
        if n == self.fuel_cells and colour == self.fuel_colour:
            return
        self.fuel_cells = n
        self.fuel_colour = colour
        for i in range(cells):
            self.fuel_bar[i] = colour if i < n else 0

    def _burn(self, dt):
        self.fuel -= FUEL_BURN * dt
        if self.free_t > 0:
            self.fuel = max(self.fuel, 60.0)
        if self.fuel <= 0:
            self.fuel = 0.0
            self._die("OUT OF FUEL")

    def _travel(self, step):
        self.dist += step
        self.dist_acc += step
        if self.dist_acc >= DIST_STEP:
            self.dist_acc -= DIST_STEP
            self.add_score(DIST_POINTS[self.high])
            self.level = min(8, self.dist // LEVEL_PX)

    def _protection(self, dt):
        """Blink after a respawn; show the armour plate while it lasts."""
        if self.invuln > 0:
            self.invuln -= dt
            if not self.docked:
                self.player.hidden = self.invuln > 0 and int(self.invuln * 10) & 1 == 1
        if self.armour_t > 0:
            self.armour_t -= dt
            on = self.armour_t > 1.5 or int(self.armour_t * 8) & 1 == 0
            frame = F_SHIELD if self.armour_t > 0 and on else F_PLAYER
            if self.player[0] != frame:
                self.player[0] = frame

    # --- main update --------------------------------------------------------------------
    def update(self, dt):
        st = self.state
        inp = self.input
        self._blink_gear(dt)
        if st == "play":
            if inp.pressed[SELECT] and not self.docked:
                self._shift(1 - self.high)
            self._notes(dt)
            self._protection(dt)
            if self.docked:
                self.speed = max(50.0, self.speed - 40.0 * dt)
            else:
                self._steer(dt)
            step = self._scroll(dt)
            self._travel(step)
            self._drive_van(dt)
            if not self.docked:
                self._spawn_traffic(dt)
                self._fire(dt)
            self._spawn_items(dt)
            self._update_cars(dt)
            self._update_items(dt, step)
            self._update_bullets(dt)
            self._update_missiles(dt)
            self._update_booms(dt, step)
            if self.state == "play" and not self.docked:
                self._collide()
                self._van_contact()
            if self.state == "play" and not self.docked:
                self._check_road(dt)
                self._place_player()
            if self.state == "play" and not self.docked:
                self._burn(dt)
            self._draw_fuel()
        elif st == "ready":
            if inp.pressed[A]:
                inp.pressed[A] = False
                self.banner.set("")
                self.state = "play"
        elif st == "dying":
            self.timer += dt
            self._update_booms(dt)
            if self.timer > 1.4:
                if self.lives <= 0:
                    self._game_over()
                else:
                    self._respawn()
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8 and (inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]):
                self.quit()
