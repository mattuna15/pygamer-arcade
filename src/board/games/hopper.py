# MOON HOPPER - set the lander down on a pad (lunar lander style, original art).
# Joystick left/right: tilt.  Up or A: thrust.  START: pause.
# Land slowly and upright with both feet on a pad. Narrow pads pay more.
import math
import random
import displayio
import vectorio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet

SW = 160
TOP = 9                    # playfield top (below the score strip)
BOTTOM = 109               # playfield bottom (above the instrument strip)
FIELD_H = BOTTOM - TOP

THRUST = 20.0              # pixels / s / s
TURN_RATE = 100.0          # degrees / s at full stick
SAFE_VY = 12.0             # touchdown limits, pixels / s
SAFE_VX = 8.0
SAFE_TILT = 1              # frames either side of upright (15 degrees each)
BURN = 8.0                 # fuel units / s
FULL_TANK = 100.0
LOW_FUEL = 25.0
START_Y = 20.0

STEP_DEG = 15
HALF = 6                   # tilt frames each side of upright (+-90 degrees)
TILTS = 2 * HALF + 1
CELL = 17                  # lander sprite cell
MID = CELL // 2
LEG = 4                    # rows from the centre down to the feet when upright
FOOT = 5                   # columns from the centre out to the ends of the feet
SPARKS = 16
PANEL_Y = 45

PAD_MULT = (1, 2, 4)
PAD_WIDTH = (28, 21, 16)   # level 1; each level takes 2 pixels off ...
PAD_MIN = (18, 15, 13)     # ... down to these

# lander lines, relative to its centre, nose up: (x0, y0, x1, y1)
BODY = ((-2, -4, 2, -4), (-2, -4, -3, -2), (2, -4, 3, -2), (-3, -2, -3, 1),
        (3, -2, 3, 1), (-3, 1, 3, 1), (-1, -2, 1, -2))
LEGS = ((-2, 2, -4, 4), (2, 2, 4, 4), (-5, 4, -3, 4), (3, 4, 5, 4))
FLAMES = ((), ((-1, 3, 0, 6), (1, 3, 0, 6)), ((-1, 3, 0, 8), (1, 3, 0, 8), (0, 3, 0, 5)))


def level_rules(level):
    """Everything that gets harder, in one place."""
    n = level - 1
    gravity = min(7.0 + 0.7 * n, 12.0)
    fuel = max(FULL_TANK - 6.0 * n, 55.0)
    wind = min(0.6 + 0.3 * (level - 3), 2.0) if level >= 3 else 0.0
    widths = tuple(max(w - 2 * n, m) for w, m in zip(PAD_WIDTH, PAD_MIN))
    return gravity, fuel, wind, widths


def _line(bm, ox, x0, y0, x1, y1, v):
    """Bresenham line into one cell of the lander sheet."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < CELL and 0 <= y0 < CELL:
            bm[ox + x0, y0] = v
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def _lander_sheet():
    """Rotate the line art into TILTS x 3 flame frames. Returns the bitmap,
    palette and, per tilt, the lowest solid row of each column (-1 = empty)."""
    pal = displayio.Palette(4)
    pal.make_transparent(0)
    pal[1] = gfx.WHITE
    pal[2] = 0x90A0B0
    pal[3] = gfx.ORANGE
    bm = displayio.Bitmap(CELL * TILTS * len(FLAMES), CELL, 4)
    for f, flame in enumerate(FLAMES):
        for t in range(TILTS):
            a = math.radians((t - HALF) * STEP_DEG)
            ca, sa = math.cos(a), math.sin(a)
            ox = (f * TILTS + t) * CELL
            for lines, v in ((flame, 3), (LEGS, 2), (BODY, 1)):
                for x0, y0, x1, y1 in lines:
                    _line(bm, ox,
                          MID + int(round(x0 * ca - y0 * sa)), MID + int(round(x0 * sa + y0 * ca)),
                          MID + int(round(x1 * ca - y1 * sa)), MID + int(round(x1 * sa + y1 * ca)),
                          v)
    bottoms = []
    for t in range(TILTS):
        low = []
        for x in range(CELL):
            found = -1
            for y in range(CELL - 1, -1, -1):
                if bm[t * CELL + x, y]:      # frames without flame
                    found = y - MID
                    break
            low.append(found)
        bottoms.append(low)
    return bm, pal, bottoms


class Game(Game):
    ID = "hopper"
    TITLE = "MOON HOPPER"
    FPS = 30

    def setup(self):
        root = self.root
        root.append(gfx.background(0x000008))
        root.append(gfx.starfield(34, 11))

        # the ground is one bitmap, redrawn only when a new level starts
        pal = displayio.Palette(4)
        pal.make_transparent(0)
        pal[1] = 0xB0B0C0          # surface
        pal[2] = gfx.YELLOW        # pads
        pal[3] = 0x404050          # rubble
        self.ground = displayio.Bitmap(SW, FIELD_H, 4)
        root.append(displayio.TileGrid(self.ground, pixel_shader=pal, x=0, y=TOP))
        self.height = bytearray(SW)     # screen y of the surface, per column
        self.pads = []                  # (first column, width, multiplier, y)
        self.pad_labels = []
        for _ in PAD_MULT:
            t = gfx.Text(0, 0, 2, gfx.YELLOW)
            root.append(t.group)
            self.pad_labels.append(t)

        bm, lpal, self.bottoms = _lander_sheet()
        self.lander = displayio.TileGrid(bm, pixel_shader=lpal, width=1, height=1,
                                         tile_width=CELL, tile_height=CELL,
                                         default_tile=HALF)
        root.append(self.lander)

        sheet = SpriteSheet([("##", "##")], {"#": gfx.ORANGE})
        hot = SpriteSheet([("##", "##")], {"#": gfx.YELLOW})
        dust = SpriteSheet([("##", "##")], {"#": gfx.WHITE})
        self.sparks = []
        for i in range(SPARKS):
            s = (sheet, hot, dust)[i % 3].sprite(0, 0, 0)
            s.hidden = True
            root.append(s)
            self.sparks.append(s)
        self.sx = [0.0] * SPARKS
        self.sy = [0.0] * SPARKS
        self.su = [0.0] * SPARKS
        self.sv = [0.0] * SPARKS

        icon = SpriteSheet([("..###..", ".#...#.", ".#...#.", ".#####.", "..#.#..",
                             ".#...#.", "##...##")], {"#": gfx.WHITE})
        self.attach_hud(Hud(root, icon, gfx.WHITE, lives_y=111, max_lives=3))
        label = gfx.Text(34, 111, 4, gfx.GREY)
        label.set("FUEL")
        root.append(label.group)
        fp = displayio.Palette(1)
        fp[0] = gfx.DARK
        root.append(vectorio.Rectangle(pixel_shader=fp, width=62, height=7, x=60, y=111))
        self.bar_pal = displayio.Palette(1)
        self.bar_pal[0] = gfx.GREEN
        self.bar = vectorio.Rectangle(pixel_shader=self.bar_pal, width=60, height=5, x=61, y=112)
        self.bar_box = displayio.Group()          # hidden when the tank is dry
        self.bar_box.append(self.bar)
        root.append(self.bar_box)
        self.level_text = gfx.Text(SW - 5 * 6 - 2, 111, 5, gfx.GREY)
        self.alt_text = gfx.Text(2, 120, 7, gfx.CYAN)
        self.vx_text = gfx.Text(60, 120, 6, gfx.GREEN)
        self.vy_text = gfx.Text(112, 120, 6, gfx.GREEN)
        self.wind_text = gfx.Text(2, 11, 7, gfx.CYAN)
        self.warn = gfx.Text.centred(11, 8, gfx.RED)
        for t in (self.level_text, self.alt_text, self.vx_text, self.vy_text,
                  self.wind_text, self.warn):
            root.append(t.group)
        self.banner = gfx.Overlay([(15, gfx.YELLOW, 1), (26, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.level = 1
        self.frame = 0
        self.timer = 0.0
        self.warn_t = 0.0
        self.hud.set_lives(self.lives)
        self._load_level()
        self.sound.play("start")

    # --- terrain ---------------------------------------------------------------
    def _load_level(self):
        self.gravity, self.tank, wind, widths = level_rules(self.level)
        self.wind = wind if random.random() < 0.5 else -wind
        self._make_terrain(widths)
        self._draw_terrain()
        self.level_text.set("LV %d" % self.level)
        self.wind_text.set("" if not self.wind else
                           ("WIND >>" if self.wind > 0 else "WIND <<"))
        self._spawn("LEVEL %d" % self.level)

    def _make_terrain(self, widths):
        """Three flat pads in random order, joined by jagged ground."""
        order = [0, 1, 2]
        for i in (2, 1):
            j = random.randrange(i + 1)
            order[i], order[j] = order[j], order[i]
        peak = max(68 - 4 * (self.level - 1), 52)      # highest the hills may reach
        self.pads = []
        slot = SW // 3
        for n in range(3):
            w = widths[order[n]]
            x = n * slot + 3 + random.randrange(slot - w - 5)
            y = random.randrange(74, 98)
            self.pads.append((x, w, PAD_MULT[order[n]], y))

        # fixed points the ground passes through: both edges, and each pad with
        # one extra flat column either side
        h = self.height
        spans = [(0, 0, random.randrange(peak, 100))]
        for x, w, _, y in self.pads:
            spans.append((x - 1, x + w, y))
        spans.append((SW - 1, SW - 1, random.randrange(peak, 100)))
        for first, last, y in spans:
            for i in range(first, last + 1):
                h[i] = y
        for k in range(len(spans) - 1):
            x0, y0 = spans[k][1], spans[k][2]
            x1, y1 = spans[k + 1][0], spans[k + 1][2]
            ax, ay = x0, y0
            while ax < x1:
                bx = ax + random.randrange(4, 9)
                if bx >= x1 - 3:
                    bx, by = x1, y1
                else:
                    by = random.randrange(peak, 104)
                for i in range(ax + 1, bx):
                    h[i] = ay + (by - ay) * (i - ax) // (bx - ax)
                if bx != x1:
                    h[bx] = by
                ax, ay = bx, by

    def _draw_terrain(self):
        bm = self.ground
        bm.fill(0)
        h = self.height
        prev = h[0]
        for x in range(SW):
            y = h[x]
            # rubble first, so it never punches holes in the surface line
            for yy in range(y + 4 + (x * 7) % 5, BOTTOM, 7):
                bm[x, yy - TOP] = 3
            bm[x, y - TOP] = 1
            # join steep slopes in whichever column is lower ground, so that no
            # pixel sits above the height used for collisions
            for yy in range(y + 1, prev):              # uphill: this column
                bm[x, yy - TOP] = 1
            for yy in range(prev + 1, y):              # downhill: the one before
                bm[x - 1, yy - TOP] = 1
            prev = y
        for n, (px, w, mult, y) in enumerate(self.pads):
            for x in range(px, px + w):
                bm[x, y - TOP] = 2
                bm[x, y - TOP + 1] = 2
                for yy in range(y + 2, min(y + 11, BOTTOM)):
                    bm[x, yy - TOP] = 0          # clear space for the label
            label = self.pad_labels[n]
            label.set("X%d" % mult)
            label.move(px + w // 2 - 5, y + 3)

    # --- states ------------------------------------------------------------------
    def _spawn(self, title):
        """Put the lander at the top, drifting inwards, and wait for A."""
        side = 1 if random.random() < 0.5 else -1
        self.x = 24.0 if side > 0 else SW - 25.0
        self.y = START_Y
        self.vx = side * random.uniform(8.0, 13.0)
        self.vy = 0.0
        self.angle = 0.0
        self.tilt = 0
        self.fuel = self.tank
        self.thrusting = False
        for s in self.sparks:
            s.hidden = True
        self.lander.hidden = False
        self.warn.set("")
        self._place(0)
        self._fuel_bar()
        self._readouts()
        self.banner.color(1, gfx.WHITE)
        self.banner.set(title, "A: GO", cy=PANEL_Y)
        self.state = "ready"
        self.timer = 0.0

    def _place(self, flame):
        s = self.lander
        s.x = int(self.x) - MID
        s.y = int(self.y) - MID
        s[0] = flame * TILTS + self.tilt + HALF

    def _fuel_bar(self):
        w = int(self.fuel * 60 / FULL_TANK + 0.999)
        if w <= 0:
            self.bar_box.hidden = True
            return
        self.bar_box.hidden = False
        if w != self.bar.width:
            self.bar.width = w
        self.bar_pal[0] = gfx.RED if self.fuel <= LOW_FUEL else gfx.GREEN

    def altitude(self):
        """Pixels between the feet and the ground straight below."""
        alt = self.height[int(self.x)] - 1 - LEG - int(self.y)
        return alt if alt > 0 else 0

    def _readouts(self):
        vx, vy = self.vx, self.vy
        self.alt_text.set("ALT %d" % self.altitude())
        self.vx_text.set("H%s%d" % ("<" if vx <= -1 else (">" if vx >= 1 else " "), int(abs(vx))))
        self.vx_text.color(gfx.GREEN if abs(vx) <= SAFE_VX else gfx.RED)
        self.vy_text.set("V%s%d" % ("-" if vy <= -1 else " ", int(abs(vy))))
        self.vy_text.color(gfx.GREEN if vy <= SAFE_VY else gfx.RED)

    # --- flying --------------------------------------------------------------------
    def _fly(self, dt):
        inp = self.input
        a = self.angle + inp.x * TURN_RATE * dt
        limit = HALF * STEP_DEG
        self.angle = max(-limit, min(limit, a))
        self.tilt = int(round(self.angle / STEP_DEG))

        self.thrusting = self.fuel > 0 and (inp.held[A] or inp.up)
        ax = self.wind
        ay = self.gravity
        if self.thrusting:
            rad = math.radians(self.tilt * STEP_DEG)   # push the way it is drawn
            ax += THRUST * math.sin(rad)
            ay -= THRUST * math.cos(rad)
            self.fuel = max(0.0, self.fuel - BURN * dt)
            self._fuel_bar()
        self.vx += ax * dt
        self.vy += ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        # the sides and the top of the sky are soft walls
        if self.x < FOOT:
            self.x = float(FOOT)
            self.vx = abs(self.vx) * 0.4
        elif self.x > SW - 1 - FOOT:
            self.x = float(SW - 1 - FOOT)
            self.vx = -abs(self.vx) * 0.4
        if self.y < TOP + 5:
            self.y = float(TOP + 5)
            if self.vy < 0:
                self.vy = 0.0

        self.frame += 1
        self._place(1 + (self.frame // 2) % 2 if self.thrusting else 0)
        self._warnings(dt)
        if self._touching():
            self._touchdown()
        elif self.frame % 3 == 0:
            self._readouts()

    def _warnings(self, dt):
        if self.fuel > LOW_FUEL:
            return
        self.warn_t += dt
        on = self.warn_t % 0.6 < 0.4
        text = "NO FUEL" if self.fuel <= 0 else "LOW FUEL"
        self.warn.set(text if on else "")

    def _touching(self):
        """Is any part of the lander at or below the ground in its column?"""
        h = self.height
        y = int(self.y)
        left = int(self.x) - MID
        low = self.bottoms[self.tilt + HALF]
        for c in range(CELL):
            b = low[c]
            if b >= 0:
                x = left + c
                if 0 <= x < SW and y + b >= h[x]:
                    return True
        return False

    def pad_under(self):
        """The pad that both feet are over, or None."""
        cx = int(self.x)
        for pad in self.pads:
            px, w = pad[0], pad[1]
            if cx - FOOT >= px - 1 and cx + FOOT <= px + w:
                return pad
        return None

    def _touchdown(self):
        pad = self.pad_under()
        if pad is None:
            why = "MISSED THE PAD"
        elif self.vy > SAFE_VY:
            why = "CAME DOWN TOO FAST"
        elif abs(self.vx) > SAFE_VX:
            why = "SLIDING SIDEWAYS"
        elif abs(self.tilt) > SAFE_TILT:
            why = "NOT UPRIGHT"
        else:
            self._landed(pad)
            return
        self._crash(why)

    def _landed(self, pad):
        mult = pad[2]
        soft = self.vy <= SAFE_VY / 2
        points = (100 + int(self.fuel) + (50 if soft else 0)) * mult
        self.y = float(pad[3] - 1 - LEG)
        self.tilt = 0
        self.angle = 0.0
        self.vx = self.vy = 0.0
        self.thrusting = False
        self._place(0)
        self._readouts()
        self.warn.set("")
        self.add_score(points)
        self.state = "landed"
        self.timer = 0.0
        self.banner.color(1, gfx.WHITE)
        self.banner.set("SOFT TOUCHDOWN!" if soft else "TOUCHDOWN!",
                        "X%d PAD  +%d" % (mult, points), cy=PANEL_Y)
        self.sound.play("bonus")
        self.lights.flash((0, 255, 80), 0.8)

    def _crash(self, why):
        self.why = why
        self.lives -= 1
        self.hud.set_lives(self.lives)
        self.thrusting = False
        self._readouts()
        self.warn.set("")
        self.lander.hidden = True
        for i in range(SPARKS):
            a = random.uniform(0.0, 6.283)
            v = random.uniform(8.0, 34.0)
            self.sx[i] = self.x
            self.sy[i] = self.y
            self.su[i] = math.cos(a) * v
            self.sv[i] = math.sin(a) * v - 12.0
            s = self.sparks[i]
            s.x = int(self.x)
            s.y = int(self.y)
            s.hidden = False
        self.state = "boom"
        self.timer = 0.0
        self.sound.play("boom")
        self.lights.flash((255, 80, 0), 0.9)

    def _update_sparks(self, dt):
        for i in range(SPARKS):
            s = self.sparks[i]
            if s.hidden:
                continue
            self.sv[i] += 30.0 * dt
            self.sx[i] += self.su[i] * dt
            self.sy[i] += self.sv[i] * dt
            x, y = int(self.sx[i]), int(self.sy[i])
            if x < 0 or x > SW - 2 or y < TOP or y > BOTTOM - 2:
                s.hidden = True
            else:
                s.x = x
                s.y = y

    def _after_boom(self):
        for s in self.sparks:
            s.hidden = True
        if self.lives <= 0:
            self._game_over()
            return
        self.timer = 0.0
        self.state = "lost"
        self.banner.color(1, gfx.RED)
        self.banner.set("CRASHED!", self.why, cy=PANEL_Y)

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.finish(self.banner, cy=PANEL_Y)

    # --- main update --------------------------------------------------------------
    def update(self, dt):
        st = self.state
        inp = self.input
        if st == "fly":
            self._fly(dt)
            return
        self.timer += dt
        if st == "ready":
            if inp.pressed[A]:
                self.banner.set("")
                self.state = "fly"
                self.sound.play("blip")
        elif st == "boom":
            self._update_sparks(dt)
            if self.timer > 1.3:
                self._after_boom()
        elif st == "lost":
            if self.timer > 2.0 or (self.timer > 0.6 and inp.pressed[A]):
                self._spawn("TRY AGAIN")
        elif st == "landed":
            if self.timer > 2.5 or (self.timer > 0.8 and inp.pressed[A]):
                self.level += 1
                self._load_level()
        elif st == "over":
            if self.timer > 0.8 and (inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]):
                self.quit()
