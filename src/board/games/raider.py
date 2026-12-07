# CANYON RAIDER - fly the caverns, bomb the fuel dumps, wreck the base
# (side-scrolling shooter, original art).
# Joystick: fly.  A: laser (hold for rapid fire).  B: bomb.  START: pause.
# Shoot or bomb the fuel tanks to refill; running dry costs a ship.
# Part 4 of 4 (the others are raider_data, raider_land, raider_foes).
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet
from games.raider_data import (
    SW, TOP, BOT, CW, COLS, STEP, ROWS, TH, CAVERN, STAGE_NAMES, SHIP_W, SHIP_H, SHIP_SPEED,
    LASER_SPEED, FUEL_MAX, FUEL_BURN, EXTRA_LIFE, FUEL_BAR_W, EMPTY, SILO, GUN, FLYING,
    MAX_GROUND, MAX_LASERS, MAX_BOMBS, MAX_SAUCERS, MAX_ESHOTS, MAX_BOOMS, BOSS_W, BOSS_H,
    SHIP_ART, SHIP_COL, GROUND_ART, GROUND_COL, SAUCER_ART, SAUCER_COL, BOOM_ART, BOOM_COL,
    terrain_bitmap, boss_art, BOSS_COL,)
from games.raider_land import Land
from games.raider_foes import Foes


class Game(Land, Foes, Game):
    ID = "raider"
    TITLE = "CANYON RAIDER"
    FPS = 20               # scrolling redraws a lot of screen

    def setup(self):
        root = self.root
        # No background layer: the display is black where nothing is drawn,
        # and every extra full-screen layer costs frame rate while scrolling.
        # Terrain is a stack of one-row tilegrids (ROWS for the ceiling, then
        # ROWS for the floor). Redrawing is the slow part on this board, so
        # empty strips are hidden, solid strips stay still and only strips
        # with an edge or windows in them move.
        bm = terrain_bitmap()
        pal = displayio.Palette(4)
        pal.make_transparent(0)
        self.rock = pal
        self.strips = []
        self.rows = []                 # copy of each strip's tile numbers
        ground = displayio.Group()
        for k in range(ROWS * 2):
            y = TOP + k * CW if k < ROWS else BOT - TH + (k - ROWS) * CW
            tg = displayio.TileGrid(bm, pixel_shader=pal, width=COLS, height=1,
                                    tile_width=CW, tile_height=CW, x=0, y=y)
            ground.append(tg)
            self.strips.append(tg)
            self.rows.append(bytearray(COLS))
        self.moving = bytearray(ROWS * 2)
        root.append(ground)

        # ground objects (and launched missiles); positions are plain ints so
        # they stay locked to the terrain
        sheet = SpriteSheet(GROUND_ART, GROUND_COL)
        self.g_spr = self._pool(sheet, MAX_GROUND)
        self.g_kind = [EMPTY] * MAX_GROUND
        self.g_x = [0] * MAX_GROUND
        self.g_y = [0.0] * MAX_GROUND
        self.g_t = [0.0] * MAX_GROUND

        self.boss = SpriteSheet([boss_art()], BOSS_COL).sprite(0, SW, BOT - 3 * STEP - BOSS_H)
        self.boss.hidden = True
        root.append(self.boss)

        self.u_spr = self._pool(SpriteSheet(SAUCER_ART, SAUCER_COL), MAX_SAUCERS)
        self.u_on = [False] * MAX_SAUCERS
        self.u_x = [0.0] * MAX_SAUCERS
        self.u_y = [0.0] * MAX_SAUCERS
        self.u_base = [0.0] * MAX_SAUCERS
        self.u_t = [0.0] * MAX_SAUCERS

        self.ship = SpriteSheet(SHIP_ART, SHIP_COL).sprite(0, 0, 0)
        root.append(self.ship)

        laser = SpriteSheet([("yyyyyyyy",)], {"y": gfx.YELLOW})
        self.l_spr = self._pool(laser, MAX_LASERS)
        self.l_on = [False] * MAX_LASERS
        self.l_x = [0.0] * MAX_LASERS

        bomb = SpriteSheet([(".w.", "www", "wrw", ".r.")], {"w": gfx.WHITE, "r": gfx.RED})
        self.b_spr = self._pool(bomb, MAX_BOMBS)
        self.b_on = [False] * MAX_BOMBS
        self.b_x = [0.0] * MAX_BOMBS
        self.b_y = [0.0] * MAX_BOMBS
        self.b_vx = [0.0] * MAX_BOMBS
        self.b_vy = [0.0] * MAX_BOMBS

        shot = SpriteSheet([(".r.", "rwr", ".r.")], {"w": gfx.WHITE, "r": gfx.RED})
        self.e_spr = self._pool(shot, MAX_ESHOTS)
        self.e_on = [False] * MAX_ESHOTS
        self.e_x = [0.0] * MAX_ESHOTS
        self.e_y = [0.0] * MAX_ESHOTS
        self.e_vx = [0.0] * MAX_ESHOTS
        self.e_vy = [0.0] * MAX_ESHOTS

        self.k_spr = self._pool(SpriteSheet(BOOM_ART, BOOM_COL), MAX_BOOMS)
        self.k_t = [0.0] * MAX_BOOMS
        self.k_next = 0

        icon = SpriteSheet([("rr......", ".wwcc...", "owwwwwwr", ".ggggg..")], SHIP_COL)
        self.attach_hud(Hud(root, icon, gfx.WHITE, lives_y=121))
        label = gfx.Text(58, 121, 4, gfx.ORANGE)
        label.set("FUEL")
        root.append(label.group)
        frame = SpriteSheet([("#" * (FUEL_BAR_W + 2),)], {"#": gfx.GREY})
        for y in (121, 127):
            root.append(frame.sprite(0, 83, y))
        # fuel bar: a row of 2 px cells, so draining only flips single tiles
        cell = SpriteSheet([("..",) * 5, ("gg",) * 5, ("yy",) * 5, ("rr",) * 5],
                           {"g": gfx.GREEN, "y": gfx.YELLOW, "r": gfx.RED})
        self.fuel_bar = cell.sprite(0, 84, 122, cols=FUEL_BAR_W // 2)
        root.append(self.fuel_bar)
        # people rescued, between the score and the hi-score
        root.append(SpriteSheet([(".##..", ".##..", "####.", "#..#.", ".##..", "#..#.", "#..#.")],
                                {"#": gfx.CYAN}).sprite(0, 76, 1))
        self.rescue_text = gfx.Text(83, 1, 3, gfx.CYAN)
        self.rescue_text.set("0")
        root.append(self.rescue_text.group)
        self.rescued = 0
        self.since_person = 0
        self.person_gap = 8          # columns until the first person
        self.level_next = False
        self.splat_text = gfx.Text(0, 0, 6, gfx.RED)
        self.splat_text.set("SPLAT!")
        self.splat_text.hidden = True
        root.append(self.splat_text.group)
        self.splat_slot = -1
        self.stage_text = gfx.Text(SW - 4 * 6, 121, 4, gfx.GREY)
        root.append(self.stage_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (17, gfx.WHITE, 1), (9, gfx.GREY, 1)])
        root.append(self.banner.group)

        # terrain column data, one entry per tile: height at the left in
        # units and slope (-1, 0, 1)
        self.fh = [3] * COLS
        self.fd = [0] * COLS
        self.ch = [1] * COLS
        self.cd = [0] * COLS

        self.lives = 3
        self.loop = 0
        self.extra_at = EXTRA_LIFE
        self.hud.set_lives(self.lives)
        self.fuel = FUEL_MAX
        self.fuel_cells = -1
        self.fuel_colour = 0
        self.off = 0            # pixels scrolled into the first column
        self.scroll_acc = 0.0
        self.banner_t = 0.0
        self.boss_hp = 0
        self.boss_on = False
        self.boss_flash = 0.0
        self.boss_t = 0.0
        self.city_left = 0
        self.city_h = 3
        self.target_f, self.target_c, self.target_n = 4, 2, 0
        self._start_stage(CAVERN, announce=False)
        for i in range(COLS):
            self._set_column(i, 3, 0, 1, 0)
        self._sort_strips()
        self.px = 24.0
        self.py = 60.0
        self.invuln = 0.0
        self.cool = 0.0
        self.saucer_t = 5.0
        self.timer = 0.0
        self.state = "ready"
        self._place_ship()
        self._draw_fuel()
        self.banner.set("CANYON RAIDER", "A:FIRE  B:BOMB", "A: LAUNCH", cy=34)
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

    # --- the ship's weapons --------------------------------------------------------
    def _fire(self, dt):
        self.cool -= dt
        inp = self.input
        if (inp.pressed[A] or inp.held[A]) and self.cool <= 0:
            for i in range(MAX_LASERS):
                if not self.l_on[i]:
                    self.cool = 0.22
                    self.l_on[i] = True
                    self.l_x[i] = self.px + SHIP_W - 4
                    s = self.l_spr[i]
                    s.x = int(self.l_x[i])
                    s.y = int(self.py) + 4
                    s.hidden = False
                    self.sound.play("shoot")
                    break
        if inp.pressed[B]:
            for i in range(MAX_BOMBS):
                if not self.b_on[i]:
                    self.b_on[i] = True
                    self.b_x[i] = self.px + 5
                    self.b_y[i] = self.py + SHIP_H - 1
                    self.b_vx[i] = 45.0
                    self.b_vy[i] = 10.0
                    s = self.b_spr[i]
                    s.x = int(self.b_x[i])
                    s.y = int(self.b_y[i])
                    s.hidden = False
                    break

    def _free_laser(self, i):
        self.l_on[i] = False
        self.l_spr[i].hidden = True

    def _update_lasers(self, dt):
        move = LASER_SPEED * dt
        for i in range(MAX_LASERS):
            if not self.l_on[i]:
                continue
            s = self.l_spr[i]
            y = s.y
            x0 = int(self.l_x[i])
            self.l_x[i] += move
            x = int(self.l_x[i])
            # test the whole stretch swept this frame so nothing is skipped
            x1 = x + 8
            u = self._saucer_hit(x0, y - 1, x1, y + 2)
            g = self._ground_hit(x0, y - 1, x1, y + 2, True)
            if u >= 0:
                self._kill_saucer(u)
                self._free_laser(i)
            elif g >= 0:
                self._kill_ground(g)
                self._free_laser(i)
            elif self.boss_on and x1 > self.boss.x and self._boss_box(y, y + 1):
                self._hit_boss(y, y + 1)
                self._free_laser(i)
            elif x >= SW or self._rock_between(x0, x1, y):
                self._free_laser(i)
            else:
                s.x = x

    def _rock_between(self, x0, x1, y):
        for x in range(x0, min(x1, SW), 4):
            if y >= self.floor_y(x) or y < self.ceil_y(x):
                return True
        return False

    def _free_bomb(self, i):
        self.b_on[i] = False
        self.b_spr[i].hidden = True

    def _update_bombs(self, dt):
        for i in range(MAX_BOMBS):
            if not self.b_on[i]:
                continue
            self.b_vy[i] = min(self.b_vy[i] + 130.0 * dt, 95.0)
            self.b_vx[i] = max(self.b_vx[i] - 30.0 * dt, 8.0)
            self.b_x[i] += self.b_vx[i] * dt
            self.b_y[i] += self.b_vy[i] * dt
            x = int(self.b_x[i])
            y = int(self.b_y[i])
            u = self._saucer_hit(x, y, x + 3, y + 4)
            g = self._ground_hit(x - 1, y, x + 4, y + 5, True)
            if u >= 0:
                self._kill_saucer(u)
                self._free_bomb(i)
            elif g >= 0:
                self._kill_ground(g)
                self._free_bomb(i)
            elif (self.boss_on and x + 3 > self.boss.x and x < self.boss.x + BOSS_W and
                    y + 4 > self.boss.y):
                self._hit_boss(y, y + 4, bomb=True)
                self._boom(x + 1, y + 2)
                self._free_bomb(i)
            elif x >= SW or y + 3 >= self.floor_y(x + 1):
                # the blast also takes out anything right next to it
                g = self._ground_hit(x - 5, y - 4, x + 8, y + 8, True)
                if g >= 0:
                    self._kill_ground(g)
                else:
                    self._boom(x + 1, y + 1)
                self._free_bomb(i)
            elif y < self.ceil_y(x + 1):
                self._free_bomb(i)
            else:
                s = self.b_spr[i]
                s.x = x
                s.y = y

    # --- ship ------------------------------------------------------------------------
    def _place_ship(self):
        self.ship.x = int(self.px)
        self.ship.y = int(self.py)

    def _move_ship(self, dt):
        inp = self.input
        x = self.px + inp.x * SHIP_SPEED * dt
        y = self.py + inp.y * SHIP_SPEED * dt
        self.px = max(2.0, min(x, 104.0))
        self.py = max(float(TOP), min(y, float(BOT - SHIP_H)))
        self._place_ship()

    def _clearance(self):
        """(highest allowed y, lowest allowed y) for the ship where it is."""
        x = int(self.px)
        top = TOP
        low = BOT
        # sample the hull; nose and tail corners are forgiven a pixel
        for dx in (1, 4, 7, 10):
            top = max(top, self.ceil_y(x + dx))
            low = min(low, self.floor_y(x + dx))
        return top - 1, low - SHIP_H + 1

    def _check_ship(self):
        self._check_rescue()
        top, low = self._clearance()
        y = int(self.py)
        if self.invuln > 0:
            # shielded after a respawn: slide along the rock instead
            if y < top or y > low:
                self.py = float(max(top, min(y, low)))
                self._place_ship()
            return
        if y < top or y > low:
            self._die("CRASH!")
            return
        x = int(self.px)
        x0, y0, x1, y1 = x + 1, y + 1, x + SHIP_W - 1, y + SHIP_H - 1
        u = self._saucer_hit(x0, y0, x1, y1)
        if u >= 0:
            self._kill_saucer(u)
            self._die("RAMMED!")
            return
        g = self._ground_hit(x0, y0, x1, y1)
        if g >= 0:
            self._boom(self.g_x[g] + 4, int(self.g_y[g]) + 4)
            self._free_ground(g)
            self._die("HIT!")
            return
        for i in range(MAX_ESHOTS):
            if self.e_on[i]:
                ex = int(self.e_x[i])
                ey = int(self.e_y[i])
                if x1 > ex and x0 < ex + 3 and y1 > ey and y0 < ey + 3:
                    self._free_eshot(i)
                    self._die("HIT!")
                    return
        if self.boss_on and x1 > self.boss.x + 2 and self._boss_box(y0, y1):
            self._die("CRASH!")

    def _die(self, why):
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self._boom(int(self.px) + 6, int(self.py) + 3)
        self.ship.hidden = True
        self.state = "dying"
        self.timer = 0.0
        self.banner_t = 0.0
        self.banner.set(why, "%d LEFT" % self.lives if self.lives else "", cy=30)
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner)

    def _respawn(self):
        for i in range(MAX_ESHOTS):
            self._free_eshot(i)
        for i in range(MAX_SAUCERS):
            self._free_saucer(i)
        for i in range(MAX_LASERS):
            self._free_laser(i)
        for i in range(MAX_BOMBS):
            self._free_bomb(i)
        for i in range(MAX_GROUND):
            if self.g_kind[i] in (SILO, FLYING, GUN) and self.g_x[i] < 100:
                self._free_ground(i)
        self.fuel = max(self.fuel, 70.0)
        self.px = 24.0
        top, low = self._clearance()
        self.py = float((top + low) // 2)
        self._place_ship()
        self.ship.hidden = False
        self.invuln = 2.0
        self.saucer_t = 4.0
        self.banner.set("")
        self.state = "play"

    def _next_loop(self):
        self.loop += 1
        self.boss_on = False
        self.boss.hidden = True
        self._start_stage(CAVERN)
        self.state = "play"

    # --- fuel ----------------------------------------------------------------------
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
        rate = FUEL_BURN + 0.3 * self.loop
        if self.boss_on:
            rate *= 0.5
        self.fuel = max(0.0, self.fuel - rate * dt)
        if self.fuel <= 0:
            self._die("OUT OF FUEL")

    # --- main update ------------------------------------------------------------------
    def update(self, dt):
        st = self.state
        inp = self.input
        if st == "play":
            if self.banner_t > 0:
                self.banner_t -= dt
                if self.banner_t <= 0:
                    self.banner.set("")
            if self.invuln > 0:
                self.invuln -= dt
                self.ship.hidden = self.invuln > 0 and int(self.invuln * 10) & 1 == 1
            self._move_ship(dt)
            step = self._scroll(dt)
            self._fire(dt)
            self._update_ground(dt)
            self._update_saucers(dt)
            self._update_eshots(dt)
            self._update_lasers(dt)
            self._update_bombs(dt)
            self._update_booms(dt, step)
            self._update_boss(dt)
            if self.state == "play":
                self._check_ship()
            if self.state == "play":
                self._burn(dt)
            self._draw_fuel()
        elif st == "ready":
            self._move_ship(dt)
            self._check_ready()
            if inp.pressed[A]:
                inp.pressed[A] = False
                self.banner.set("STAGE 1-1", STAGE_NAMES[CAVERN], cy=30)
                self.banner_t = 1.6
                self.state = "play"
        elif st == "dying":
            self.timer += dt
            self._update_booms(dt)
            if self.timer > 1.5:
                if self.lives <= 0:
                    self._game_over()
                else:
                    self._respawn()
        elif st == "clear":
            self.timer += dt
            self._move_ship(dt)
            self._check_ready()
            self._update_booms(dt)
            if self.timer > 2.5:
                self._next_loop()
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8 and (inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]):
                self.quit()

    def _check_ready(self):
        """While waiting, the ship can be flown but never crashes."""
        top, low = self._clearance()
        self.py = max(float(top), min(self.py, float(low)))
        self._place_ship()
