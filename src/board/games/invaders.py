# SQUID SQUADRON - a gloopy-alien shooter (space-invaders style, original art).
# Joystick: move.  A or B: fire (hold to auto-fire).  START: pause.
import random
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet, pad_art

SW, SH = 160, 128
COLS, ROWS = 8, 5
CELL_W, CELL_H = 14, 10
OFF_X, OFF_Y = 3, 1
HUD_BOTTOM = 10
SHIP_Y = 112
SHIP_W = 9
SHIELD_Y = 94
SHIELD_H = 14
GROUND_Y = 120

# --- art -------------------------------------------------------------------
JELLY = (
    ("..#..#..", "...##...", ".######.", "#o####o#", "########", ".#.##.#.", "#......#", ".#....#."),
    ("..#..#..", "...##...", ".######.", "#o####o#", "########", "..#..#..", ".#.##.#.", "#.#..#.#"),
)
BEETLE = (
    ("#......#", ".#.##.#.", ".######.", "##o##o##", "########", "#.####.#", "#.#..#.#", "..#..#.."),
    ("..#..#..", "#.#..#.#", "########", "##o##o##", ".######.", "..####..", ".#....#.", "#......#"),
)
BLOB = (
    ("..####..", ".######.", "##oo.oo#", "########", "########", ".##..##.", "#..##..#", ".#....#."),
    ("..####..", ".######.", "##oo.oo#", "########", "########", "..#..#..", ".##..##.", "##....##"),
)
BOOM = (".#..#..#", "..#..#..", "#..##..#", ".######.", ".######.", "#..##..#", "..#..#..", ".#..#..#")
UFO = ("....####....", "..########..", ".##########.", "##o##o##o##o", "############", "..##....##..")
SHIP = ("....#....", "...###...", "...#o#...", ".#######.", "#########", "##.###.##")
SHIP_BOOM = (
    ("..#..#.#.", ".#.##..#.", "#..###.#.", ".#####.#.", "#########", "#.#.#.#.#"),
    (".#...#...", "..#.#..#.", ".#..#.#..", "..#.#.#.#", "#.#...#..", ".#.#.#.#."),
)
BOMB = (("#.", ".#", "#.", ".#", "#."), (".#", "#.", ".#", "#.", ".#"))
BULLET = (("#", "#", "#", "#"),)

ROW_KIND = (0, 1, 1, 2, 2)           # top row jelly, then beetles, then blobs
KIND_POINTS = (30, 20, 10)
KIND_COLOUR = (gfx.MAGENTA, gfx.ORANGE, 0x70FF70)


class Game(Game):
    ID = "invaders"
    TITLE = "SQUID SQUADRON"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background())
        root.append(gfx.starfield(45, 11))

        # formation: ONE tilegrid holds the whole fleet (cheap to move/animate)
        cols = {"#": 0xFFFFFF, "o": 0x101030}
        frames = [pad_art(("." * 8,) * 8, CELL_W, CELL_H, OFF_X, OFF_Y)]  # tile 0 = blank
        self.kind_tiles = []
        for k, art in enumerate((JELLY, BEETLE, BLOB)):
            self.kind_tiles.append(len(frames))
            for fr in art:
                frames.append(pad_art(fr, CELL_W, CELL_H, OFF_X, OFF_Y))
        self.boom_tile = len(frames)
        frames.append(pad_art(BOOM, CELL_W, CELL_H, OFF_X, OFF_Y))
        # three colour variants: build one sheet per kind so each can have its own colour
        self.fleet_sheets = []
        for k in range(3):
            fr = [frames[0]]
            art = (JELLY, BEETLE, BLOB)[k]
            fr += [pad_art(a, CELL_W, CELL_H, OFF_X, OFF_Y) for a in art]
            fr.append(frames[self.boom_tile])
            self.fleet_sheets.append(SpriteSheet(fr, {"#": KIND_COLOUR[k], "o": 0x101030}))
        # one tilegrid per row (so each row can have its own colour, still only 5 objects)
        self.fleet = displayio.Group(x=0, y=0)
        self.row_grids = []
        for r in range(ROWS):
            tg = self.fleet_sheets[ROW_KIND[r]].sprite(0, 0, r * CELL_H, cols=COLS, rows=1)
            self.fleet.append(tg)
            self.row_grids.append(tg)
        root.append(self.fleet)

        # shields (pixel-level, destructible)
        self.sh_bm = displayio.Bitmap(SW, SHIELD_H, 2)
        sp = displayio.Palette(2)
        sp.make_transparent(0)
        sp[1] = 0x30C030
        self.shields = displayio.TileGrid(self.sh_bm, pixel_shader=sp, x=0, y=SHIELD_Y)
        root.append(self.shields)

        # ground line
        gp = displayio.Palette(2)
        gp.make_transparent(0)
        gp[1] = 0x207020
        gbm = displayio.Bitmap(SW, 1, 2)
        for x in range(SW):
            gbm[x, 0] = 1
        root.append(displayio.TileGrid(gbm, pixel_shader=gp, x=0, y=GROUND_Y))

        # player, bullet, bombs, ufo
        ship_cols = {"#": gfx.CYAN, "o": gfx.WHITE}
        self.ship_sheet = SpriteSheet([SHIP], ship_cols)
        self.ship_boom_sheet = SpriteSheet(SHIP_BOOM, {"#": gfx.ORANGE})
        self.ship = self.ship_sheet.sprite(0, 76, SHIP_Y)
        self.ship_boom = self.ship_boom_sheet.sprite(0, 76, SHIP_Y)
        self.ship_boom.hidden = True
        root.append(self.ship)
        root.append(self.ship_boom)
        self.bullet = SpriteSheet(BULLET, {"#": gfx.WHITE}).sprite(0, 0, 0)
        self.bullet.hidden = True
        root.append(self.bullet)
        bomb_sheet = SpriteSheet(BOMB, {"#": gfx.YELLOW})
        self.bombs = []
        for _ in range(4):
            b = bomb_sheet.sprite(0, 0, 0)
            b.hidden = True
            root.append(b)
            self.bombs.append(b)
        self.bomb_y = [0.0] * 4
        self.bullet_y = 0.0
        self.ufo =SpriteSheet([UFO], {"#": gfx.RED, "o": gfx.YELLOW}).sprite(0, 0, 12)
        self.ufo.hidden = True
        root.append(self.ufo)
        self.ufo_text = gfx.Text(0, 12, 3, gfx.RED)
        self.ufo_text.hidden = True
        root.append(self.ufo_text.group)

        self.attach_hud(Hud(root, self.ship_sheet, gfx.WHITE, lives_y=121))
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 121, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.level = 1
        self.extra_given = False
        self.state = "ready"
        self.timer = 0.0
        self._new_wave()
        self._set_lives()
        self._show_banner("WAVE 1", "")
        self.sound.play("start")

    # --- helpers -----------------------------------------------------------
    def _show_banner(self, a, b=""):
        self.banner.color(1, gfx.WHITE)
        self.banner.set(a, b, cy=64)

    def _set_lives(self):
        self.hud.set_lives(self.lives)

    def on_score(self, n):
        if not self.extra_given and self.score >= 1500:
            self.extra_given = True
            if self.lives < 5:
                self.lives += 1
                self._set_lives()
                self.sound.play("bonus")

    def _new_wave(self):
        self.alive = [[True] * COLS for _ in range(ROWS)]
        self.count = COLS * ROWS
        self.total = self.count
        self.form_x = (SW - COLS * CELL_W) // 2
        self.form_y = min(14 + 4 * (self.level - 1), 36)
        self.dir = 1
        self.frame = 0
        self.step_t = 0.0
        self.step_n = 0
        self.booms = []
        self._fleet_place()
        self._draw_fleet()
        for b in self.bombs:
            b.hidden = True
        self.bullet.hidden = True
        self.ufo.hidden = True
        self.bomb_t = 1.5
        self.ufo_t = 12.0 + random.random() * 10
        self.sh_bm.fill(0)
        for i in range(4):
            self._bunker(14 + i * 36)

    def _bunker(self, ox):
        bm = self.sh_bm
        for y in range(SHIELD_H):
            cut = max(0, 4 - y)
            for x in range(22):
                if x < cut or x >= 22 - cut:
                    continue
                if y >= 10 and 6 <= x <= 15:
                    continue
                if y == 9 and 8 <= x <= 13:
                    continue
                bm[ox + x, y] = 1

    def _fleet_place(self):
        self.fleet.x = int(self.form_x)
        self.fleet.y = int(self.form_y)

    def _draw_fleet(self):
        booming = {(r, c) for r, c, _ in self.booms}
        for r in range(ROWS):
            tg = self.row_grids[r]
            base = 1 + self.frame
            for c in range(COLS):
                if (r, c) in booming:
                    tg[c, 0] = 3
                elif self.alive[r][c]:
                    tg[c, 0] = base
                else:
                    tg[c, 0] = 0

    def _col_range(self):
        lo, hi = COLS, -1
        for c in range(COLS):
            for r in range(ROWS):
                if self.alive[r][c]:
                    if c < lo:
                        lo = c
                    if c > hi:
                        hi = c
                    break
        return lo, hi

    def _lowest_row(self):
        for r in range(ROWS - 1, -1, -1):
            if any(self.alive[r]):
                return r
        return -1

    def _step_interval(self):
        ratio = self.count / self.total
        iv = 0.04 + 0.42 * (ratio ** 1.3)
        return iv * max(0.45, 1.0 - 0.07 * (self.level - 1))

    def _erode(self, cx, cy, r):
        bm = self.sh_bm
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                d = dx * dx + dy * dy
                if d <= r * r or (d <= r * r + 2 and random.random() < 0.5):
                    x, y = cx + dx, cy - SHIELD_Y + dy
                    if 0 <= x < SW and 0 <= y < SHIELD_H:
                        bm[x, y] = 0

    def _shield_hit(self, x, y):
        yy = y - SHIELD_Y
        return 0 <= x < SW and 0 <= yy < SHIELD_H and self.sh_bm[x, yy] != 0

    # --- main update -------------------------------------------------------
    def update(self, dt):
        st = self.state
        inp = self.input
        if st == "ready":
            self.timer += dt
            self._move_ship(dt)
            if self.timer > 1.4:
                self._show_banner("")
                self.state = "play"
        elif st == "play":
            self._move_ship(dt)
            self._fire(dt)
            self._update_bullet(dt)
            self._update_fleet(dt)
            self._update_bombs(dt)
            self._update_ufo(dt)
            self._update_booms(dt)
        elif st == "dying":
            self.timer += dt
            self.ship_boom[0] = int(self.timer * 8) % 2
            self._update_booms(dt)
            if self.timer > 1.4:
                self.ship_boom.hidden = True
                if self.lives <= 0:
                    self._game_over()
                else:
                    self.ship.hidden = False
                    self.ship.x = 76
                    self.state = "play"
                    self.invuln = 1.5
        elif st == "clear":
            self.timer += dt
            self._move_ship(dt)
            if self.timer > 1.2:
                self.level += 1
                self._new_wave()
                self.level_text.set("LV %d" % self.level)
                self._show_banner("WAVE %d" % self.level)
                self.state = "ready"
                self.timer = 0.0
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8:
                if inp.pressed[A]:
                    self.quit()
                if inp.pressed[B] or inp.pressed[SELECT]:
                    self.quit()
        if getattr(self, "invuln", 0) > 0:
            self.invuln -= dt
            self.ship.hidden = (int(self.invuln * 10) % 2 == 0) and self.invuln > 0
            if self.invuln <= 0:
                self.ship.hidden = False

    def _move_ship(self, dt):
        inp = self.input
        sp = inp.x * 80.0
        if inp.left and sp > -30:
            sp = -80.0 if sp == 0 else sp
        x = self.ship.x + sp * dt
        if x < 2:
            x = 2
        elif x > SW - SHIP_W - 2:
            x = SW - SHIP_W - 2
        self.ship.x = int(x)

    def _fire(self, dt):
        inp = self.input
        if self.bullet.hidden and (inp.held[A] or inp.held[B]) and not self.ship.hidden:
            self.bullet.x = self.ship.x + 4
            self.bullet.y = SHIP_Y - 4
            self.bullet_y = float(SHIP_Y - 4)  # TileGrid x/y must be int: keep float here
            self.bullet.hidden = False
            self.sound.play("shoot")

    def _update_bullet(self, dt):
        b = self.bullet
        if b.hidden:
            return
        dist = 160.0 * dt
        steps = int(dist / 2) + 1
        each = dist / steps
        for _ in range(steps):
            self.bullet_y -= each
            by = int(self.bullet_y)
            b.y = by
            bx = b.x
            if by < HUD_BOTTOM:
                b.hidden = True
                return
            if self._shield_hit(bx, by):
                self._erode(bx, by, 2)
                b.hidden = True
                return
            # ufo
            u = self.ufo
            if not u.hidden and u.x <= bx < u.x + 12 and u.y <= by < u.y + 6:
                self._kill_ufo()
                b.hidden = True
                return
            # bombs
            for bb in self.bombs:
                if not bb.hidden and bb.x - 1 <= bx <= bb.x + 2 and bb.y - 2 <= by <= bb.y + 5:
                    bb.hidden = True
                    b.hidden = True
                    return
            # fleet
            c = (bx - self.fleet.x) // CELL_W
            r = (by - self.fleet.y) // CELL_H
            if 0 <= c < COLS and 0 <= r < ROWS and self.alive[r][c]:
                lx = (bx - self.fleet.x) % CELL_W
                ly = (by - self.fleet.y) % CELL_H
                if OFF_X <= lx < OFF_X + 8 and OFF_Y <= ly < OFF_Y + 8:
                    self._kill_alien(r, c)
                    b.hidden = True
                    return

    def _kill_alien(self, r, c):
        self.alive[r][c] = False
        self.count -= 1
        self.booms.append((r, c, 0.18))
        self.add_score(KIND_POINTS[ROW_KIND[r]])
        self.sound.play("hit")
        self.lights.flash((0, 255, 80), 0.12)
        self._draw_fleet()
        if self.count == 0:
            self.state = "clear"
            self.timer = 0.0
            for bb in self.bombs:
                bb.hidden = True

    def _update_booms(self, dt):
        if not self.booms:
            return
        keep = [(r, c, t - dt) for r, c, t in self.booms if t - dt > 0]
        if len(keep) != len(self.booms):
            self.booms = keep
            self._draw_fleet()
        else:
            self.booms = keep

    def _update_fleet(self, dt):
        self.step_t += dt
        iv = self._step_interval()
        if self.step_t < iv:
            return
        self.step_t = 0.0
        lo, hi = self._col_range()
        if lo > hi:
            return
        left = self.form_x + lo * CELL_W + OFF_X
        right = self.form_x + hi * CELL_W + OFF_X + 7
        nx = self.form_x + 2 * self.dir
        if (self.dir > 0 and right + 2 > SW - 2) or (self.dir < 0 and left - 2 < 2):
            self.dir = -self.dir
            self.form_y += 5
        else:
            self.form_x = nx
        self.frame ^= 1
        self.step_n += 1
        self._fleet_place()
        self._draw_fleet()
        self.sound.play("step%d" % (self.step_n & 3))
        # reached the shields / the player?
        lr = self._lowest_row()
        bottom = self.form_y + lr * CELL_H + OFF_Y + 8
        if bottom >= SHIELD_Y:
            self.sh_bm.fill(0)
        if bottom >= SHIP_Y:
            self.lives = 0
            self._hit_player()

    def _update_bombs(self, dt):
        self.bomb_t -= dt
        free = -1
        active = 0
        for i, b in enumerate(self.bombs):
            if b.hidden:
                if free < 0:
                    free = i
            else:
                active += 1
        maxb = min(4, 2 + self.level // 2)
        if self.bomb_t <= 0 and free >= 0 and active < maxb and self.count > 0:
            self.bomb_t = max(0.35, 1.1 - 0.08 * self.level) * (0.6 + random.random() * 0.8)
            # sometimes aim at the player's column
            pc = (self.ship.x + 4 - self.fleet.x) // CELL_W
            cols = [c for c in range(COLS) if any(self.alive[r][c] for r in range(ROWS))]
            if 0 <= pc < COLS and pc in cols and random.random() < 0.35:
                c = pc
            else:
                c = random.choice(cols)
            r = max(rr for rr in range(ROWS) if self.alive[rr][c])
            fb = self.bombs[free]
            fb.x = self.fleet.x + c * CELL_W + OFF_X + 3
            fb.y = self.fleet.y + r * CELL_H + OFF_Y + 8
            self.bomb_y[free] = float(fb.y)
            fb.hidden = False
        speed = 55.0 + 6 * self.level
        for i, b in enumerate(self.bombs):
            if b.hidden:
                continue
            self.bomb_y[i] += speed * dt
            iy = int(self.bomb_y[i])
            b.y = iy
            b[0] = (iy // 3) % 2
            bx, by = int(b.x), iy + 4
            if by >= GROUND_Y:
                b.hidden = True
                continue
            if self._shield_hit(bx, by) or self._shield_hit(bx + 1, by):
                self._erode(bx, by, 3)
                b.hidden = True
                continue
            if (self.state == "play" and getattr(self, "invuln", 0) <= 0 and
                    SHIP_Y <= by <= SHIP_Y + 6 and self.ship.x <= bx < self.ship.x + SHIP_W):
                b.hidden = True
                self._hit_player()

    def _update_ufo(self, dt):
        u = self.ufo
        if u.hidden:
            self.ufo_t -= dt
            if self.ufo_t <= 0 and self.count > 8:
                self.ufo_dir = 1 if random.random() < 0.5 else -1
                u.x = -12 if self.ufo_dir > 0 else SW
                u.hidden = False
                self.ufo_t = 15.0 + random.random() * 12
                self.ufo_snd = 0.0
        else:
            u.x = int(u.x + self.ufo_dir * 38 * dt)
            self.ufo_snd -= dt
            if self.ufo_snd <= 0:
                self.sound.play("ufo")
                self.ufo_snd = 0.35
            if u.x < -13 or u.x > SW:
                u.hidden = True
        if not self.ufo_text.hidden:
            self.ufo_text_t -= dt
            if self.ufo_text_t <= 0:
                self.ufo_text.hidden = True

    def _kill_ufo(self):
        pts = random.choice((50, 100, 150, 300))
        self.add_score(pts)
        self.ufo_text.set(str(pts))
        self.ufo_text.move(self.ufo.x, 12)
        self.ufo_text.hidden = False
        self.ufo_text_t = 1.0
        self.ufo.hidden = True
        self.sound.play("bonus")
        self.lights.flash((255, 220, 0), 0.3)

    def _hit_player(self):
        if self.lives > 0:
            self.lives -= 1
        self._set_lives()
        self.ship.hidden = True
        self.ship_boom.x = self.ship.x
        self.ship_boom.hidden = False
        self.bullet.hidden = True
        for b in self.bombs:
            b.hidden = True
        self.state = "dying"
        self.timer = 0.0
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner)
