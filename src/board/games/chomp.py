# CHOMP MAZE - gobble every dot while four ghouls haunt the maze (original art).
# Joystick: steer (tap a direction early and the turn is queued for the next corner).
# START: pause.  Big pellets turn the ghouls blue so you can gobble them.
# Mazes are plain text below: add a new tuple to MAZES and it joins the rotation.
import random
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

# Each maze is 18 rows of the LEFT HALF (13 chars); the right half is mirrored.
#   # wall   . dot   o big pellet   (space) empty path   - ghost door
#   G ghost house floor   P player start (centre column only)
# Rules: 25 columns by 18 rows; keep the ghost house (G and -) in the centre
# column with the door at row 7 and P two rows below the house; a row whose
# first character is a space becomes a wrap-around tunnel.
MAZES = (
    (
        "#############",
        "#o....#......",
        "#.###.#.####.",
        "#............",
        "#.###.#.#.###",
        "#.....#.#.###",
        "#####.#.#....",
        "#####.#.#.##-",
        "     .#.#.#GG",
        "#####.#.#.###",
        "#.....#.#...P",
        "#.###.#.#.###",
        "#.###.....###",
        "#.###.#.#.###",
        "#.....#......",
        "#.###.#.###.#",
        "#o...........",
        "#############",
    ),
    (
        "#############",
        "#o.....#.....",
        "#.####.#.###.",
        "#............",
        "#.##.#.#.###.",
        "#............",
        "#####.#.#....",
        "#####.#.#.##-",
        "     .#.#.#GG",
        "#####.#.#.###",
        "#.....#.#...P",
        "#.###.#.#.###",
        "#.....#.....#",
        "#.###.#.###.#",
        "#.#.........#",
        "#.#.###.#.###",
        "#o...........",
        "#############",
    ),
)

T = 6                    # tile size in pixels
COLS = 25
ROWS = 18
OX = 5                   # maze offset on screen
OY = 9
SW = 160

# directions: 0 up, 1 left, 2 down, 3 right
DX = (0, -1, 0, 1)
DY = (-1, 0, 1, 0)

# tile indices in the tile sheet
T_EMPTY = 16
T_DOT = 17
T_PELLET = 18
T_DOOR = 19

# ghost states
G_HOUSE = 0
G_LEAVE = 1
G_NORMAL = 2
G_EATEN = 3
G_ENTER = 4

PLAYER_SPEED = 50.0
EXTRA_LIFE = 10000

# Mode timings (seconds): scatter, chase, scatter, chase, ...
SCHEDULE = (7, 20, 7, 20, 5, 20, 5, 9999)

PAC_ART = (
    (".yyyy.", "yyyyy.", "yyyy..", "yyyy..", "yyyyy.", ".yyyy."),   # right
    (".y..y.", "yy..yy", "yyyyyy", "yyyyyy", "yyyyyy", ".yyyy."),   # up
    (".yyyy.", ".yyyyy", "..yyyy", "..yyyy", ".yyyyy", ".yyyy."),   # left
    (".yyyy.", "yyyyyy", "yyyyyy", "yyyyyy", "yy..yy", ".y..y."),   # down
    (".yyyy.", "yyyyyy", "yyyyyy", "yyyyyy", "yyyyyy", ".yyyy."),   # closed
)
FRAME_OF_DIR = (1, 2, 3, 0)   # dir (up, left, down, right) -> frame

GHOST_ART = (
    (".bbbb.", "bbbbbb", "bwebwe", "bbbbbb", "bbbbbb", "b.bb.b"),
    (".bbbb.", "bbbbbb", "bwebwe", "bbbbbb", "bbbbbb", "bb..bb"),
    (".ffff.", "ffffff", "fwffwf", "ffffff", "fwfwfw", "f.ff.f"),
    (".FFFF.", "FFFFFF", "FfFFfF", "FFFFFF", "FfFfFf", "F.FF.F"),
    ("......", "......", ".ww.ww", ".we.we", "......", "......"),
)

FRUIT_ART = (
    ("...g..", "..g.g.", ".g...g", "rr..rr", "rr..rr", ".r..r."),
    (".gg...", ".oooo.", "oooooo", "oooooo", "oooooo", ".oooo."),
    ("...g..", ".rrrr.", "rrrrrr", "rrrrrr", "rrrrrr", ".rrrr."),
    ("..yy..", ".yyyy.", ".yyyy.", "yyyyyy", "yyyyyy", "..yy.."),
)
FRUIT_POINTS = (100, 300, 500, 700)

GHOST_COLOURS = (gfx.RED, gfx.MAGENTA, gfx.CYAN, gfx.ORANGE)
# release delay (seconds) for each ghost; the red ghoul starts outside
RELEASE = (0.0, 1.5, 5.0, 8.0)


def _build_tiles():
    """Wall autotiles (0-15: bit1 N, 2 E, 4 S, 8 W), empty, dot, pellet, door."""
    bm = displayio.Bitmap(T * 20, T, 5)
    for m in range(16):
        x0 = m * T
        for y in range(2, 4):
            for x in range(2, 4):
                bm[x0 + x, y] = 1
        if m & 1:
            for y in range(0, 2):
                bm[x0 + 2, y] = 1
                bm[x0 + 3, y] = 1
        if m & 4:
            for y in range(4, 6):
                bm[x0 + 2, y] = 1
                bm[x0 + 3, y] = 1
        if m & 8:
            for x in range(0, 2):
                bm[x0 + x, 2] = 1
                bm[x0 + x, 3] = 1
        if m & 2:
            for x in range(4, 6):
                bm[x0 + x, 2] = 1
                bm[x0 + x, 3] = 1
    x0 = T_DOT * T
    for y in range(2, 4):
        for x in range(2, 4):
            bm[x0 + x, y] = 2
    x0 = T_PELLET * T
    for y in range(1, 5):
        for x in range(1, 5):
            bm[x0 + x, y] = 3
    x0 = T_DOOR * T
    for x in range(0, 6):
        bm[x0 + x, 2] = 4
        bm[x0 + x, 3] = 4
    pal = displayio.Palette(5)
    pal[0] = gfx.BLACK
    pal[1] = 0x2840FF
    pal[2] = 0xFFD8B0
    pal[3] = gfx.WHITE
    pal[4] = 0xFF80C0
    return bm, pal


class Game(Game):
    ID = "chomp"
    TITLE = "CHOMP MAZE"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background(gfx.BLACK))
        bm, self.pal = _build_tiles()
        self.grid = displayio.TileGrid(bm, pixel_shader=self.pal, width=COLS, height=ROWS,
                                       tile_width=T, tile_height=T, x=OX, y=OY)
        root.append(self.grid)
        self.wall = bytearray(COLS * ROWS)    # 0 free, 1 wall, 2 door
        self.dots = bytearray(COLS * ROWS)    # 0 none, 1 dot, 2 pellet
        self.dots_left = 0
        self.dots_total = 1

        # fruit
        fs = SpriteSheet(FRUIT_ART, {"g": gfx.GREEN, "r": gfx.RED, "o": gfx.ORANGE,
                                     "y": gfx.YELLOW})
        self.fruit = fs.sprite(0, 0, 0)
        self.fruit.hidden = True
        root.append(self.fruit)
        self.fruit_t = 0.0
        self.fruit_n = 0

        # ghosts
        self.gs = []
        self.gsp = []
        for i in range(4):
            sh = SpriteSheet(GHOST_ART, {"b": GHOST_COLOURS[i], "w": gfx.WHITE,
                                         "e": 0x2040FF, "f": 0x2030D0, "F": gfx.WHITE})
            sp = sh.sprite(0, 0, 0)
            root.append(sp)
            self.gsp.append(sp)
        self.g_c = [0] * 4
        self.g_r = [0] * 4
        self.g_d = [1] * 4
        self.g_off = [0.0] * 4
        self.g_st = [G_HOUSE] * 4
        self.g_x = [0.0] * 4
        self.g_y = [0.0] * 4
        self.g_rev = [False] * 4
        self.g_fr = [False] * 4
        self.g_rel = [0.0] * 4

        # player
        ps = SpriteSheet(PAC_ART, {"y": gfx.YELLOW})
        self.pl = ps.sprite(0, 0, 0)
        root.append(self.pl)

        # score popup
        self.pop = gfx.Text(0, 0, 4, gfx.CYAN)
        self.pop.hidden = True
        root.append(self.pop.group)

        # HUD and banner
        self.attach_hud(Hud(root, ps, gfx.WHITE, lives_y=120))
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 120, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.level = 1
        self.next_extra = EXTRA_LIFE
        self.clock = 0.0
        self.state = "ready"
        self.timer = 0.0
        self.freeze_g = -1
        self.hud.set_lives(self.lives)
        self.level_text.set("LV 1")
        self._load_maze()
        self._reset_actors()
        self._show_banner("READY!")
        self.sound.play("start")

    # --- maze ----------------------------------------------------------------
    def _load_maze(self):
        half = MAZES[(self.level - 1) % len(MAZES)]
        wall = self.wall
        dots = self.dots
        grid = self.grid
        n = 0
        self.tunnel = -1
        for r in range(ROWS):
            h = half[r]
            row = h
            for k in range(len(h) - 2, -1, -1):   # mirror (no reversed slices on CircuitPython)
                row += h[k]
            if row[0] == " ":
                self.tunnel = r
            for c in range(COLS):
                ch = row[c]
                i = r * COLS + c
                wall[i] = 0
                dots[i] = 0
                if ch == "#":
                    wall[i] = 1
                elif ch == "-":
                    wall[i] = 2
                    self.door_c = c
                    self.door_r = r
                elif ch == "P":
                    self.start_c = c
                    self.start_r = r
                elif ch == ".":
                    dots[i] = 1
                    n += 1
                elif ch == "o":
                    dots[i] = 2
                    n += 1
        for r in range(ROWS):
            for c in range(COLS):
                i = r * COLS + c
                w = wall[i]
                if w == 1:
                    m = 0
                    if r > 0 and wall[i - COLS]:
                        m |= 1
                    if c < COLS - 1 and wall[i + 1]:
                        m |= 2
                    if r < ROWS - 1 and wall[i + COLS]:
                        m |= 4
                    if c > 0 and wall[i - 1]:
                        m |= 8
                    grid[c, r] = m
                elif w == 2:
                    grid[c, r] = T_DOOR
                elif dots[i] == 1:
                    grid[c, r] = T_DOT
                elif dots[i] == 2:
                    grid[c, r] = T_PELLET
                else:
                    grid[c, r] = T_EMPTY
        self.dots_left = n
        self.dots_total = n
        self.pal[1] = 0x2840FF if self.level % 2 else 0x20B060
        self.wall_col = self.pal[1]
        self.fruit_n = 0
        self.fruit.hidden = True
        self.fruit_t = 0.0

    def _free(self, c, r, d, door=False):
        nc = c + DX[d]
        nr = r + DY[d]
        if nc < 0:
            nc = COLS - 1
        elif nc >= COLS:
            nc = 0
        if nr < 0 or nr >= ROWS:
            return False
        w = self.wall[nr * COLS + nc]
        return w == 0 or (door and w == 2)

    # --- actors ----------------------------------------------------------------
    def _reset_actors(self):
        self.p_c = self.start_c
        self.p_r = self.start_r
        self.p_d = -1
        self.p_face = 1
        self.p_off = 0.0
        self.p_want = -1
        self.p_wt = 0.0
        self.p_dist = 0.0
        self.p_x = float(self.p_c * T)
        self.p_y = float(self.p_r * T)
        dc = self.door_c
        dr = self.door_r
        homes = ((dc, dr - 1), (dc, dr + 1), (dc - 1, dr + 1), (dc + 1, dr + 1))
        rscale = 1.0 + 0.12 * (self.level - 1)
        for i in range(4):
            c, r = homes[i]
            self.g_c[i] = c
            self.g_r[i] = r
            self.g_off[i] = 0.0
            self.g_x[i] = float(c * T)
            self.g_y[i] = float(r * T)
            self.g_rev[i] = False
            self.g_fr[i] = False
            self.g_rel[i] = RELEASE[i] / rscale
            if i == 0:
                self.g_st[i] = G_NORMAL
                self.g_d[i] = 1
            else:
                self.g_st[i] = G_HOUSE
                self.g_d[i] = -1
        self.mode_i = 0
        self.mode_t = SCHEDULE[0]
        self.fright = 0.0
        self.combo = 0
        self.pop.hidden = True
        self.fruit.hidden = True
        self.fruit_t = 0.0
        self.pl.hidden = False
        self._place_all()

    def _place_all(self):
        self.pl[0] = FRAME_OF_DIR[self.p_face]
        self.pl.x = OX + int(self.p_x)
        self.pl.y = OY + int(self.p_y)
        for i in range(4):
            self._place_ghost(i)

    def _place_ghost(self, i):
        sp = self.gsp[i]
        st = self.g_st[i]
        if st == G_EATEN or st == G_ENTER:
            f = 4
        elif self.g_fr[i] and st == G_NORMAL:
            f = 2
            if self.fright < 2.0 and int(self.clock * 6) & 1:
                f = 3
        else:
            f = int(self.clock * 6) & 1
        sp[0] = f
        sp.x = OX + int(self.g_x[i])
        sp.y = OY + int(self.g_y[i])

    def _show_banner(self, a, b=""):
        self.banner.color(1, gfx.WHITE)
        self.banner.set(a, b, cy=88 if b == "" else 64)

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += EXTRA_LIFE
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self.lights.flash((255, 220, 0), 0.3)

    # --- player ----------------------------------------------------------------
    def _read_stick(self, dt):
        inp = self.input
        ax = inp.x
        ay = inp.y
        if ax * ax + ay * ay > 0.25:
            if abs(ax) > abs(ay):
                self.p_want = 3 if ax > 0 else 1
            else:
                self.p_want = 2 if ay > 0 else 0
            self.p_wt = 0.0
        else:
            # keep a queued turn for a moment so cornering feels forgiving
            self.p_wt += dt
            if self.p_wt > 0.8:
                self.p_want = -1

    def _move_player(self, dt):
        self._read_stick(dt)
        d = self.p_d
        want = self.p_want
        c = self.p_c
        r = self.p_r
        off = self.p_off
        if d >= 0 and want >= 0 and want == (d ^ 2) and off > 0:
            c += DX[d]
            if c < 0:
                c = COLS - 1
            elif c >= COLS:
                c = 0
            r += DY[d]
            off = T - off
            d = want
        sp = PLAYER_SPEED * dt
        moved = 0.0
        while sp > 0:
            if off == 0:
                if want >= 0 and self._free(c, r, want):
                    d = want
                elif d >= 0 and self._free(c, r, d):
                    pass
                else:
                    d = -1
                    break
            left = T - off
            if sp >= left:
                sp -= left
                moved += left
                c += DX[d]
                if c < 0:
                    c = COLS - 1
                elif c >= COLS:
                    c = 0
                r += DY[d]
                off = 0.0
                self.p_c = c
                self.p_r = r
                self._eat(c, r)
                if self.state != "play":
                    break
            else:
                off += sp
                moved += sp
                sp = 0
        self.p_c = c
        self.p_r = r
        self.p_d = d
        self.p_off = off
        if d >= 0:
            self.p_face = d
            self.p_x = c * T + DX[d] * off
            self.p_y = r * T + DY[d] * off
            self.p_dist += moved
        else:
            self.p_x = float(c * T)
            self.p_y = float(r * T)
        if d >= 0 and int(self.p_dist / 3.0) & 1:
            self.pl[0] = 4
        else:
            self.pl[0] = FRAME_OF_DIR[self.p_face]
        self.pl.x = OX + int(self.p_x)
        self.pl.y = OY + int(self.p_y)

    def _eat(self, c, r):
        i = r * COLS + c
        k = self.dots[i]
        if k:
            self.dots[i] = 0
            self.grid[c, r] = T_EMPTY
            self.dots_left -= 1
            if k == 1:
                self.add_score(10)
                self.sound.play("blip")
            else:
                self.add_score(50)
                self._frighten()
            eaten = self.dots_total - self.dots_left
            if self.fruit_n == 0 and eaten * 4 >= self.dots_total:
                self._spawn_fruit(1)
            elif self.fruit_n == 1 and eaten * 3 >= self.dots_total * 2:
                self._spawn_fruit(2)
            if self.dots_left <= 0 and self.state == "play":
                self.state = "clear"
                self.timer = 0.0
                for g in range(4):
                    self.gsp[g].hidden = True
                self.fruit.hidden = True
                self.sound.play("bonus")
        if (not self.fruit.hidden) and c == self.fruit_c and r == self.fruit_r:
            pts = FRUIT_POINTS[(self.level - 1) % 4]
            self.add_score(pts)
            self.fruit.hidden = True
            self.fruit_t = 0.0
            self.sound.play("bonus")
            self.lights.flash((255, 160, 0), 0.2)

    def _spawn_fruit(self, n):
        self.fruit_n = n
        self.fruit_c = self.start_c
        self.fruit_r = self.start_r
        self.fruit[0] = (self.level - 1) % 4
        self.fruit.x = OX + self.fruit_c * T
        self.fruit.y = OY + self.fruit_r * T
        self.fruit.hidden = False
        self.fruit_t = 9.0

    def _frighten(self):
        self.fright = max(2.5, 7.0 - 0.8 * (self.level - 1))
        self.combo = 0
        self.lights.flash((60, 80, 255), 0.25)
        for i in range(4):
            if self.g_st[i] == G_NORMAL:
                self.g_fr[i] = True
                self.g_rev[i] = True

    # --- ghosts ----------------------------------------------------------------
    def _target(self, i):
        scatter = (self.mode_i & 1) == 0
        pc = self.p_c
        pr = self.p_r
        pf = self.p_face
        if i == 0:
            if scatter and self.dots_left > 20:
                return COLS - 3, -2
            return pc, pr
        if i == 1:
            if scatter:
                return 2, -2
            return pc + 4 * DX[pf], pr + 4 * DY[pf]
        if i == 2:
            if scatter:
                return COLS - 1, ROWS + 1
            ax = pc + 2 * DX[pf]
            ay = pr + 2 * DY[pf]
            return 2 * ax - self.g_c[0], 2 * ay - self.g_r[0]
        return pc, pr

    def _pick(self, i):
        c = self.g_c[i]
        r = self.g_r[i]
        d = self.g_d[i]
        st = self.g_st[i]
        if self.g_rev[i]:
            self.g_rev[i] = False
            if d >= 0 and self._free(c, r, d ^ 2):
                self.g_d[i] = d ^ 2
                return
        cand = []
        for k in (0, 1, 2, 3):
            if d >= 0 and k == (d ^ 2):
                continue
            if self._free(c, r, k):
                cand.append(k)
        if not cand:
            k = (d ^ 2) if d >= 0 else 0
            if self._free(c, r, k):
                self.g_d[i] = k
            return
        if len(cand) == 1:
            self.g_d[i] = cand[0]
            return
        if st == G_NORMAL and (self.g_fr[i] or (i == 3 and random.randint(0, 3) != 0)):
            self.g_d[i] = cand[random.randint(0, len(cand) - 1)]
            return
        if st == G_EATEN:
            tx = self.door_c
            ty = self.door_r - 1
        else:
            tx, ty = self._target(i)
        best = cand[0]
        bd = 1 << 30
        for k in cand:
            ex = c + DX[k] - tx
            ey = r + DY[k] - ty
            dd = ex * ex + ey * ey
            if dd < bd:
                bd = dd
                best = k
        self.g_d[i] = best

    def _ghost_speed(self, i):
        st = self.g_st[i]
        if st == G_EATEN:
            return 95.0
        lv = self.level - 1
        if lv > 6:
            lv = 6
        if self.g_fr[i]:
            return 26.0
        if self.g_r[i] == self.tunnel and (self.g_c[i] < 5 or self.g_c[i] > COLS - 6):
            return 24.0
        s = 38.0 + 2.5 * lv
        if i == 0 and self.dots_left < 20:
            s += 6.0
        return s

    def _move_ghost(self, i, dt):
        st = self.g_st[i]
        if st == G_HOUSE:
            self.g_rel[i] -= dt
            if self.g_rel[i] <= 0:
                self.g_st[i] = G_LEAVE
            else:
                self.g_y[i] = float(self.g_r[i] * T + (1 if int(self.clock * 5) & 1 else 0))
            return
        dc = self.door_c
        dr = self.door_r
        if st == G_LEAVE or st == G_ENTER:
            sp = 40.0 * dt
            if st == G_ENTER:
                ty = float((dr + 1) * T)
                self.g_y[i] += min(sp * 2, ty - self.g_y[i])
                if self.g_y[i] >= ty:
                    self.g_st[i] = G_LEAVE
                    self.g_fr[i] = False
                return
            tx = float(dc * T)
            x = self.g_x[i]
            if x < tx - 0.01:
                x += min(sp, tx - x)
            elif x > tx + 0.01:
                x -= min(sp, x - tx)
            else:
                x = tx
                ty = float((dr - 1) * T)
                self.g_y[i] = max(ty, self.g_y[i] - sp)
                if self.g_y[i] <= ty:
                    self.g_c[i] = dc
                    self.g_r[i] = dr - 1
                    self.g_off[i] = 0.0
                    self.g_d[i] = 1 if random.randint(0, 1) else 3
                    self.g_st[i] = G_NORMAL
                    self.g_fr[i] = self.fright > 0
            self.g_x[i] = x
            return
        c = self.g_c[i]
        r = self.g_r[i]
        off = self.g_off[i]
        d = self.g_d[i]
        sp = self._ghost_speed(i) * dt
        while sp > 0:
            if off == 0:
                self._pick(i)
                d = self.g_d[i]
                if d < 0:
                    break
            left = T - off
            if sp >= left:
                sp -= left
                c += DX[d]
                if c < 0:
                    c = COLS - 1
                elif c >= COLS:
                    c = 0
                r += DY[d]
                off = 0.0
                self.g_c[i] = c
                self.g_r[i] = r
                if self.g_st[i] == G_EATEN and c == dc and r == dr - 1:
                    self.g_st[i] = G_ENTER
                    break
            else:
                off += sp
                sp = 0
        self.g_c[i] = c
        self.g_r[i] = r
        self.g_off[i] = off
        if d >= 0:
            self.g_x[i] = c * T + DX[d] * off
            self.g_y[i] = r * T + DY[d] * off
        else:
            self.g_x[i] = float(c * T)
            self.g_y[i] = float(r * T)

    def _check_hits(self):
        px = self.p_x
        py = self.p_y
        for i in range(4):
            st = self.g_st[i]
            if st == G_HOUSE or st == G_EATEN or st == G_ENTER:
                continue
            if abs(self.g_x[i] - px) < 4.5 and abs(self.g_y[i] - py) < 4.5:
                if self.g_fr[i] and st == G_NORMAL:
                    self._eat_ghost(i)
                    return
                if st == G_NORMAL:
                    self._die()
                    return

    def _eat_ghost(self, i):
        pts = 200 << self.combo
        if self.combo < 3:
            self.combo += 1
        self.add_score(pts)
        self.g_st[i] = G_EATEN
        self.g_fr[i] = False
        self.sound.play("boom")
        self.lights.flash((60, 255, 255), 0.2)
        self.pop.set(str(pts))
        self.pop.move(min(OX + int(self.g_x[i]), SW - 26), OY + int(self.g_y[i]))
        self.pop.hidden = False
        self.gsp[i].hidden = True
        self.freeze_g = i
        self.state = "eat"
        self.timer = 0.0

    def _die(self):
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self.sound.play("die")
        self.lights.flash((255, 40, 20), 0.5)
        self.state = "dying"
        self.timer = 0.0

    def _update_mode(self, dt):
        if self.fright > 0:
            self.fright -= dt
            if self.fright <= 0:
                self.fright = 0.0
                for i in range(4):
                    self.g_fr[i] = False
            return
        self.mode_t -= dt
        if self.mode_t <= 0 and self.mode_i < len(SCHEDULE) - 1:
            self.mode_i += 1
            self.mode_t = SCHEDULE[self.mode_i]
            for i in range(4):
                if self.g_st[i] == G_NORMAL:
                    self.g_rev[i] = True

    # --- main update -------------------------------------------------------------
    def update(self, dt):
        self.clock += dt
        st = self.state
        if st == "ready":
            self.timer += dt
            self._place_all()
            if self.timer > 1.6:
                self.banner.hidden = True
                self.state = "play"
        elif st == "play":
            self._update_mode(dt)
            self._move_player(dt)
            if self.state == "play":
                for i in range(4):
                    self._move_ghost(i, dt)
                self._check_hits()
            if self.fruit_t > 0:
                self.fruit_t -= dt
                if self.fruit_t <= 0:
                    self.fruit.hidden = True
            for i in range(4):
                if self.gsp[i].hidden and self.state == "play":
                    self.gsp[i].hidden = False
                self._place_ghost(i)
        elif st == "eat":
            self.timer += dt
            if self.timer > 0.5:
                self.pop.hidden = True
                self.gsp[self.freeze_g].hidden = False
                self.state = "play"
        elif st == "dying":
            self.timer += dt
            if self.timer > 0.5:
                for i in range(4):
                    self.gsp[i].hidden = True
                self.fruit.hidden = True
                self.pl[0] = FRAME_OF_DIR[int(self.timer * 10) & 3]
            if self.timer > 1.5:
                self.pl.hidden = True
            if self.timer > 1.9:
                if self.lives <= 0:
                    self.state = "over"
                    self.timer = 0.0
                    self.finish(self.banner)
                else:
                    for i in range(4):
                        self.gsp[i].hidden = False
                    self._reset_actors()
                    self._show_banner("READY!")
                    self.state = "ready"
                    self.timer = 0.0
        elif st == "clear":
            self.timer += dt
            self.pal[1] = gfx.WHITE if int(self.timer * 5) & 1 else self.wall_col
            if self.timer > 2.0:
                self.pal[1] = self.wall_col
                self.level += 1
                self.level_text.set("LV %d" % self.level)
                self._load_maze()
                for i in range(4):
                    self.gsp[i].hidden = False
                self._reset_actors()
                self._show_banner("LEVEL %d" % self.level)
                self.state = "ready"
                self.timer = 0.0
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8:
                inp = self.input
                if inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]:
                    self.quit()
        # power pellets blink
        self.pal[3] = gfx.WHITE if int(self.clock * 4) & 1 else 0x806040
