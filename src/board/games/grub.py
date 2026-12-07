# GRUB GARDEN - zap the wriggling grub before it reaches you (original art).
# Joystick: move around the bottom of the garden.  A or B: fire (hold to auto-fire).
# START: pause.  Mushrooms block you and the grub; shoot them to clear a path.
import random
import displayio
import vectorio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

SW, SH = 160, 128
CELL = 8
COLS = 20
ROWS = 13
TOP = 10                # y of the first garden row (below the score strip)
ZONE = 9                # first row of the player's zone
MAX_SEG = 14
MAX_BUL = 3
NPART = 14
PLAYER_SPEED = 72.0
BULLET_SPEED = 230.0
FIRE_GAP = 0.15

SEG_BODY = 0
SEG_HEAD_L = 2
SEG_HEAD_R = 4

MUSH_ART = (
    ("........",) * 8,
    ("........", "........", "........", ".#......",
     "..sss...", "...ss...", "...ss...", "..ssss.."),
    ("........", "........", "#o###...", "########",
     "..sss...", "...ss...", "...ss...", "..ssss.."),
    ("..##....", ".#o#....", "#o####o#", "########",
     "..sss...", "...ss...", "...ss...", "..ssss.."),
    ("..####..", ".##o###.", "#o####o#", "########",
     "..sss...", "...ss...", "...ss...", "..ssss.."),
)

SEG_ART = (
    ("..gggg..", ".gggggg.", "gggggggg", "gggggggg", "gggggggg", ".gggggg.", "..gggg..", "l..ll..l"),
    ("..gggg..", ".gggggg.", "gggggggg", "gggggggg", "gggggggg", ".gggggg.", "..gggg..", ".l.ll.l."),
    ("..oooo..", ".oooooo.", "oooooooo", "oeoeoooo", "oooooooo", ".oooooo.", "..oooo..", "l..ll..l"),
    ("..oooo..", ".oooooo.", "oooooooo", "oeoeoooo", "oooooooo", ".oooooo.", "..oooo..", ".l.ll.l."),
    ("..oooo..", ".oooooo.", "oooooooo", "oooooeoe", "oooooooo", ".oooooo.", "..oooo..", "l..ll..l"),
    ("..oooo..", ".oooooo.", "oooooooo", "oooooeoe", "oooooooo", ".oooooo.", "..oooo..", ".l.ll.l."),
)

PLAYER_ART = (
    "...cc...",
    "...cc...",
    "..cccc..",
    ".cccccc.",
    "cc.cc.cc",
    "cccccccc",
    "c..cc..c",
    "........",
)

SPIDER_ART = (
    "#.......#",
    ".#.###.#.",
    "..#####..",
    "###o#o###",
    "..#####..",
    ".#.###.#.",
    "#.......#",
)
SPIDER_ART2 = (
    ".#.....#.",
    "#..###..#",
    "..#####..",
    "###o#o###",
    "..#####..",
    "#..###..#",
    ".#.....#.",
)

FLEA_ART = (
    "..##..",
    ".####.",
    "#o##o#",
    ".####.",
    "..##..",
    ".#..#.",
    "#....#",
)


class Game(Game):
    ID = "grub"
    TITLE = "GRUB GARDEN"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background(0x041208))
        zp = displayio.Palette(1)
        zp[0] = 0x0A2410
        root.append(vectorio.Rectangle(pixel_shader=zp, width=SW, height=(ROWS - ZONE) * CELL,
                                       x=0, y=TOP + ZONE * CELL))

        # mushroom field: one tile grid, frame index = hit points left
        msh = SpriteSheet(MUSH_ART, {"#": gfx.MAGENTA, "o": gfx.WHITE, "s": 0xC0A080})
        self.mush = bytearray(COLS * ROWS)
        self.mgrid = displayio.TileGrid(msh.bitmap, pixel_shader=msh.palette, width=COLS,
                                        height=ROWS, tile_width=CELL, tile_height=CELL,
                                        x=0, y=TOP)
        root.append(self.mgrid)

        # spider and flea extras
        sps = SpriteSheet([SPIDER_ART, SPIDER_ART2], {"#": gfx.RED, "o": gfx.YELLOW})
        self.spider = sps.sprite(0, 0, 0)
        self.spider.hidden = True
        root.append(self.spider)
        fls = SpriteSheet([FLEA_ART], {"#": gfx.CYAN, "o": gfx.WHITE})
        self.flea = fls.sprite(0, 0, 0)
        self.flea.hidden = True
        root.append(self.flea)
        self.sp_on = False
        self.sp_x = self.sp_y = self.sp_vx = self.sp_vy = self.sp_turn = 0.0
        self.fl_on = False
        self.fl_x = self.fl_y = self.fl_vy = 0.0
        self.sp_t = 8.0
        self.fl_t = 6.0

        # the grub
        sg = SpriteSheet(SEG_ART, {"g": gfx.GREEN, "o": gfx.ORANGE, "e": gfx.WHITE,
                                   "l": gfx.YELLOW})
        self.seg = []
        for _ in range(MAX_SEG):
            s = sg.sprite(0, 0, 0)
            s.hidden = True
            root.append(s)
            self.seg.append(s)
        n = MAX_SEG
        self.s_on = [False] * n
        self.s_col = [0] * n
        self.s_row = [0] * n
        self.s_tc = [0] * n
        self.s_tr = [0] * n
        self.s_dir = [1] * n
        self.s_vd = [1] * n
        self.s_t = [0.0] * n
        self.s_sp = [1.0] * n
        self.s_prev = [-1] * n
        self.s_x = [0.0] * n
        self.s_y = [0.0] * n
        self.s_fr = [-1] * n

        # player
        ps = SpriteSheet([PLAYER_ART], {"c": gfx.CYAN})
        self.pl = ps.sprite(0, 0, 0)
        root.append(self.pl)
        self.px = 76.0
        self.py = float(TOP + ROWS * CELL - CELL)

        # bullets
        bb = displayio.Bitmap(2, 5, 2)
        bb.fill(1)
        bp = displayio.Palette(2)
        bp.make_transparent(0)
        bp[1] = gfx.WHITE
        self.bul = []
        for _ in range(MAX_BUL):
            s = displayio.TileGrid(bb, pixel_shader=bp, tile_width=2, tile_height=5,
                                   width=1, height=1)
            s.hidden = True
            root.append(s)
            self.bul.append(s)
        self.b_on = [False] * MAX_BUL
        self.b_x = [0.0] * MAX_BUL
        self.b_y = [0.0] * MAX_BUL

        # sparks
        pb = displayio.Bitmap(1, 1, 2)
        pb[0, 0] = 1
        self.pt = []
        for _ in range(NPART):
            pp = displayio.Palette(2)
            pp.make_transparent(0)
            pp[1] = gfx.WHITE
            s = displayio.TileGrid(pb, pixel_shader=pp, tile_width=1, tile_height=1,
                                   width=1, height=1)
            s.hidden = True
            root.append(s)
            self.pt.append(s)
        self.p_x = [0.0] * NPART
        self.p_y = [0.0] * NPART
        self.p_vx = [0.0] * NPART
        self.p_vy = [0.0] * NPART
        self.p_t = [0.0] * NPART

        # HUD and banner
        self.attach_hud(Hud(root, ps, gfx.WHITE, lives_y=118))
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 119, 5, gfx.GREY)
        root.append(self.level_text.group)
        self.banner = gfx.Overlay([(13, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.next_extra = 3000
        self.lives = 3
        self.level = 1
        self.clock = 0.0
        self.fire_t = 0.0
        self.alive = True
        self.invuln = 0.0
        self.zone_reached = False
        self.solo_t = 8.0
        self.heal_i = 0
        self.state = "ready"
        self.timer = 0.0
        self.level_text.set("LV 1")
        self.hud.set_lives(self.lives)
        self._seed_mushrooms(30)
        self._spawn_wave()
        self._place_player()
        self._show_banner("LEVEL 1")
        self.sound.play("start")

    # --- helpers -----------------------------------------------------------
    def _show_banner(self, a, b=""):
        self.banner.color(1, gfx.WHITE)
        self.banner.set(a, b, cy=40 if b == "" else 64)

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += 3000
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self.lights.flash((255, 220, 0), 0.3)

    def _set_m(self, i, hp):
        self.mush[i] = hp
        self.mgrid[i] = hp

    def _seed_mushrooms(self, n):
        for _ in range(n):
            c = random.randint(0, COLS - 1)
            r = random.randint(1, ZONE - 1)
            i = r * COLS + c
            if self.mush[i] == 0:
                self._set_m(i, 4)

    def _near_player(self, c, r):
        """True if cell (c, r) overlaps the player (so we do not grow a mushroom on them)."""
        if not self.alive:
            return False
        x0 = int(self.px) // CELL
        x1 = (int(self.px) + 7) // CELL
        y0 = (int(self.py) - TOP) // CELL
        y1 = (int(self.py) - TOP + 7) // CELL
        return x0 <= c <= x1 and y0 <= r <= y1

    def _grow(self, c, r):
        if 0 <= c < COLS and 0 <= r < ROWS and not self._near_player(c, r):
            self._set_m(r * COLS + c, 4)

    def _blocked(self, x, y):
        """Would the player's body (inset 1px) touch a mushroom at pixel x, y?"""
        for dx in (1, 6):
            for dy in (1, 6):
                c = (int(x) + dx) // CELL
                r = (int(y) - TOP + dy) // CELL
                if 0 <= c < COLS and 0 <= r < ROWS and self.mush[r * COLS + c] > 0:
                    return True
        return False

    def _place_player(self):
        self.px = 76.0
        self.py = float(TOP + (ROWS - 1) * CELL)
        c = int(self.px) // CELL
        for cc in (c, c + 1):
            for rr in (ROWS - 1, ROWS - 2):
                self._set_m(rr * COLS + cc, 0)
        self.alive = True
        self.invuln = 1.5
        self.pl.hidden = False
        self._draw_player()

    def _draw_player(self):
        self.pl.x = int(self.px)
        self.pl.y = int(self.py)

    def _sparks(self, x, y, n, vmax, col):
        made = 0
        for i in range(NPART):
            if made >= n:
                break
            if self.p_t[i] <= 0:
                self.p_x[i] = x
                self.p_y[i] = y
                self.p_vx[i] = (random.random() - 0.5) * 2 * vmax
                self.p_vy[i] = (random.random() - 0.5) * 2 * vmax
                self.p_t[i] = 0.3 + 0.4 * random.random()
                s = self.pt[i]
                s.pixel_shader[1] = col
                s.x = int(x)
                s.y = int(y)
                s.hidden = False
                made += 1

    def _update_sparks(self, dt):
        for i in range(NPART):
            if self.p_t[i] > 0:
                self.p_t[i] -= dt
                if self.p_t[i] <= 0:
                    self.pt[i].hidden = True
                else:
                    self.p_x[i] += self.p_vx[i] * dt
                    self.p_y[i] += self.p_vy[i] * dt
                    self.pt[i].x = int(self.p_x[i])
                    self.pt[i].y = int(self.p_y[i])

    # --- the grub ----------------------------------------------------------
    def _decide(self, i):
        col = self.s_col[i]
        row = self.s_row[i]
        d = self.s_dir[i]
        nc = col + d
        if d > 0:
            blocked = nc >= COLS
        else:
            blocked = nc < 0
        if not blocked and 0 <= nc < COLS and 0 <= row < ROWS and self.mush[row * COLS + nc] > 0:
            blocked = True
        if blocked:
            vd = self.s_vd[i]
            nr = row + vd
            if nr >= ROWS or nr < 0:
                vd = -vd
                nr = row + vd
            if vd < 0 and nr <= ZONE:
                vd = 1
            self.s_vd[i] = vd
            self.s_dir[i] = -d
            self.s_tc[i] = col
            self.s_tr[i] = nr
        else:
            self.s_tc[i] = nc
            self.s_tr[i] = row

    def _seg_place(self, i):
        t = self.s_t[i]
        col = self.s_col[i]
        row = self.s_row[i]
        x = (col + (self.s_tc[i] - col) * t) * CELL
        y = TOP + (row + (self.s_tr[i] - row) * t) * CELL
        self.s_x[i] = x
        self.s_y[i] = y
        s = self.seg[i]
        s.x = int(x)
        s.y = int(y)
        anim = int(self.clock * 8) & 1
        if self.s_prev[i] < 0:
            f = (SEG_HEAD_R if self.s_dir[i] > 0 else SEG_HEAD_L) + anim
        else:
            f = SEG_BODY + anim
        if f != self.s_fr[i]:
            self.s_fr[i] = f
            s[0] = f

    def _spawn_seg(self, i, col, row, d, vd, prev, sp):
        self.s_on[i] = True
        self.s_col[i] = col
        self.s_row[i] = row
        self.s_dir[i] = d
        self.s_vd[i] = vd
        self.s_prev[i] = prev
        self.s_sp[i] = sp
        self.s_t[i] = 0.0
        self.s_fr[i] = -1
        self._decide(i)
        self._seg_place(i)
        self.seg[i].hidden = False

    def _segs_left(self):
        n = 0
        for i in range(MAX_SEG):
            if self.s_on[i]:
                n += 1
        return n

    def _spawn_wave(self):
        for i in range(MAX_SEG):
            self.s_on[i] = False
            self.seg[i].hidden = True
        solos = min(self.level - 1, 4)
        chain = max(4, 11 - self.level)
        if chain + solos > MAX_SEG:
            chain = MAX_SEG - solos
        for k in range(chain):
            self._spawn_seg(k, -k, 0, 1, 1, k - 1 if k > 0 else -1, 1.0)
        for k in range(solos):
            self._spawn_seg(chain + k, COLS + 3 + k * 5, 0, -1, 1, -1, 1.0)
        self.zone_reached = False
        self.solo_t = 7.0
        self.speed = min(20.0, 10.0 + 0.8 * self.level)

    def _move_segs(self, dt):
        base = self.speed * dt
        for i in range(MAX_SEG):
            if not self.s_on[i]:
                continue
            self.s_t[i] += base * self.s_sp[i]
            guard = 0
            while self.s_t[i] >= 1.0 and guard < 3:
                guard += 1
                self.s_t[i] -= 1.0
                self.s_col[i] = self.s_tc[i]
                self.s_row[i] = self.s_tr[i]
                if self.s_row[i] >= ROWS - 1:
                    self.zone_reached = True
                self._decide(i)
            self._seg_place(i)
        if self.zone_reached:
            self.solo_t -= dt
            if self.solo_t <= 0:
                self.solo_t = max(4.0, 9.0 - self.level * 0.5)
                self._spawn_solo()

    def _spawn_solo(self):
        for i in range(MAX_SEG):
            if not self.s_on[i]:
                if random.random() < 0.5:
                    self._spawn_seg(i, -1, ROWS - 3, 1, -1, -1, 1.5)
                else:
                    self._spawn_seg(i, COLS, ROWS - 3, -1, -1, -1, 1.5)
                return

    def _kill_seg(self, j, score, col):
        self.s_on[j] = False
        self.seg[j].hidden = True
        for k in range(MAX_SEG):
            if self.s_on[k] and self.s_prev[k] == j:
                self.s_prev[k] = -1
        x = self.s_x[j]
        y = self.s_y[j]
        self.add_score(score)
        self._sparks(x + 4, y + 4, 5, 40, col)
        t = self.s_t[j]
        c = self.s_col[j] if t < 0.5 else self.s_tc[j]
        r = self.s_row[j] if t < 0.5 else self.s_tr[j]
        self._grow(c, r)
        self.sound.play("hit")

    # --- extras ------------------------------------------------------------
    def _update_spider(self, dt):
        if not self.sp_on:
            self.sp_t -= dt
            if self.sp_t <= 0:
                self.sp_on = True
                left = random.random() < 0.5
                sp = 26.0 + 3.0 * min(self.level, 8)
                self.sp_x = -10.0 if left else float(SW + 1)
                self.sp_vx = sp if left else -sp
                self.sp_y = float(TOP + ZONE * CELL + random.randint(0, 3 * CELL))
                self.sp_vy = 28.0
                self.sp_turn = 0.4
                self.spider.hidden = False
            return
        self.sp_turn -= dt
        if self.sp_turn <= 0:
            self.sp_turn = 0.25 + random.random() * 0.5
            self.sp_vy = random.choice((-34.0, -14.0, 14.0, 34.0))
        self.sp_x += self.sp_vx * dt
        self.sp_y += self.sp_vy * dt
        ymin = float(TOP + ZONE * CELL)
        ymax = float(TOP + ROWS * CELL - 7)
        if self.sp_y < ymin:
            self.sp_y = ymin
            self.sp_vy = abs(self.sp_vy)
        elif self.sp_y > ymax:
            self.sp_y = ymax
            self.sp_vy = -abs(self.sp_vy)
        if self.sp_x < -12 or self.sp_x > SW + 3:
            self._kill_spider(False)
            return
        # it nibbles mushrooms it crawls over
        c = (int(self.sp_x) + 4) // CELL
        r = (int(self.sp_y) - TOP + 3) // CELL
        if 0 <= c < COLS and 0 <= r < ROWS and self.mush[r * COLS + c] > 0:
            if random.random() < 0.12:
                self._set_m(r * COLS + c, 0)
        self.spider.x = int(self.sp_x)
        self.spider.y = int(self.sp_y)
        self.spider[0] = int(self.clock * 10) & 1

    def _kill_spider(self, shot):
        if shot:
            dx = self.sp_x + 4 - self.px - 4
            dy = self.sp_y - self.py
            d = dx * dx + dy * dy
            pts = 900 if d < 24 * 24 else (600 if d < 48 * 48 else 300)
            self.add_score(pts)
            self._sparks(self.sp_x + 4, self.sp_y + 3, 8, 50, gfx.RED)
            self.sound.play("boom")
        self.sp_on = False
        self.spider.hidden = True
        self.sp_t = 6.0 + random.random() * 6.0

    def _update_flea(self, dt):
        if not self.fl_on:
            self.fl_t -= dt
            if self.fl_t <= 0:
                low = 0
                for i in range(3 * COLS, COLS * ROWS):
                    if self.mush[i]:
                        low += 1
                if low < 16:
                    self.fl_on = True
                    self.fl_x = float(random.randint(0, COLS - 1) * CELL + 1)
                    self.fl_y = float(TOP - 6)
                    self.fl_vy = 50.0 + 5.0 * min(self.level, 8)
                    self.flea.hidden = False
                else:
                    self.fl_t = 3.0
            return
        old = int(self.fl_y - TOP) // CELL
        self.fl_y += self.fl_vy * dt
        new = int(self.fl_y - TOP) // CELL
        if new != old and 1 <= new < ROWS - 1 and random.random() < 0.35:
            c = (int(self.fl_x) + 2) // CELL
            if self.mush[new * COLS + c] == 0:
                self._grow(c, new)
        if self.fl_y > TOP + ROWS * CELL:
            self._kill_flea(False)
            return
        self.flea.x = int(self.fl_x)
        self.flea.y = int(self.fl_y)

    def _kill_flea(self, shot):
        if shot:
            self.add_score(200)
            self._sparks(self.fl_x + 3, self.fl_y + 3, 6, 45, gfx.CYAN)
            self.sound.play("boom")
        self.fl_on = False
        self.flea.hidden = True
        self.fl_t = 7.0 + random.random() * 6.0

    # --- player ------------------------------------------------------------
    def _control(self, dt):
        inp = self.input
        nx = self.px + inp.x * PLAYER_SPEED * dt
        ny = self.py + inp.y * PLAYER_SPEED * dt
        if nx < 0.0:
            nx = 0.0
        elif nx > SW - 8.0:
            nx = SW - 8.0
        ymin = float(TOP + ZONE * CELL)
        ymax = float(TOP + ROWS * CELL - 8)
        if ny < ymin:
            ny = ymin
        elif ny > ymax:
            ny = ymax
        stuck = self._blocked(self.px, self.py)
        if nx != self.px and (stuck or not self._blocked(nx, self.py)):
            self.px = nx
        if ny != self.py and (stuck or not self._blocked(self.px, ny)):
            self.py = ny
        self._draw_player()
        self.fire_t -= dt
        if (inp.held[A] or inp.held[B]) and self.fire_t <= 0:
            for i in range(MAX_BUL):
                if not self.b_on[i]:
                    self.b_on[i] = True
                    self.b_x[i] = self.px + 3
                    self.b_y[i] = self.py - 2
                    self.bul[i].hidden = False
                    self.fire_t = FIRE_GAP
                    self.sound.play("shoot")
                    break

    def _update_bullets(self, dt):
        for i in range(MAX_BUL):
            if not self.b_on[i]:
                continue
            dist = BULLET_SPEED * dt
            steps = int(dist / 4) + 1
            stp = dist / steps
            hit = False
            for _ in range(steps):
                self.b_y[i] -= stp
                if self._bullet_hit(i):
                    hit = True
                    break
            if hit or self.b_y[i] < TOP - 5:
                self.b_on[i] = False
                self.bul[i].hidden = True
            else:
                self.bul[i].x = int(self.b_x[i])
                self.bul[i].y = int(self.b_y[i])

    def _bullet_hit(self, i):
        bx = self.b_x[i] + 1
        by = self.b_y[i]
        # mushrooms
        c = int(bx) // CELL
        r = int(by - TOP) // CELL
        if by >= TOP and 0 <= c < COLS and 0 <= r < ROWS:
            k = r * COLS + c
            if self.mush[k] > 0:
                self._set_m(k, self.mush[k] - 1)
                self.add_score(1)
                self._sparks(bx, by, 2, 30, gfx.MAGENTA)
                return True
        # grub
        for j in range(MAX_SEG):
            if self.s_on[j]:
                if self.s_x[j] <= bx < self.s_x[j] + 8 and self.s_y[j] <= by < self.s_y[j] + 8:
                    head = self.s_prev[j] < 0
                    self._kill_seg(j, 100 if head else 10, gfx.ORANGE if head else gfx.GREEN)
                    return True
        if self.sp_on:
            if self.sp_x <= bx < self.sp_x + 9 and self.sp_y <= by < self.sp_y + 7:
                self._kill_spider(True)
                return True
        if self.fl_on:
            if self.fl_x <= bx < self.fl_x + 6 and self.fl_y <= by < self.fl_y + 7:
                self._kill_flea(True)
                return True
        return False

    def _player_hit(self):
        px = self.px + 4
        py = self.py + 4
        for j in range(MAX_SEG):
            if self.s_on[j]:
                if abs(self.s_x[j] + 4 - px) < 6 and abs(self.s_y[j] + 4 - py) < 6:
                    return True
        if self.sp_on:
            if abs(self.sp_x + 4.5 - px) < 7 and abs(self.sp_y + 3.5 - py) < 6:
                return True
        if self.fl_on:
            if abs(self.fl_x + 3 - px) < 5 and abs(self.fl_y + 3.5 - py) < 6:
                return True
        return False

    def _die(self):
        self.alive = False
        self.pl.hidden = True
        self._sparks(self.px + 4, self.py + 4, NPART, 60, gfx.CYAN)
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self.sound.play("die")
        self.lights.flash((255, 40, 20), 0.5)
        for i in range(MAX_BUL):
            self.b_on[i] = False
            self.bul[i].hidden = True
        self.state = "dying"
        self.timer = 0.0

    # --- main update -------------------------------------------------------
    def update(self, dt):
        self.clock += dt
        st = self.state
        if st == "ready":
            self.timer += dt
            self._control(dt)
            self._update_bullets(dt)
            if self.timer > 1.3:
                self.banner.hidden = True
                self.state = "play"
        elif st == "play":
            self._control(dt)
            self._update_bullets(dt)
            self._move_segs(dt)
            self._update_spider(dt)
            self._update_flea(dt)
            if self.invuln > 0:
                self.invuln -= dt
                self.pl.hidden = (int(self.invuln * 10) & 1) == 0 and self.invuln > 0
            elif self._player_hit():
                self._die()
            if self.state == "play" and self._segs_left() == 0:
                self.state = "clear"
                self.timer = 0.0
                if self.sp_on:
                    self._kill_spider(False)
                if self.fl_on:
                    self._kill_flea(False)
                self._show_banner("WELL DONE!")
        elif st == "dying":
            self.timer += dt
            if self.timer > 1.0:
                if self.lives <= 0:
                    self._game_over()
                else:
                    if self.sp_on:
                        self._kill_spider(False)
                    if self.fl_on:
                        self._kill_flea(False)
                    self.heal_i = 0
                    self.state = "heal"
        elif st == "heal":
            # damaged mushrooms grow back one at a time, 5 points each
            while self.heal_i < COLS * ROWS:
                i = self.heal_i
                self.heal_i += 1
                if 0 < self.mush[i] < 4:
                    self._set_m(i, 4)
                    self.add_score(5)
                    break
            if self.heal_i >= COLS * ROWS:
                self._spawn_wave()
                self._place_player()
                self._show_banner("READY!")
                self.state = "ready"
                self.timer = 0.0
        elif st == "clear":
            self.timer += dt
            self._control(dt)
            self._update_bullets(dt)
            if self.timer > 1.4:
                self.level += 1
                self.level_text.set("LV %d" % self.level)
                self._seed_mushrooms(4)
                self._spawn_wave()
                self._show_banner("LEVEL %d" % self.level)
                self.state = "ready"
                self.timer = 0.0
        elif st == "over":
            self.timer += dt
            self._move_segs(dt)
            self._update_spider(dt)
            if self.timer > 0.8:
                inp = self.input
                if inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]:
                    self.quit()
        self._update_sparks(dt)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner)
