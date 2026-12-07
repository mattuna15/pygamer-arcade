# BRICK BONK - bat the ball, smash the wall (breakout style, original art).
# Joystick: move (further = faster).  A: launch.  START: pause.
# Capsules: W = wide bat, M = multi-ball, S = slow ball.
import math
import random
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A
from arcade.gfx import SpriteSheet

SW = 160
TOP = 9                    # ceiling (bottom edge of the HUD strip)
COLS, ROWS = 16, 8
BW, BH = 10, 6             # brick cell
BRICK_Y = 18
PADDLE_Y = 111
PADDLE_W, WIDE_W = 24, 36
PADDLE_SPEED = 180.0
BALL = 3
LOST_Y = 116
MAX_BALLS = 3
STEP = 1.5                 # longest ball move per sub-step (stops tunnelling)
MAX_ANGLE = 1.08           # radians from vertical at the paddle ends
MIN_ANGLE = 0.14           # never perfectly vertical
CAPSULE_CHANCE = 0.14
CAPSULE_SPEED = 36.0
PANEL_Y = 84               # message panel: below the wall, above the paddle

# --- levels (data only): 16 columns, up to 8 rows ---------------------------
# '.' empty   r o y g c b m = colours   T = tough (two hits)
LEVELS = (
    ("................",
     "rrrrrrrrrrrrrrrr",
     "oooooooooooooooo",
     "yyyyyyyyyyyyyyyy",
     "gggggggggggggggg",
     "cccccccccccccccc"),
    (".......TT.......",
     "......rrrr......",
     ".....oooooo.....",
     "....yyyyyyyy....",
     "...gggggggggg...",
     "..cccccccccccc..",
     ".bbbbbbbbbbbbbb.",
     "mmmmmmmmmmmmmmmm"),
    ("TTTT........TTTT",
     "rr..rr....rr..rr",
     "oo..oo....oo..oo",
     "yy..yyyyyyyy..yy",
     "gg..gg....gg..gg",
     "cc..cc....cc..cc",
     "bb............bb"),
    ("r.o.y.g.c.b.m.r.",
     ".o.y.g.c.b.m.r.o",
     "T.T.T.T.T.T.T.T.",
     ".g.c.b.m.r.o.y.g",
     "c.b.m.r.o.y.g.c.",
     ".m.r.o.y.g.c.b.m"),
    ("TTTTTTTTTTTTTTTT",
     "r..............r",
     "o.mmmmmmmmmmmm.o",
     "y.m..........m.y",
     "g.m.TTTTTTTT.m.g",
     "c.m..........m.c",
     "b.mmmmmmmmmmmm.b"),
)

KEYS = "roygcbm"
COLOURS = (0xFF3040, 0xFFA030, 0xFFE020, 0x40E040, 0x40E0FF, 0x3060FF, 0xFF60FF)
T_TOUGH = len(KEYS) + 1    # tile numbers: 0 blank, 1-7 colours, then these two
T_CRACKED = T_TOUGH + 1


def _brick_art(fill, cracked=False):
    rows = ["h" * 9 + "."]
    for y in range(3):
        row = fill * 9
        if cracked:
            x = (3, 5, 4)[y]
            row = row[:x] + "k" + row[x + 1:]
        rows.append(row + ".")
    rows.append("s" * 9 + ".")
    rows.append("." * 10)
    return rows


def _brick_sheet():
    frames = [["." * BW] * BH]
    for k in KEYS:
        frames.append(_brick_art(k))
    frames.append(_brick_art("t"))
    frames.append(_brick_art("t", True))
    cols = {"h": 0xE0E0E0, "s": 0x505060, "t": 0x9090A8, "k": 0x101018}
    for i, k in enumerate(KEYS):
        cols[k] = COLOURS[i]
    return SpriteSheet(frames, cols)


def _paddle_art(w):
    return (("." + "w" * (w - 2) + "."),
            ("ee" + "p" * (w - 4) + "ee"),
            ("ee" + "p" * (w - 4) + "ee"),
            ("." + "d" * (w - 2) + "."))


CAPSULES = (  # W, M, S: letter on a rounded pill
    (".#######.", "#k#####k#", "#k##k##k#", "#k#k#k#k#", "#k#k#k#k#", "##k###k##", ".#######."),
    (".#######.", "#k#####k#", "#kk###kk#", "#k#k#k#k#", "#k##k##k#", "#k#####k#", ".#######."),
    (".#######.", "###kkkk##", "##k######", "###kkk###", "######k##", "##kkkk###", ".#######."),
)
CAPSULE_COLOURS = (0x40E040, 0xFF60FF, 0x40E0FF)
P_WIDE, P_MULTI, P_SLOW = 0, 1, 2


class Game(Game):
    ID = "bonk"
    TITLE = "BRICK BONK"
    FPS = 30
    PROMPT_Y = 96

    def setup(self):
        root = self.root
        root.append(gfx.background(0x000010))

        # the whole wall is ONE tilegrid; hits only rewrite single tiles
        self.wall = _brick_sheet().sprite(0, 0, BRICK_Y, cols=COLS, rows=ROWS)
        root.append(self.wall)
        self.hp = bytearray(COLS * ROWS)
        self.bricks_left = 0

        cols = {"w": gfx.WHITE, "p": 0x40A0FF, "d": 0x204880, "e": gfx.RED}
        self.paddle = SpriteSheet([_paddle_art(PADDLE_W)], cols).sprite(0, 0, PADDLE_Y)
        self.wide = SpriteSheet([_paddle_art(WIDE_W)], cols).sprite(0, 0, PADDLE_Y)
        self.wide.hidden = True
        root.append(self.paddle)
        root.append(self.wide)

        ball_sheet = SpriteSheet([(".#.", "###", ".#.")], {"#": gfx.WHITE})
        self.balls = []
        for _ in range(MAX_BALLS):
            s = ball_sheet.sprite(0, 0, 0)
            s.hidden = True
            root.append(s)
            self.balls.append(s)
        # float positions / unit directions live here; sprites get ints
        self.bx = [0.0] * MAX_BALLS
        self.by = [0.0] * MAX_BALLS
        self.dx = [0.0] * MAX_BALLS
        self.dy = [0.0] * MAX_BALLS
        self.live = [False] * MAX_BALLS

        self.capsules = []
        for i in range(3):
            c = SpriteSheet([CAPSULES[i]], {"#": CAPSULE_COLOURS[i], "k": 0x101018}).sprite(0, 0, 0)
            c.hidden = True
            root.append(c)
            self.capsules.append(c)
        self.cap_kind = -1       # one capsule falls at a time
        self.cap_y = 0.0

        icon = SpriteSheet([_paddle_art(9)], cols)
        self.attach_hud(Hud(root, icon, gfx.WHITE, lives_y=121))
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 121, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(11, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.level = 1
        self.px = (SW - PADDLE_W) / 2.0
        self.pw = PADDLE_W
        self.timer = 0.0
        self.hud.set_lives(self.lives)
        self._load_level()
        self._serve("LEVEL 1")
        self.sound.play("start")

    # --- level and serve -----------------------------------------------------
    def _load_level(self):
        layout = LEVELS[(self.level - 1) % len(LEVELS)]
        self.bricks_left = 0
        for r in range(ROWS):
            line = layout[r] if r < len(layout) else ""
            for c in range(COLS):
                ch = line[c] if c < len(line) else "."
                if ch == "T":
                    hp, tile = 2, T_TOUGH
                elif ch == ".":
                    hp, tile = 0, 0
                else:
                    hp, tile = 1, KEYS.index(ch) + 1
                self.hp[r * COLS + c] = hp
                self.wall[c, r] = tile
                if hp:
                    self.bricks_left += 1
        self.level_text.set("LV %d" % self.level)

    def _base_speed(self):
        return min(64.0 + 7.0 * (self.level - 1), 100.0)

    def _serve(self, title="READY"):
        """Put one ball on the paddle and wait for A."""
        self._clear_powers()
        for i in range(MAX_BALLS):
            self.live[i] = False
            self.balls[i].hidden = True
        self.live[0] = True
        self.balls[0].hidden = False
        self.speed = self._base_speed()
        self.top_speed = self.speed + 32.0
        self._carry()
        self.banner.color(1, gfx.WHITE)
        self.banner.set(title, "A: LAUNCH", cy=PANEL_Y)
        self.state = "ready"
        self.timer = 0.0

    def _carry(self):
        self.bx[0] = self.px + self.pw / 2.0 - BALL / 2.0
        self.by[0] = float(PADDLE_Y - BALL)
        self._place(0)

    def _place(self, i):
        s = self.balls[i]
        s.x = int(self.bx[i])
        s.y = int(self.by[i])

    def _aim(self, i, angle):
        """Send ball i upwards at `angle` radians from vertical."""
        self.dx[i] = math.sin(angle)
        self.dy[i] = -math.cos(angle)

    def _launch(self):
        angle = 0.25 + random.random() * 0.4
        self._aim(0, angle if random.random() < 0.5 else -angle)
        self.banner.set("")
        self.state = "play"
        self.sound.play("blip")

    # --- paddle ----------------------------------------------------------------
    def _set_width(self, w):
        centre = self.px + self.pw / 2.0
        self.pw = w
        self.px = centre - w / 2.0
        self.wide.hidden = w != WIDE_W
        self.paddle.hidden = w == WIDE_W
        self._move_paddle(0.0)

    def _move_paddle(self, dt):
        v = self.input.x
        v = v * (0.45 + 0.55 * abs(v))       # gentle near the centre
        x = self.px + v * PADDLE_SPEED * dt
        if x < 0:
            x = 0.0
        elif x > SW - self.pw:
            x = float(SW - self.pw)
        self.px = x
        self.paddle.x = self.wide.x = int(x)

    # --- bricks ------------------------------------------------------------------
    def _brick_at(self, x, y):
        """Index of the brick covering pixel (x, y), or -1."""
        r = (y - BRICK_Y) // BH
        if r < 0 or r >= ROWS:
            return -1
        c = x // BW
        if c < 0 or c >= COLS:
            return -1
        i = r * COLS + c
        return i if self.hp[i] else -1

    def _touching(self, x, y):
        """Brick under any corner of a ball at (x, y), or -1. The ball is
        smaller than a brick, so the corners are enough."""
        x0, y0 = int(x), int(y)
        x1, y1 = x0 + BALL - 1, y0 + BALL - 1
        if y1 < BRICK_Y or y0 >= BRICK_Y + ROWS * BH:
            return -1          # clear of the wall: skip the work
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            i = self._brick_at(cx, cy)
            if i >= 0:
                return i
        return -1

    def _hit_brick(self, i):
        r, c = i // COLS, i % COLS
        self.hp[i] -= 1
        if self.hp[i]:
            self.wall[c, r] = T_CRACKED
            self.sound.play("blip")
            return
        tough = self.wall[c, r] == T_CRACKED
        self.wall[c, r] = 0
        self.bricks_left -= 1
        points = (ROWS - r) * 10             # higher rows are worth more
        self.add_score(points * 2 if tough else points)
        self.sound.play("hit")
        if self.cap_kind < 0 and self.bricks_left and random.random() < CAPSULE_CHANCE:
            self._drop_capsule(random.randrange(3), c * BW, BRICK_Y + r * BH)

    # --- power-ups ----------------------------------------------------------------
    def _drop_capsule(self, kind, x, y):
        self.cap_kind = kind
        self.cap_y = float(y)
        s = self.capsules[kind]
        s.x = x
        s.y = y
        s.hidden = False

    def _drop_gone(self):
        if self.cap_kind >= 0:
            self.capsules[self.cap_kind].hidden = True
            self.cap_kind = -1

    def _clear_powers(self):
        self._drop_gone()
        self.slow_t = 0.0
        self.wide_t = 0.0
        if self.pw != PADDLE_W:
            self._set_width(PADDLE_W)

    def _update_capsule(self, dt):
        if self.wide_t > 0:
            self.wide_t -= dt
            if self.wide_t <= 0:
                self._set_width(PADDLE_W)
        if self.slow_t > 0:
            self.slow_t -= dt
        k = self.cap_kind
        if k < 0:
            return
        self.cap_y += CAPSULE_SPEED * dt
        s = self.capsules[k]
        y = int(self.cap_y)
        s.y = y
        if (y + 7 >= PADDLE_Y and y <= PADDLE_Y + 3 and
                s.x + 9 > self.px and s.x < self.px + self.pw):
            self._drop_gone()
            self._power(k)
        elif y >= LOST_Y:
            self._drop_gone()

    def _power(self, kind):
        self.add_score(50)
        if kind == P_WIDE:
            self.wide_t = 15.0
            self._set_width(WIDE_W)
        elif kind == P_SLOW:
            self.slow_t = 10.0
        else:
            self._multi_ball()
        self.sound.play("bonus")
        self.lights.flash(((0, 255, 0), (255, 0, 255), (0, 200, 255))[kind], 0.3)

    def _multi_ball(self):
        src = -1
        for i in range(MAX_BALLS):
            if self.live[i]:
                src = i
                break
        if src < 0:
            return
        angle = -0.55
        for i in range(MAX_BALLS):
            if not self.live[i]:
                self.bx[i] = self.bx[src]
                self.by[i] = self.by[src]
                self._aim(i, angle)
                angle = 0.55
                self.live[i] = True
                self._place(i)
                self.balls[i].hidden = False

    # --- balls ----------------------------------------------------------------------
    def _move_ball(self, i, dist):
        """Move one ball in short steps, one axis at a time, so it can neither
        pass through a brick nor end up inside one. False = ball lost."""
        steps = int(dist / STEP) + 1
        each = dist / steps
        for _ in range(steps):
            nx = self.bx[i] + self.dx[i] * each
            if nx < 0:
                nx = 0.0
                self.dx[i] = abs(self.dx[i])
            elif nx > SW - BALL:
                nx = float(SW - BALL)
                self.dx[i] = -abs(self.dx[i])
            hit = self._touching(nx, self.by[i])
            if hit >= 0:
                self.dx[i] = -self.dx[i]
                self._hit_brick(hit)
            else:
                self.bx[i] = nx

            old = self.by[i]
            ny = old + self.dy[i] * each
            if ny < TOP:
                ny = float(TOP)
                self.dy[i] = abs(self.dy[i])
            hit = self._touching(self.bx[i], ny)
            if hit >= 0:
                self.dy[i] = -self.dy[i]
                self._hit_brick(hit)
            elif (self.dy[i] > 0 and ny + BALL >= PADDLE_Y and old + BALL <= PADDLE_Y + 2 and
                    self.bx[i] + BALL > self.px and self.bx[i] < self.px + self.pw):
                self.by[i] = float(PADDLE_Y - BALL)
                self._bounce(i)
            else:
                self.by[i] = ny
            if self.by[i] >= LOST_Y:
                return False
            if not self.bricks_left:
                break
        self._place(i)
        return True

    def _bounce(self, i):
        """The angle depends on where the ball meets the paddle."""
        off = (self.bx[i] + BALL / 2.0 - self.px - self.pw / 2.0) / (self.pw / 2.0 + 1)
        off = max(-1.0, min(1.0, off))
        angle = off * MAX_ANGLE
        if -MIN_ANGLE < angle < MIN_ANGLE:
            angle = MIN_ANGLE if self.dx[i] >= 0 else -MIN_ANGLE
        self._aim(i, angle)
        self.speed = min(self.speed + 1.5, self.top_speed)
        self.sound.play("blip")

    def _update_balls(self, dt):
        dist = self.speed * (0.65 if self.slow_t > 0 else 1.0) * dt
        alive = 0
        for i in range(MAX_BALLS):
            if not self.live[i]:
                continue
            if self._move_ball(i, dist):
                alive += 1
            else:
                self.live[i] = False
                self.balls[i].hidden = True
        if not self.bricks_left:
            self._level_clear()
        elif not alive:
            self._lose_life()

    # --- state changes -----------------------------------------------------------
    def _lose_life(self):
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self._clear_powers()
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)
        if self.lives <= 0:
            self._game_over()
            return
        self.state = "lost"
        self.timer = 0.0
        self.banner.color(1, gfx.WHITE)
        self.banner.set("BALL LOST", "%d LEFT" % self.lives, cy=PANEL_Y)

    def _level_clear(self):
        self._clear_powers()
        for i in range(MAX_BALLS):
            self.live[i] = False
            self.balls[i].hidden = True
        bonus = 100 * self.level
        self.add_score(bonus)
        self.state = "clear"
        self.timer = 0.0
        self.banner.color(1, gfx.WHITE)
        self.banner.set("WALL DOWN!", "BONUS %d" % bonus, cy=PANEL_Y)
        self.sound.play("bonus")
        self.lights.flash((0, 255, 80), 0.8)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner, cy=PANEL_Y)

    # --- main update --------------------------------------------------------------
    def wait_for_start(self):
        super().wait_for_start()
        self.banner.set("BRICK BONK", "A: LAUNCH BALL", cy=PANEL_Y - 14)

    def wait_update(self, dt):
        self._move_paddle(dt)
        self._carry()

    def on_start(self):
        self.banner.set("READY", "A: LAUNCH", cy=PANEL_Y)

    def update(self, dt):
        st = self.state
        inp = self.input
        if st == "play":
            self._move_paddle(dt)
            self._update_capsule(dt)
            self._update_balls(dt)
        elif st == "ready":
            self._move_paddle(dt)
            self._carry()
            if inp.pressed[A]:
                self._launch()
        elif st == "lost":
            self.timer += dt
            self._move_paddle(dt)
            if self.timer > 1.2:
                self._serve()
        elif st == "clear":
            self.timer += dt
            self._move_paddle(dt)
            if self.timer > 1.6:
                self.level += 1
                self._load_level()
                self._serve("LEVEL %d" % self.level)
