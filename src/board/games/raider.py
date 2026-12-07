# CANYON RAIDER - fly the caverns, bomb the fuel dumps, wreck the base
# (side-scrolling shooter, original art).
# Joystick: fly.  A: laser (hold for rapid fire).  B: bomb.  START: pause.
# Shoot or bomb the fuel tanks to refill; running dry costs a ship.
import math
import random
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

SW = 160
TOP, BOT = 9, 119          # playfield between the black HUD strips
CW = 8                     # terrain column width (and tile size)
COLS = SW // CW + 1        # one spare column for smooth scrolling
STEP = 4                   # terrain height unit in pixels
UNITS = 16                 # tallest floor / ceiling, in units
ROWS = UNITS * STEP // CW  # tile rows in the floor and in the ceiling
TH = ROWS * CW

# Terrain tiles (8x8). A surface tile is described by how far the solid part
# reaches into the cell at its left and right edges. (8, 12) and (12, 8) are
# full cells that carry the bottom of the edge line from the slope above.
SURFACES = ((4, 4), (8, 8), (0, 4), (4, 8), (4, 0), (8, 4), (8, 12), (12, 8))
T_EMPTY, T_FILL = 0, 1
T_FLOOR = 2                         # floor surfaces
T_CEIL = T_FLOOR + len(SURFACES)    # ceiling surfaces
T_ROOF = T_CEIL + len(SURFACES)     # city roof: 4 px high, then 8 px high
T_WINDOWS = T_ROOF + 2              # city wall: lit, then dark
TILES = T_WINDOWS + 2

CAVERN, CITY, MAZE, BASE = 0, 1, 2, 3
STAGE_NAMES = ("THE CAVERNS", "NEON CITY", "TUNNEL MAZE", "THE BASE")
STAGE_COLS = (90, 90, 90, 24)           # columns before the next stage
MAX_SUM = (13, 14, 17, 6)               # floor + ceiling units (sets the gap)
# rock fill, surface edge (also the lit windows), speckle
STAGE_COLOURS = (
    (0x6A3818, 0xE09040, 0x48220C),
    (0x283878, 0xFFE070, 0x182450),
    (0x1C5830, 0x60E080, 0x0C3418),
    (0x582060, 0xE060F0, 0x381040),
)

SHIP_W, SHIP_H = 12, 7
SHIP_SPEED = 72.0
SCROLL_SPEED = 34.0
LASER_SPEED = 220.0
FUEL_MAX = 100.0
FUEL_BURN = 2.8            # units per second
FUEL_TANK = 18.0
EXTRA_LIFE = 10000
FUEL_BAR_W = 46

# ground object kinds (EMPTY slots are free)
EMPTY, FUEL, SILO, GUN, FLYING = 0, 1, 2, 3, 4
POINTS = (0, 150, 100, 200, 150)

MAX_GROUND = 8
MAX_LASERS = 3
MAX_BOMBS = 2
MAX_SAUCERS = 3
MAX_ESHOTS = 4
MAX_BOOMS = 4

BOSS_W, BOSS_H = 28, 44
BOSS_STOP = 126            # scrolling stops when the base reaches this x
BOSS_CORE_Y = 14           # core offset and size inside the base art
BOSS_CORE_H = 12

SHIP_ART = (
    (
        "rr..........",
        ".ww.........",
        ".wwwwccc....",
        "owwwwwwwwwr.",
        ".wwwwwwwwwww",
        "..ggggggg...",
        "...g...g....",
    ),
)
SHIP_COL = {"w": 0xE8E8F0, "c": gfx.CYAN, "r": gfx.RED, "g": 0x8080A0, "o": gfx.ORANGE}

# frames: 0 blank, 1 fuel tank, 2 missile on its pad, 3 gun, 4 missile in flight
GROUND_ART = (
    ("........",) * 8,
    (".yyyyyy.", "yyyyyyyy", "ykkkyyyy", "ykyyyyyy", "ykkyyyyy", "ykyyyyyy", "ykyyyyyy",
     "yyyyyyyy"),
    ("...ww...", "...rr...", "...ww...", "...ww...", "..rwwr..", "..r..r..", ".gggggg.",
     "gggggggg"),
    ("m.......", ".mm.....", "..mm....", "...mmm..", "..gmmmg.", ".gggggg.", "gggggggg",
     "gggggggg"),
    ("...ww...", "...rr...", "...ww...", "...ww...", "..rwwr..", "..r..r..", "...oo...",
     "...yy..."),
)
GROUND_COL = {"y": gfx.YELLOW, "k": 0x201000, "w": gfx.WHITE, "r": gfx.RED, "g": 0xA0A0B0,
              "m": gfx.MAGENTA, "o": gfx.ORANGE}

SAUCER_ART = (
    ("...cccc...", "..cwccwc..", ".mmmmmmmm.", "mymmymmymm", ".mmmmmmmm.", "..g....g.."),
    ("...cccc...", "..cwccwc..", ".mmmmmmmm.", "mmymmymmym", ".mmmmmmmm.", "..g....g.."),
)
SAUCER_COL = {"c": gfx.CYAN, "w": gfx.WHITE, "m": gfx.MAGENTA, "y": gfx.YELLOW, "g": 0x8080A0}

BOOM_ART = (
    (".........", ".........", "...y.y...", "..yoooy..", "...owo...", "..yoooy..", "...y.y...",
     ".........", "........."),
    ("y...o...y", ".o.....o.", "..y.o.y..", "...y.y...", "o.o...o.o", "...y.y...",
     "..y.o.y..", ".o.....o.", "y...o...y"),
    ("o.......o", ".........", "..r...r..", ".........", "r.......r", ".........",
     "..r...r..", ".........", "o.......o"),
)
BOOM_COL = {"y": gfx.YELLOW, "o": gfx.ORANGE, "w": gfx.WHITE, "r": gfx.RED}


def _terrain_bitmap():
    """The terrain tiles side by side. Colours: 1 fill, 2 edge, 3 speckle.
    Kept tiny on purpose: one big bitmap does not fit in the board's memory."""
    bm = displayio.Bitmap(CW * TILES, CW, 4)
    speckle = ((1, 2), (5, 6), (6, 1))
    for x in range(CW):
        for y in range(CW):
            bm[T_FILL * CW + x, y] = 3 if (x, y) in speckle else 1
    for k, (left, right) in enumerate(SURFACES):
        d = (right - left) // 4
        for x in range(CW):
            tall = left + (d * (x + 1)) // 2
            for n in range(max(0, tall - CW), tall):   # n = depth in the rock
                c = 2 if n < 2 else (3 if (x, n) in speckle else 1)
                bm[(T_FLOOR + k) * CW + x, CW - tall + n] = c
                bm[(T_CEIL + k) * CW + x, tall - 1 - n] = c
    for x in range(CW):
        for y in range(CW):
            wall = 3 if x == 0 else 1          # dark joint between blocks
            win = x in (2, 5) and 2 <= y <= 4
            for k in range(2):
                bm[(T_WINDOWS + k) * CW + x, y] = (2 if k == 0 else 3) if win else wall
                tall = 4 if k == 0 else 8
                n = y - (CW - tall)
                if n >= 0:
                    bm[(T_ROOF + k) * CW + x, y] = 2 if n == 0 else wall
    return bm


def _rock_tile(left, right, surface_base):
    """Tile for a cell the rock reaches `left` / `right` pixels into."""
    top = max(left, right)
    if top <= 0:
        return T_EMPTY
    if top > CW and (left, right) not in SURFACES:
        return T_FILL
    return surface_base + SURFACES.index((left, right))


def _boss_art():
    """The enemy base: an armoured tower with a core on its left face."""
    rows = []
    for y in range(BOSS_H):
        row = []
        inset = max(0, 10 - y) if y < 10 else 0
        for x in range(BOSS_W):
            c = "."
            if inset <= x < BOSS_W - inset:
                c = "g"
                if y % 11 == 10 or x in (inset, BOSS_W - 1 - inset):
                    c = "d"
                elif x > 14 and x % 5 == 2 and y % 6 == 3:
                    c = "y"
            if BOSS_CORE_Y <= y < BOSS_CORE_Y + BOSS_CORE_H and x < 11:
                edge = y in (BOSS_CORE_Y, BOSS_CORE_Y + BOSS_CORE_H - 1) or x >= 9
                c = "d" if edge else "r"
                if not edge and 2 <= x < 7 and BOSS_CORE_Y + 4 <= y < BOSS_CORE_Y + 8:
                    c = "w"
            row.append(c)
        rows.append("".join(row))
    return rows


BOSS_COL = {"g": 0x9090A8, "d": 0x404058, "y": gfx.YELLOW, "r": gfx.RED, "w": gfx.WHITE}


class Game(Game):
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
        bm = _terrain_bitmap()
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

        self.boss = SpriteSheet([_boss_art()], BOSS_COL).sprite(0, SW, BOT - 3 * STEP - BOSS_H)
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

    # --- terrain ---------------------------------------------------------------
    def _start_stage(self, stage, announce=True):
        self.stage = stage
        self.stage_cols = STAGE_COLS[stage]
        self.since_fuel = 0
        self.since_obj = 0
        self.city_left = 0
        c = STAGE_COLOURS[stage]
        for i in range(3):
            self.rock[i + 1] = c[i]
        self.stage_text.set("%d-%d" % (self.loop + 1, stage + 1))
        if announce:
            self.banner.set("STAGE %d-%d" % (self.loop + 1, stage + 1), STAGE_NAMES[stage], cy=30)
            self.banner_t = 1.6

    def _set_tile(self, k, i, tile):
        if self.rows[k][i] != tile:
            self.rows[k][i] = tile
            self.strips[k][i] = tile

    def _set_column(self, i, fh, fd, ch, cd, city=False):
        self.fh[i], self.fd[i], self.ch[i], self.cd[i] = fh, fd, ch, cd
        fl, fr = fh * STEP, (fh + fd) * STEP
        cl, cr = ch * STEP, (ch + cd) * STEP
        for r in range(ROWS):
            deep = r * CW                    # ceiling: pixels above this cell
            self._set_tile(r, i, _rock_tile(cl - deep, cr - deep, T_CEIL))
            low = (ROWS - 1 - r) * CW        # floor: pixels below this cell
            if not city:
                tile = _rock_tile(fl - low, fr - low, T_FLOOR)
            elif fl <= low:
                tile = T_EMPTY
            elif fl <= low + CW:
                tile = T_ROOF + (fl - low) // 4 - 1
            else:
                tile = T_WINDOWS + (0 if (i * 7 + r * 5 + fh) % 3 else 1)
            self._set_tile(ROWS + r, i, tile)

    def _sort_strips(self):
        """Decide which strips are hidden, still or moving."""
        for k in range(ROWS * 2):
            row = self.rows[k]
            low, high = min(row), max(row)
            self.strips[k].hidden = high == T_EMPTY
            self.moving[k] = high != T_EMPTY and not (low == T_FILL and high == T_FILL)

    def _next_column(self):
        """Scroll the column data left one place and generate the new column."""
        fh, fd, ch, cd = self.fh, self.fd, self.ch, self.cd
        for i in range(COLS - 1):
            j = i + 1
            fh[i], fd[i], ch[i], cd[i] = fh[j], fd[j], ch[j], cd[j]
        for k in range(ROWS * 2):
            row = self.rows[k]
            tg = self.strips[k]
            for i in range(COLS - 1):
                v = row[i + 1]
                if row[i] != v:
                    row[i] = v
                    tg[i] = v

        if not self.boss_on:
            self.stage_cols -= 1
            if self.stage_cols <= 0:
                if self.stage == BASE:
                    self._spawn_boss()
                else:
                    self._start_stage(self.stage + 1)
        stage = self.stage
        kind = self._choose_object()
        last = COLS - 1
        prev_f = fh[last - 1] + fd[last - 1]
        prev_c = ch[last - 1] + cd[last - 1]
        limit = MAX_SUM[stage]

        if stage == CITY:
            if self.city_left <= 0:
                self.city_left = random.randint(2, 4)
                self.city_h = random.randint(2, 10)
            self.city_left -= 1
            nc = max(0, min(2, prev_c + random.choice((-1, 0, 0, 1))))
            if prev_c > 2:
                nc = prev_c - 1
            nf = min(self.city_h, limit - max(prev_c, nc))
            self._set_column(last, nf, 0, prev_c, nc - prev_c, city=True)
        else:
            if self.boss_on or stage == BASE:
                nf = prev_f + _toward(prev_f, 3)
                nc = prev_c + _toward(prev_c, 1)
            elif stage == MAZE:
                self.target_n -= 1
                if self.target_n <= 0:
                    self.target_n = random.randint(5, 10)
                    self.target_f = random.randint(5, 12)
                nf = prev_f + _toward(prev_f, self.target_f)
                nc = prev_c + _toward(prev_c, limit - nf)
            else:
                self.target_n -= 1
                if self.target_n <= 0:
                    self.target_n = random.randint(3, 7)
                    self.target_f = random.randint(2, 8)
                    self.target_c = random.randint(1, 5)
                # jagged: mostly head for the target, sometimes wobble
                nf = prev_f + (_toward(prev_f, self.target_f) or random.choice((-1, 1)))
                nc = prev_c + (_toward(prev_c, self.target_c) or random.choice((-1, 1)))
            nf = max(1, min(UNITS - 1, nf))
            nc = max(0, min(UNITS - 1, nc))
            if kind:
                nf = prev_f          # objects stand on level ground
            # keep the gap open, still moving at most one unit per column
            if nf + nc > limit:
                nc = max(0, prev_c - 1)
            if nf + nc > limit and not kind:
                nf = max(1, prev_f - 1)
            self._set_column(last, prev_f, nf - prev_f, prev_c, nc - prev_c)

        if kind:
            self._add_ground(kind, last * CW - self.off, BOT - self.fh[last] * STEP - 8)

    def _choose_object(self):
        """What (if anything) should stand on the column being generated."""
        if self.boss_on or self.stage == BASE:
            return EMPTY
        self.since_fuel += 1
        self.since_obj += 1
        if self.since_fuel >= 13:
            kind = FUEL
        elif self.since_obj < 3 or random.random() > 0.22 + 0.04 * self.loop:
            return EMPTY
        else:
            r = random.random()
            if self.stage == MAZE:
                kind = GUN if r < 0.35 else (FUEL if r < 0.75 else SILO)
            else:
                kind = SILO if r < 0.55 else (GUN if r < 0.8 else FUEL)
        self.since_obj = 0
        if kind == FUEL:
            self.since_fuel = 0
        return kind

    def floor_y(self, x):
        """Screen y of the floor surface under screen pixel x."""
        p = x + self.off
        i = min(COLS - 1, max(0, p // CW))
        return BOT - (self.fh[i] * STEP + (self.fd[i] * (p % CW + 1)) // 2)

    def ceil_y(self, x):
        """Screen y of the first open pixel below the ceiling at screen x."""
        p = x + self.off
        i = min(COLS - 1, max(0, p // CW))
        return TOP + self.ch[i] * STEP + (self.cd[i] * (p % CW + 1)) // 2

    def _scroll(self, dt):
        if self.boss_on and self.boss.x <= BOSS_STOP:
            return 0
        speed = min(SCROLL_SPEED + 7.0 * self.loop, 62.0)
        self.scroll_acc += speed * dt
        step = int(self.scroll_acc)
        if not step:
            return 0
        self.scroll_acc -= step
        if self.boss_on:
            step = min(step, self.boss.x - BOSS_STOP)
            self.boss.x -= step
        for i in range(MAX_GROUND):
            if self.g_kind[i]:
                self.g_x[i] -= step
                if self.g_x[i] <= -8:
                    self._free_ground(i)
                else:
                    self.g_spr[i].x = self.g_x[i]
        self.off += step
        if self.off >= CW:
            while self.off >= CW:
                self.off -= CW
                self._next_column()
            self._sort_strips()
        x = -self.off
        for k in range(ROWS * 2):
            if self.moving[k]:
                self.strips[k].x = x
        return step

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
        self.g_kind[i] = EMPTY
        self.g_spr[i].hidden = True

    def _kill_ground(self, i):
        kind = self.g_kind[i]
        self._boom(self.g_x[i] + 4, int(self.g_y[i]) + 4)
        self._free_ground(i)
        self.add_score(POINTS[kind])
        if kind == FUEL:
            self.fuel = min(FUEL_MAX, self.fuel + FUEL_TANK)
            self.sound.play("bonus")
            self.lights.flash((255, 200, 0), 0.25)
        else:
            self.sound.play("hit")

    def _ground_hit(self, x0, y0, x1, y1):
        """Index of the ground object overlapping the box, or -1."""
        for i in range(MAX_GROUND):
            if self.g_kind[i]:
                gx = self.g_x[i]
                gy = int(self.g_y[i])
                if x1 > gx and x0 < gx + 8 and y1 > gy and y0 < gy + 8:
                    return i
        return -1

    def _update_ground(self, dt):
        px = int(self.px)
        for i in range(MAX_GROUND):
            kind = self.g_kind[i]
            if not kind:
                continue
            x = self.g_x[i]
            if kind == SILO:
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
            g = self._ground_hit(x0, y - 1, x1, y + 2)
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
            g = self._ground_hit(x - 1, y, x + 4, y + 5)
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
                g = self._ground_hit(x - 5, y - 4, x + 8, y + 8)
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


def _toward(value, target):
    if value < target:
        return 1
    return -1 if value > target else 0
