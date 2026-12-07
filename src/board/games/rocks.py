# ROCK RANGER - blast the tumbling rocks (asteroids-style, original art).
# Joystick: LEFT/RIGHT turn, UP thrust.  A: fire (hold to auto-fire).
# B: hyperspace (risky!).  START: pause.
import math
import random
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

SW, SH = 160, 128
HALF_W, HALF_H = SW // 2, SH // 2
TWO_PI = 2 * math.pi
NFRAMES = 16
SHIP_SZ = 11
SHIP_R = 3

# rock classes: 0 large, 1 medium, 2 small
ROCK_SZ = (17, 11, 7)
ROCK_R = (8, 5, 3)
ROCK_POOL = (6, 12, 24)
ROCK_PTS = (20, 50, 100)
ROCK_COL = (0xB0B0C0, 0xD0C080, 0xFFB060)
ROCK_SPEED = (16, 28, 44)

MAX_BULLETS = 4
BULLET_SPEED = 150.0
BULLET_LIFE = 1.0
FIRE_GAP = 0.2

TURN_RATE = 4.0       # radians per second
THRUST = 95.0
DRAG = 0.35
MAX_SPEED = 105.0

NPART = 20


def _line(bm, x0, y0, x1, y1, v):
    w, h = bm.width, bm.height
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < w and 0 <= y0 < h:
            bm[x0, y0] = v
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def _ship_bitmap():
    """32 frames: 16 headings, then the same 16 with an engine flame."""
    bm = displayio.Bitmap(SHIP_SZ * NFRAMES * 2, SHIP_SZ, 3)
    c = SHIP_SZ // 2
    for f in range(NFRAMES * 2):
        a = (f % NFRAMES) * TWO_PI / NFRAMES
        sa, ca = math.sin(a), -math.cos(a)           # forward vector
        ox = f * SHIP_SZ

        def pt(fwd, side):
            return (ox + c + int(round(sa * fwd - ca * side)),
                    c + int(round(ca * fwd + sa * side)))
        nose = pt(5, 0)
        left = pt(-4, -3)
        right = pt(-4, 3)
        notch = pt(-2, 0)
        for p, q in ((nose, left), (left, notch), (notch, right), (right, nose)):
            _line(bm, p[0], p[1], q[0], q[1], 1)
        if f >= NFRAMES:
            tail = pt(-5, 0)
            _line(bm, notch[0], notch[1], tail[0], tail[1], 2)
    return bm


def _rock_bitmaps():
    """For each size class a strip of 3 outline shapes."""
    out = []
    for k in range(3):
        sz = ROCK_SZ[k]
        r = ROCK_R[k]
        bm = displayio.Bitmap(sz * 3, sz, 2)
        npts = 9 - k
        for v in range(3):
            pts = []
            for i in range(npts):
                a = i * TWO_PI / npts
                rr = r * (0.65 + 0.35 * random.random())
                pts.append((v * sz + r + int(round(math.sin(a) * rr)),
                            r + int(round(-math.cos(a) * rr))))
            for i in range(npts):
                p = pts[i]
                q = pts[(i + 1) % npts]
                _line(bm, p[0], p[1], q[0], q[1], 1)
        out.append(bm)
    return out


def _sprite(bm, col, w, h, frames=1):
    pal = displayio.Palette(2)
    pal.make_transparent(0)
    pal[1] = col
    return displayio.TileGrid(bm, pixel_shader=pal, tile_width=w, tile_height=h,
                              width=1, height=1)


class Game(Game):
    ID = "rocks"
    TITLE = "ROCK RANGER"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background())
        root.append(gfx.starfield(35, 23))
        random.seed(5)

        # rocks
        rb = _rock_bitmaps()
        self.rk = []          # per class: list of sprites
        for k in range(3):
            lst = []
            for _ in range(ROCK_POOL[k]):
                s = _sprite(rb[k], ROCK_COL[k], ROCK_SZ[k], ROCK_SZ[k])
                s.hidden = True
                root.append(s)
                lst.append(s)
            self.rk.append(lst)
        self.r_on = [[False] * ROCK_POOL[k] for k in range(3)]
        self.r_x = [[0.0] * ROCK_POOL[k] for k in range(3)]
        self.r_y = [[0.0] * ROCK_POOL[k] for k in range(3)]
        self.r_vx = [[0.0] * ROCK_POOL[k] for k in range(3)]
        self.r_vy = [[0.0] * ROCK_POOL[k] for k in range(3)]

        # ship
        shp = displayio.Palette(3)
        shp.make_transparent(0)
        shp[1] = gfx.CYAN
        shp[2] = gfx.ORANGE
        self.ship_bm = _ship_bitmap()
        self.ship = displayio.TileGrid(self.ship_bm, pixel_shader=shp,
                                       tile_width=SHIP_SZ, tile_height=SHIP_SZ,
                                       width=1, height=1)
        root.append(self.ship)
        # life icon sheet (frame 0 = ship pointing up), built from the same art
        icon_pal = shp
        self._icon = SpriteSheetLike(self.ship_bm, icon_pal)

        # bullets (player) and ufo bullet
        bb = displayio.Bitmap(2, 2, 2)
        bb.fill(1)
        self.bul = []
        for _ in range(MAX_BULLETS):
            s = _sprite(bb, gfx.WHITE, 2, 2)
            s.hidden = True
            root.append(s)
            self.bul.append(s)
        self.b_x = [0.0] * MAX_BULLETS
        self.b_y = [0.0] * MAX_BULLETS
        self.b_vx = [0.0] * MAX_BULLETS
        self.b_vy = [0.0] * MAX_BULLETS
        self.b_t = [0.0] * MAX_BULLETS
        self.ub = _sprite(bb, gfx.RED, 2, 2)
        self.ub.hidden = True
        root.append(self.ub)
        self.ub_on = False
        self.ub_x = self.ub_y = self.ub_vx = self.ub_vy = self.ub_t = 0.0

        # ufo (big and small are separate sprites)
        self.ufo_art = (
            ("...###...", ".#######.", "#########", ".#######.", "...#.#..."),
            ("..###..", "#######", ".#####.", "..#.#.."),
        )
        self.ufo_sp = []
        for art, col in zip(self.ufo_art, (gfx.RED, gfx.MAGENTA)):
            sh = SpriteSheet([art], {"#": col})
            s = sh.sprite(0, 0, 0)
            s.hidden = True
            root.append(s)
            self.ufo_sp.append(s)
        self.ufo_w = (9, 7)
        self.ufo_h = (5, 4)
        self.ufo_on = False
        self.ufo_kind = 0
        self.ufo_x = self.ufo_y = self.ufo_vx = self.ufo_vy = 0.0
        self.ufo_shoot = 0.0
        self.ufo_turn = 0.0
        self.ufo_t = 14.0

        # explosion sparks
        pb = displayio.Bitmap(1, 1, 2)
        pb[0, 0] = 1
        self.pt = []
        for _ in range(NPART):
            s = _sprite(pb, gfx.WHITE, 1, 1)
            s.hidden = True
            root.append(s)
            self.pt.append(s)
        self.p_x = [0.0] * NPART
        self.p_y = [0.0] * NPART
        self.p_vx = [0.0] * NPART
        self.p_vy = [0.0] * NPART
        self.p_t = [0.0] * NPART

        # HUD
        self.attach_hud(Hud(root, self._icon, gfx.WHITE, lives_y=117))
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 119, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.next_extra = 5000
        self.lives = 3
        self.level = 1
        self.state = "ready"
        self.timer = 0.0
        self.level_text.set("LV 1")
        self.hud.set_lives(self.lives)
        self._new_level()
        self._spawn_ship(True)
        self._show_banner("LEVEL 1", "")
        self.sound.play("start")

    # --- helpers -----------------------------------------------------------
    def _show_banner(self, a, b=""):
        self.banner.color(1, gfx.WHITE)
        self.banner.set(a, b, cy=36 if b == "" else 64)

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += 5000
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self.lights.flash((255, 220, 0), 0.3)

    def _spawn_rock(self, k, x, y, vx=None, vy=None):
        on = self.r_on[k]
        for i in range(ROCK_POOL[k]):
            if not on[i]:
                on[i] = True
                self.r_x[k][i] = x
                self.r_y[k][i] = y
                if vx is None:
                    a = random.random() * TWO_PI
                    sp = ROCK_SPEED[k] * (0.6 + 0.8 * random.random()) * (1 + 0.07 * self.level)
                    vx = math.sin(a) * sp
                    vy = -math.cos(a) * sp
                self.r_vx[k][i] = vx
                self.r_vy[k][i] = vy
                s = self.rk[k][i]
                s[0] = random.randint(0, 2)
                s.x = int(x - ROCK_SZ[k] // 2)
                s.y = int(y - ROCK_SZ[k] // 2)
                s.hidden = False
                return

    def _rocks_left(self):
        n = 0
        for k in range(3):
            for v in self.r_on[k]:
                if v:
                    n += 1
        return n

    def _new_level(self):
        for k in range(3):
            for i in range(ROCK_POOL[k]):
                self.r_on[k][i] = False
                self.rk[k][i].hidden = True
        for i in range(MAX_BULLETS):
            self.b_t[i] = 0.0
            self.bul[i].hidden = True
        self._kill_ufo_quiet()
        n = min(3 + self.level, 6)
        for _ in range(n):
            # start on a screen edge, away from the ship's centre
            if random.random() < 0.5:
                x = random.random() * SW
                y = 12.0 if random.random() < 0.5 else 112.0
            else:
                x = 8.0 if random.random() < 0.5 else 152.0
                y = 12 + random.random() * 100
            self._spawn_rock(0, x, y)
        self.ufo_t = 10.0 + random.random() * 10

    def _spawn_ship(self, instant=False):
        self.sx = float(HALF_W)
        self.sy = float(HALF_H)
        self.svx = 0.0
        self.svy = 0.0
        self.ang = 0.0
        self.alive = True
        self.waiting = 0.0
        self.fire_t = 0.0
        self.hyper_t = 0.0
        self.invuln = 0.0 if instant else 2.0
        self.thrusting = False
        self.ship.hidden = False
        self._draw_ship()

    def _draw_ship(self):
        f = int(round(self.ang / TWO_PI * NFRAMES)) % NFRAMES
        if self.thrusting:
            f += NFRAMES
        self.ship[0] = f
        self.ship.x = int(self.sx - SHIP_SZ // 2)
        self.ship.y = int(self.sy - SHIP_SZ // 2)

    def _sparks(self, x, y, n, vmax, col=None):
        made = 0
        for i in range(NPART):
            if made >= n:
                break
            if self.p_t[i] <= 0:
                a = random.random() * TWO_PI
                sp = vmax * (0.3 + 0.7 * random.random())
                self.p_x[i] = x
                self.p_y[i] = y
                self.p_vx[i] = math.sin(a) * sp
                self.p_vy[i] = -math.cos(a) * sp
                self.p_t[i] = 0.5 + 0.5 * random.random()
                s = self.pt[i]
                s.pixel_shader[1] = col if col is not None else gfx.WHITE
                s.hidden = False
                made += 1

    @staticmethod
    def _wd(a, b, span):
        d = a - b
        h = span / 2
        if d > h:
            d -= span
        elif d < -h:
            d += span
        return d

    # --- main update -------------------------------------------------------
    def update(self, dt):
        st = self.state
        if st == "ready":
            self.timer += dt
            self._move_rocks(dt)
            self._control_ship(dt)
            if self.timer > 1.3:
                self._show_banner("")
                self.state = "play"
        elif st == "play":
            self._control_ship(dt)
            self._move_rocks(dt)
            self._update_bullets(dt)
            self._update_ufo(dt)
            self._collide(dt)
            if self.alive is False and self.state == "play":
                self.waiting -= dt
                if self.waiting <= 0:
                    if self.lives <= 0:
                        self._game_over()
                    else:
                        self._try_respawn()
            if (self.state == "play" and not self.ufo_on and self._rocks_left() == 0):
                self.state = "clear"
                self.timer = 0.0
        elif st == "clear":
            self.timer += dt
            self._control_ship(dt)
            self._update_bullets(dt)
            self._update_ufo(dt)
            if self.timer > 1.4:
                self.level += 1
                self.level_text.set("LV %d" % self.level)
                self._new_level()
                self._show_banner("LEVEL %d" % self.level)
                self.state = "ready"
                self.timer = 0.0
        elif st == "over":
            self.timer += dt
            self._move_rocks(dt)
            self._update_bullets(dt)
            self._update_ufo(dt)
            if self.timer > 0.8:
                inp = self.input
                if inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]:
                    self.quit()
        self._update_sparks(dt)
        if self.invuln > 0 and self.alive:
            self.invuln -= dt
            self.ship.hidden = (int(self.invuln * 10) % 2 == 0) and self.invuln > 0

    def _try_respawn(self):
        # wait for a clear patch in the middle of the screen
        for k in range(3):
            for i in range(ROCK_POOL[k]):
                if self.r_on[k][i]:
                    dx = self._wd(self.r_x[k][i], HALF_W, SW)
                    dy = self._wd(self.r_y[k][i], HALF_H, SH)
                    if dx * dx + dy * dy < 30 * 30:
                        self.waiting = 0.2
                        return
        self._spawn_ship()

    def _control_ship(self, dt):
        if not self.alive:
            return
        inp = self.input
        if inp.left:
            self.ang -= TURN_RATE * dt
        if inp.right:
            self.ang += TURN_RATE * dt
        if self.ang < 0:
            self.ang += TWO_PI
        elif self.ang >= TWO_PI:
            self.ang -= TWO_PI
        self.thrusting = inp.up
        if inp.up:
            self.svx += math.sin(self.ang) * THRUST * dt
            self.svy -= math.cos(self.ang) * THRUST * dt
        k = 1.0 - DRAG * dt
        self.svx *= k
        self.svy *= k
        sp2 = self.svx * self.svx + self.svy * self.svy
        if sp2 > MAX_SPEED * MAX_SPEED:
            f = MAX_SPEED / math.sqrt(sp2)
            self.svx *= f
            self.svy *= f
        self.sx = (self.sx + self.svx * dt) % SW
        self.sy = (self.sy + self.svy * dt) % SH
        # fire
        self.fire_t -= dt
        if inp.held[A] and self.fire_t <= 0 and self.state != "clear" or inp.pressed[A]:
            self._fire()
        # hyperspace
        self.hyper_t -= dt
        if inp.pressed[B] and self.hyper_t <= 0:
            self.hyper_t = 1.0
            self.sx = 6 + random.random() * (SW - 12)
            self.sy = 14 + random.random() * (SH - 28)
            self.svx = self.svy = 0.0
            self.sound.play("blip")
            if random.random() < 0.12:
                self._hit_player()
        self._draw_ship()

    def _fire(self):
        if self.fire_t > 0 or not self.alive:
            return
        for i in range(MAX_BULLETS):
            if self.b_t[i] <= 0:
                sa, ca = math.sin(self.ang), -math.cos(self.ang)
                self.b_x[i] = self.sx + sa * 5
                self.b_y[i] = self.sy + ca * 5
                self.b_vx[i] = self.svx * 0.3 + sa * BULLET_SPEED
                self.b_vy[i] = self.svy * 0.3 + ca * BULLET_SPEED
                self.b_t[i] = BULLET_LIFE
                self.bul[i].hidden = False
                self.fire_t = FIRE_GAP
                self.sound.play("shoot")
                return

    def _move_rocks(self, dt):
        for k in range(3):
            on = self.r_on[k]
            xs = self.r_x[k]
            ys = self.r_y[k]
            vx = self.r_vx[k]
            vy = self.r_vy[k]
            sp = self.rk[k]
            h = ROCK_SZ[k] // 2
            for i in range(ROCK_POOL[k]):
                if on[i]:
                    x = (xs[i] + vx[i] * dt) % SW
                    y = (ys[i] + vy[i] * dt) % SH
                    xs[i] = x
                    ys[i] = y
                    sp[i].x = int(x - h)
                    sp[i].y = int(y - h)

    def _update_bullets(self, dt):
        for i in range(MAX_BULLETS):
            if self.b_t[i] > 0:
                self.b_t[i] -= dt
                if self.b_t[i] <= 0:
                    self.bul[i].hidden = True
                    continue
                x = (self.b_x[i] + self.b_vx[i] * dt) % SW
                y = (self.b_y[i] + self.b_vy[i] * dt) % SH
                self.b_x[i] = x
                self.b_y[i] = y
                self.bul[i].x = int(x - 1)
                self.bul[i].y = int(y - 1)
        if self.ub_on:
            self.ub_t -= dt
            self.ub_x += self.ub_vx * dt
            self.ub_y += self.ub_vy * dt
            if (self.ub_t <= 0 or self.ub_x < -2 or self.ub_x > SW + 2
                    or self.ub_y < -2 or self.ub_y > SH + 2):
                self.ub_on = False
                self.ub.hidden = True
            else:
                self.ub.x = int(self.ub_x - 1)
                self.ub.y = int(self.ub_y - 1)

    def _update_sparks(self, dt):
        for i in range(NPART):
            if self.p_t[i] > 0:
                self.p_t[i] -= dt
                s = self.pt[i]
                if self.p_t[i] <= 0:
                    s.hidden = True
                    continue
                self.p_x[i] += self.p_vx[i] * dt
                self.p_y[i] += self.p_vy[i] * dt
                s.x = int(self.p_x[i]) % SW
                s.y = int(self.p_y[i]) % SH

    # --- ufo ---------------------------------------------------------------
    def _kill_ufo_quiet(self):
        self.ufo_on = False
        for s in self.ufo_sp:
            s.hidden = True
        self.ub_on = False
        self.ub.hidden = True

    def _update_ufo(self, dt):
        if not self.ufo_on:
            if self.state == "play" and self.alive:
                self.ufo_t -= dt
                if self.ufo_t <= 0:
                    self._spawn_ufo()
            return
        self.ufo_x += self.ufo_vx * dt
        self.ufo_turn -= dt
        if self.ufo_turn <= 0:
            self.ufo_turn = 0.8 + random.random()
            self.ufo_vy = random.choice((-18.0, 0.0, 18.0))
        self.ufo_y += self.ufo_vy * dt
        if self.ufo_y < 14:
            self.ufo_y = 14.0
        elif self.ufo_y > 112:
            self.ufo_y = 112.0
        if self.ufo_x < -10 or self.ufo_x > SW + 10:
            self.ufo_on = False
            self.ufo_sp[self.ufo_kind].hidden = True
            self.ufo_t = 12.0 + random.random() * 10
            return
        s = self.ufo_sp[self.ufo_kind]
        s.x = int(self.ufo_x - self.ufo_w[self.ufo_kind] // 2)
        s.y = int(self.ufo_y - self.ufo_h[self.ufo_kind] // 2)
        self.ufo_shoot -= dt
        if self.ufo_shoot <= 0 and not self.ub_on and self.alive:
            self.ufo_shoot = 1.2 if self.ufo_kind else 1.8
            if self.ufo_kind == 1 or random.random() < 0.3:
                dx = self._wd(self.sx, self.ufo_x, SW)
                dy = self._wd(self.sy, self.ufo_y, SH)
                a = math.atan2(dx, -dy)
                if self.ufo_kind == 0:
                    a += (random.random() - 0.5) * 1.2
                else:
                    a += (random.random() - 0.5) * 0.35
            else:
                a = random.random() * TWO_PI
            self.ub_x = self.ufo_x
            self.ub_y = self.ufo_y
            self.ub_vx = math.sin(a) * 70
            self.ub_vy = -math.cos(a) * 70
            self.ub_t = 1.6
            self.ub_on = True
            self.ub.hidden = False

    def _spawn_ufo(self):
        small = self.score >= 4000 or (self.level >= 3 and random.random() < 0.5)
        self.ufo_kind = 1 if small else 0
        left = random.random() < 0.5
        self.ufo_x = -6.0 if left else SW + 6.0
        self.ufo_vx = (32.0 if left else -32.0) * (1.3 if small else 1.0)
        self.ufo_y = 20 + random.random() * 80
        self.ufo_vy = 0.0
        self.ufo_turn = 1.0
        self.ufo_shoot = 1.0
        self.ufo_on = True
        self.ufo_sp[self.ufo_kind].hidden = False
        self.sound.play("ufo")

    def _kill_ufo(self):
        kind = self.ufo_kind
        self._sparks(self.ufo_x, self.ufo_y, 8, 50, gfx.RED if kind == 0 else gfx.MAGENTA)
        self.ufo_on = False
        self.ufo_sp[kind].hidden = True
        self.ufo_t = 12.0 + random.random() * 10
        self.add_score(1000 if kind else 200)
        self.sound.play("boom")
        self.lights.flash((255, 220, 0), 0.3)

    # --- collisions --------------------------------------------------------
    def _collide(self, dt):
        # player bullets vs rocks and ufo
        for b in range(MAX_BULLETS):
            if self.b_t[b] <= 0:
                continue
            bx = self.b_x[b]
            by = self.b_y[b]
            hit = False
            for k in range(3):
                on = self.r_on[k]
                r = ROCK_R[k] + 1
                for i in range(ROCK_POOL[k]):
                    if on[i]:
                        dx = self._wd(bx, self.r_x[k][i], SW)
                        dy = self._wd(by, self.r_y[k][i], SH)
                        if dx * dx + dy * dy <= r * r:
                            self._break_rock(k, i, True)
                            hit = True
                            break
                if hit:
                    break
            if not hit and self.ufo_on:
                r = 6 if self.ufo_kind == 0 else 5
                dx = bx - self.ufo_x
                dy = by - self.ufo_y
                if dx * dx + dy * dy <= r * r:
                    self._kill_ufo()
                    hit = True
            if hit:
                self.b_t[b] = 0.0
                self.bul[b].hidden = True
        if not self.alive:
            return
        # ship vs rocks / ufo / ufo bullet (not while shielded)
        if self.invuln > 0:
            return
        sx = self.sx
        sy = self.sy
        for k in range(3):
            on = self.r_on[k]
            r = ROCK_R[k] + SHIP_R - 1
            for i in range(ROCK_POOL[k]):
                if on[i]:
                    dx = self._wd(sx, self.r_x[k][i], SW)
                    dy = self._wd(sy, self.r_y[k][i], SH)
                    if dx * dx + dy * dy <= r * r:
                        self._break_rock(k, i, False)
                        self._hit_player()
                        return
        if self.ufo_on:
            dx = sx - self.ufo_x
            dy = sy - self.ufo_y
            if dx * dx + dy * dy <= 8 * 8:
                self._kill_ufo()
                self._hit_player()
                return
        if self.ub_on:
            dx = sx - self.ub_x
            dy = sy - self.ub_y
            if dx * dx + dy * dy <= (SHIP_R + 1) * (SHIP_R + 1):
                self.ub_on = False
                self.ub.hidden = True
                self._hit_player()

    def _break_rock(self, k, i, scored):
        x = self.r_x[k][i]
        y = self.r_y[k][i]
        vx = self.r_vx[k][i]
        vy = self.r_vy[k][i]
        self.r_on[k][i] = False
        self.rk[k][i].hidden = True
        self._sparks(x, y, 3 + 2 * (2 - k), 40)
        if scored:
            self.add_score(ROCK_PTS[k])
        self.sound.play("hit" if k == 2 else "boom")
        if k < 2:
            for _ in range(2):
                a = random.random() * TWO_PI
                sp = ROCK_SPEED[k + 1] * (0.7 + 0.7 * random.random()) * (1 + 0.07 * self.level)
                self._spawn_rock(k + 1, x, y, vx * 0.4 + math.sin(a) * sp, vy * 0.4 - math.cos(a) * sp)

    def _hit_player(self):
        self.alive = False
        self.ship.hidden = True
        self.thrusting = False
        self._sparks(self.sx, self.sy, 12, 70, gfx.CYAN)
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self.waiting = 1.5
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner)


class SpriteSheetLike:
    """Lets the HUD make life icons from the ship bitmap (frame 0 = pointing up)."""

    def __init__(self, bm, pal):
        self.bm = bm
        self.pal = pal
        self.w = SHIP_SZ
        self.h = SHIP_SZ

    def sprite(self, frame, x, y):
        return displayio.TileGrid(self.bm, pixel_shader=self.pal, tile_width=SHIP_SZ,
                                  tile_height=SHIP_SZ, width=1, height=1,
                                  default_tile=frame, x=x, y=y)
