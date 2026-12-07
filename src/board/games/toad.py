# TOAD CROSSING - hop the road, ride the river, fill all five home bays (original art).
# Joystick: one hop per push (let go and push again).  START: pause.
# Lanes are plain data in LANES below: edit the numbers to tune traffic and river.
import random
import displayio
import vectorio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

CW = 10                  # cell width in pixels (16 columns)
RH = 8                   # row height in pixels
OY = 10                  # top of the playfield (below the HUD strip)
SW = 160

# rows, top to bottom: 0 home bays, 1-5 river, 6 verge, 7-11 road, 12 start
R_HOME = 0
R_VERGE = 6
R_START = 12
BAYS = (10, 40, 70, 100, 130)      # x of each home bay
START_X = 70

TIME_MAX = 30.0
EXTRA_LIFE = 10000
MAX_LIVES = 5

# One lane per tuple:
#   (row, kind, speed px/s (+ right, - left), items, spacing px, colour, dive from level)
# kinds: "car", "truck", "logNN" (NN px long), "turtleN" (N turtles in a raft).
# Keep items * spacing >= 160 + item length so the wrap-around is hidden.
# Turtle rafts dive from the given level on (use 99 for never).
LANES = (
    (1, "log28", 20, 3, 70, 0, 99),
    (2, "turtle2", -30, 4, 56, 0, 1),
    (3, "log40", 45, 3, 72, 0, 99),
    (4, "log56", 30, 2, 110, 0, 99),
    (5, "turtle3", -25, 3, 70, 0, 2),
    (7, "truck", 32, 2, 100, gfx.ORANGE, 99),
    (8, "car", -55, 3, 64, gfx.CYAN, 99),
    (9, "truck", 22, 2, 96, gfx.MAGENTA, 99),
    (10, "car", -42, 3, 64, gfx.YELLOW, 99),
    (11, "car", 28, 3, 64, gfx.RED, 99),
)

TOAD_ART = (
    (   # 0 sitting
        "..ww..ww..",
        ".wkwggwkw.",
        "..gggggg..",
        ".gggggggg.",
        "g.gggggg.g",
        "..gggggg..",
        ".gg.gg.gg.",
        "gg......gg",
    ),
    (   # 1 hopping
        "..ww..ww..",
        "..kwggwk..",
        ".gggggggg.",
        "..gggggg..",
        "..gggggg..",
        ".g.gggg.g.",
        "g..gggg..g",
        "g........g",
    ),
    (   # 2 squashed
        "..........",
        "..........",
        "..........",
        "..........",
        "..........",
        "g.gggggg.g",
        "gggrrrrggg",
        "g.g.rr.g.g",
    ),
    (   # 3 splash
        "..........",
        "..........",
        "...w..w...",
        ".w..ww..w.",
        "..w.bb.w..",
        ".w.bbbb.w.",
        "..bbbbbb..",
        "..........",
    ),
)
TOAD_COL = {"g": gfx.GREEN, "w": gfx.WHITE, "k": 0x000000, "r": gfx.RED, "b": 0x80C0FF}

FLY_ART = (("w...w", ".www.", "..k..", ".kkk."),)
FLY_COL = {"w": gfx.WHITE, "k": gfx.YELLOW}

CAR_ART = (
    "............",
    "...cccccc...",
    "..cwwccwwc..",
    "cccccccccccy",
    "cccccccccccc",
    "cccccccccccc",
    ".kk......kk.",
    ".kk......kk.",
)


def _mirror(art):
    out = []
    for r in art:
        out.append("".join([r[i] for i in range(len(r) - 1, -1, -1)]))
    return tuple(out)


def _truck_art():
    rows = ["." * 24, "T" * 16 + "." * 8, "T" * 16 + ".bbbbb..", "T" * 16 + "bwwbbbb.",
            "T" * 16 + "bbbbbbby", "T" * 16 + "bbbbbbbb"]
    for _ in range(2):
        r = ["."] * 24
        for p in (1, 2, 5, 6, 17, 18, 21, 22):
            r[p] = "k"
        rows.append("".join(r))
    return tuple(rows)


def _log_art(w):
    rows = ["." * w, "." + "L" * (w - 2) + "."]
    for k in range(4):
        r = ["l"] * w
        for p in range(3 + 5 * k, w - 2, 11):
            r[p] = "d"
        rows.append("".join(r))
    rows.append("." + "d" * (w - 2) + ".")
    rows.append("." * w)
    return (tuple(rows),)


TURTLE_UP = ("..........", "...gggg...", "..gGggGg..", ".gggGGggg.", "hgGgggGggh",
             ".gggggggg.", "h.g....g.h", "..........")
TURTLE_MID = ("..........", "..........", "..........", "...gggg...", "..gGggGg..",
              ".gggggggg.", "..........", "..........")
TURTLE_DOWN = ("..........", "..........", "..........", "....w.....", "..........",
               "......w...", "..........", "..........")


def _turtle_art(k):
    out = []
    for t in (TURTLE_UP, TURTLE_MID, TURTLE_DOWN):
        out.append(tuple("".join([r] * k) for r in t))
    return tuple(out)


def _rect(parent, x, y, w, h, colour):
    pal = displayio.Palette(1)
    pal[0] = colour
    r = vectorio.Rectangle(pixel_shader=pal, width=w, height=h, x=x, y=y)
    parent.append(r)
    return r


class Lane:
    """One row of traffic or river: a few identical items wrapping round."""

    def __init__(self, parent, spec):
        row, kind, vx, n, sp, col, dive = spec
        self.row = row
        self.vx = float(vx)
        self.n = n
        self.sp = sp
        self.dive = dive
        self.diving = False
        if kind == "car":
            self.w = 12
            art = (CAR_ART, _mirror(CAR_ART))
            cols = {"c": col, "w": 0xA0E0FF, "y": gfx.YELLOW, "k": 0x181818}
            frame = 0 if vx > 0 else 1
            self.vehicle = True
        elif kind == "truck":
            self.w = 24
            tr = _truck_art()
            art = (tr, _mirror(tr))
            cols = {"T": col, "b": 0xE0E0E0, "w": 0xA0E0FF, "y": gfx.YELLOW, "k": 0x181818}
            frame = 0 if vx > 0 else 1
            self.vehicle = True
        elif kind[:3] == "log":
            self.w = int(kind[3:])
            art = _log_art(self.w)
            cols = {"L": 0xB07838, "l": 0x906028, "d": 0x684018}
            frame = 0
            self.vehicle = False
        else:
            k = int(kind[6:])
            self.w = 10 * k
            art = _turtle_art(k)
            cols = {"g": 0x30B060, "G": 0x80E090, "h": 0x70C050, "w": gfx.WHITE}
            frame = 0
            self.vehicle = False
        self.L = n * sp
        if self.L < SW + self.w:
            raise ValueError("lane row %d too short to wrap" % row)
        y = OY + row * RH
        sheet = SpriteSheet(art, cols)
        self.sprites = []
        for _ in range(n):
            s = sheet.sprite(frame, 0, y)
            parent.append(s)
            self.sprites.append(s)
        self.xs = [0.0] * n
        self.frames = [0] * n
        self.off = float((row * 37) % self.L)
        self.move(0.0, 1.0, 0.0)

    def dive_frame(self, i, clock):
        t = (clock + i * 1.9 + self.row) % 7.0
        if t < 4.0:
            return 0
        if t < 4.5 or t >= 5.6:
            return 1
        return 2

    def move(self, dt, spd, clock):
        L = self.L
        w = self.w
        sp = self.sp
        off = (self.off + self.vx * spd * dt) % L
        self.off = off
        xs = self.xs
        sprites = self.sprites
        for i in range(self.n):
            x = (off + i * sp) % L - w
            xs[i] = x
            sprites[i].x = int(x)
        if self.diving:
            fr = self.frames
            for i in range(self.n):
                f = self.dive_frame(i, clock)
                if f != fr[i]:
                    fr[i] = f
                    sprites[i][0] = f

    def support(self, cx, clock):
        """River: is there a surfaced log / turtle under x = cx?"""
        w = self.w
        xs = self.xs
        for i in range(self.n):
            x = xs[i]
            if x + 1 <= cx <= x + w - 1:
                if self.diving and self.frames[i] == 2:
                    return False
                return True
        return False

    def hit(self, left, right):
        """Road: does anything overlap the span left..right?"""
        w = self.w
        xs = self.xs
        for i in range(self.n):
            x = xs[i]
            if right > x + 1 and left < x + w - 1:
                return True
        return False


class Game(Game):
    ID = "toad"
    TITLE = "TOAD CROSSING"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background(gfx.BLACK))
        # scenery
        _rect(root, 0, OY, SW, RH, 0x206020)                       # hedge row
        _rect(root, 0, OY + RH, SW, RH * 5, 0x1030A0)              # river
        _rect(root, 0, OY + R_VERGE * RH, SW, RH, 0x703080)        # verge
        _rect(root, 0, OY + 7 * RH, SW, RH * 5, 0x303038)          # road
        _rect(root, 0, OY + 12 * RH, SW, RH, 0x703080)             # start
        for r in (8, 9, 10, 11):
            _rect(root, 0, OY + r * RH, SW, 1, 0x585830)
        for bx in BAYS:
            _rect(root, bx - 1, OY, CW + 2, RH, 0x1030A0)

        sheet = SpriteSheet(TOAD_ART, TOAD_COL)
        self.bay_sp = []
        for bx in BAYS:
            s = sheet.sprite(0, bx, OY)
            s.hidden = True
            root.append(s)
            self.bay_sp.append(s)
        self.fly = SpriteSheet(FLY_ART, FLY_COL).sprite(0, 0, OY + 2)
        self.fly.hidden = True
        root.append(self.fly)

        self.lanes = []
        self.lane_of = [None] * 13
        for spec in LANES:
            ln = Lane(root, spec)
            self.lanes.append(ln)
            self.lane_of[ln.row] = ln

        self.toad = sheet.sprite(0, START_X, OY + R_START * RH)
        root.append(self.toad)

        # HUD strips, then timer bar and level on top of them
        self.attach_hud(Hud(root, sheet, gfx.WHITE, lives_y=118, max_lives=MAX_LIVES))
        self.tpal = displayio.Palette(1)
        self.tpal[0] = gfx.GREEN
        self.tbar = vectorio.Rectangle(pixel_shader=self.tpal, width=88, height=5, x=70, y=120)
        root.append(self.tbar)
        self.tcol = gfx.GREEN
        self.level_text = gfx.Text(72, 1, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.level = 1
        self.spd = 1.0
        self.next_extra = EXTRA_LIFE
        self.clock = 0.0
        self.filled = [False] * 5
        self.nfilled = 0
        self.fly_bay = -1
        self.fly_t = 0.0
        self.fly_wait = 5.0
        self.pd = [False] * 4
        self.state = "ready"
        self.timer = 0.0
        self.hop_t = 0.0
        self.hud.set_lives(self.lives)
        self.level_text.set("LV 1")
        self._apply_level()
        self._reset_toad()
        self._show("READY!")
        self.sound.play("start")

    # --- helpers ------------------------------------------------------------------
    def _show(self, a, b=""):
        self.banner.color(1, gfx.WHITE)
        self.banner.set(a, b, cy=64)

    def _apply_level(self):
        self.spd = 1.0 + 0.15 * (self.level - 1)
        if self.spd > 2.0:
            self.spd = 2.0
        self.time_max = TIME_MAX - 2.0 * (self.level - 1)
        if self.time_max < 18.0:
            self.time_max = 18.0
        for ln in self.lanes:
            ln.diving = self.level >= ln.dive

    def _reset_toad(self):
        self.trow = R_START
        self.tx = float(START_X)
        self.best_row = R_START
        self.tleft = self.time_max
        self.toad[0] = 0
        self.toad.hidden = False
        self.hop_t = 0.0
        self._place()
        self._bar()

    def _place(self):
        self.toad.x = int(self.tx)
        self.toad.y = OY + self.trow * RH

    def _bar(self):
        frac = self.tleft / self.time_max
        if frac < 0.0:
            frac = 0.0
        w = int(88 * frac)
        self.tbar.width = w if w > 0 else 1
        c = gfx.GREEN if frac > 0.4 else (gfx.YELLOW if frac > 0.2 else gfx.RED)
        if c != self.tcol:
            self.tcol = c
            self.tpal[0] = c

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += EXTRA_LIFE
            if self.lives < MAX_LIVES:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self.lights.flash((255, 220, 0), 0.3)

    # --- hopping ---------------------------------------------------------------------
    def _hop(self, dx, dr):
        if dr:
            nr = self.trow + dr
            if nr < 0 or nr > R_START:
                return
            self.trow = nr
            if nr < self.best_row:
                self.best_row = nr
                self.add_score(10)
            if nr >= R_VERGE:
                # land on the grid again
                c = int((self.tx + 5) // CW)
                self.tx = float(min(max(c * CW, 0), SW - CW))
        else:
            self.tx += dx * CW
            if self.tx < 0:
                self.tx = 0.0
            elif self.tx > SW - CW:
                self.tx = float(SW - CW)
        self.toad[0] = 1
        self.hop_t = 0.12
        self.sound.play("blip")
        if self.trow == R_HOME:
            self._land_home()
        self._place()

    def _land_home(self):
        for k in range(5):
            if abs(self.tx - BAYS[k]) <= 6 and not self.filled[k]:
                self._fill(k)
                return
        self._die("squash")

    def _fill(self, k):
        self.filled[k] = True
        self.nfilled += 1
        self.bay_sp[k].hidden = False
        pts = 50 + 10 * int(self.tleft)
        if self.fly_bay == k:
            pts += 200
            self.fly.hidden = True
            self.fly_bay = -1
            self.fly_wait = 4.0
        self.add_score(pts)
        self.sound.play("bonus")
        self.lights.flash((60, 255, 60), 0.3)
        if self.nfilled >= 5:
            self.state = "clear"
            self.timer = 0.0
            self.toad.hidden = True
            self.fly.hidden = True
            self.fly_bay = -1
            self.add_score(1000)
            self._show("WELL HOPPED!", "BONUS 1000")
        else:
            self._reset_toad()

    def _die(self, kind):
        self.state = "dying"
        self.timer = 0.0
        self.lives -= 1
        self.hud.set_lives(self.lives if self.lives > 0 else 0)
        self.toad[0] = 2 if kind == "squash" else 3
        self.sound.play("die")
        self.lights.flash((255, 40, 20) if kind == "squash" else (40, 80, 255), 0.5)

    # --- main loop ----------------------------------------------------------------------
    def update(self, dt):
        self.clock += dt
        clock = self.clock
        spd = self.spd
        for ln in self.lanes:
            ln.move(dt, spd, clock)
        d = self.input.dir
        pd = self.pd
        edge = [d[i] and not pd[i] for i in range(4)]
        for i in range(4):
            pd[i] = d[i]
        st = self.state
        if st == "play":
            self._play(dt, edge)
        elif st == "ready":
            self.timer += dt
            if self.timer >= 1.1:
                self.banner.hidden = True
                self.state = "play"
        elif st == "dying":
            self.timer += dt
            if self.timer > 0.9:
                if self.lives <= 0:
                    self.state = "over"
                    self.timer = 0.0
                    self.finish(self.banner)
                else:
                    self._reset_toad()
                    self.state = "ready"
                    self.timer = 0.6
        elif st == "clear":
            self.timer += dt
            if self.timer > 1.8:
                self.level += 1
                self.level_text.set("LV %d" % self.level)
                for k in range(5):
                    self.filled[k] = False
                    self.bay_sp[k].hidden = True
                self.nfilled = 0
                self.fly_wait = 5.0
                self._apply_level()
                self._reset_toad()
                self._show("LEVEL %d" % self.level)
                self.state = "ready"
                self.timer = 0.0
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8:
                inp = self.input
                if inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]:
                    self.quit()

    def _play(self, dt, edge):
        self.tleft -= dt
        self._bar()
        if self.tleft <= 0:
            self._die("squash")
            return
        if edge[2]:
            self._hop(0, -1)
        elif edge[3]:
            self._hop(0, 1)
        elif edge[0]:
            self._hop(-1, 0)
        elif edge[1]:
            self._hop(1, 0)
        if self.state != "play":
            return
        if self.hop_t > 0:
            self.hop_t -= dt
            if self.hop_t <= 0:
                self.toad[0] = 0
        r = self.trow
        ln = self.lane_of[r]
        if ln is not None:
            if ln.vehicle:
                if ln.hit(self.tx + 1, self.tx + CW - 1):
                    self._die("squash")
                    return
            else:
                if not ln.support(self.tx + 5, self.clock):
                    self._die("splash")
                    return
                self.tx += ln.vx * self.spd * dt
                cx = self.tx + 5
                if cx < 0 or cx > SW:
                    self._die("splash")
                    return
        self._place()
        self._fly(dt)

    def _fly(self, dt):
        if self.fly_bay < 0:
            self.fly_wait -= dt
            if self.fly_wait <= 0:
                free = [k for k in range(5) if not self.filled[k]]
                if free:
                    k = free[random.randint(0, len(free) - 1)]
                    self.fly_bay = k
                    self.fly.x = BAYS[k] + 2
                    self.fly.hidden = False
                    self.fly_t = 5.0
                else:
                    self.fly_wait = 3.0
        else:
            self.fly_t -= dt
            if self.fly_t <= 0:
                self.fly.hidden = True
                self.fly_bay = -1
                self.fly_wait = random.randint(4, 8)
