# PINBALL WIZARD - the physics: balls, walls, bumpers and flippers.
# A ball is moved in several small sub-steps per frame, never more than STEP
# pixels at a time, so it cannot pass through a flipper or a wall.
import math
from games.pin_data import (XL, XR, TOP, AR, ALX, ARX, AY, DIV, FLOOR, LANE_X, R, DRAIN, G,
                            VMAX, E_WALL, E_FLIP, STEP, FL_X, FL_Y, FL_L, FL_RP, FL_RT,
                            FL_REST, FL_UP, FL_SPEED_UP, FL_SPEED_DN, BUMPERS, BUMP_KICK,
                            BUMP_E, STARS, STAR_KICK, POT_X, POT_Y, POT_CATCH, LANE_L,
                            LANE_W, LANE_N, LANE_Y, MX2, WALLS)

OFF, LANE, PLAY, POT = 0, 1, 2, 3          # what a ball is doing
# what happened (event kind, number)
E_BUMP, E_SLING, E_STAR, E_LANE, E_POT, E_DRAIN, E_LAUNCH = 0, 1, 2, 3, 4, 5, 6

_sqrt = math.sqrt
_rad = math.pi / 180.0
REST = FL_REST * _rad
UPA = FL_UP * _rad


class Ball:
    def __init__(self, sprite):
        self.spr = sprite
        self.mode = OFF
        self.x = self.y = self.vx = self.vy = 0.0
        self.t = 0.0           # how long it has waited in the cauldron
        self.still = 0.0       # how long it has hardly moved
        self.ax = self.ay = 0.0
        self.lane = -1
        self.age = 0.0         # seconds since it was launched


class Flipper:
    def __init__(self, px, sx):
        self.px = px
        self.py = FL_Y
        self.sx = sx           # +1 for the left flipper, -1 for the right one
        self.a = REST
        self.w = 0.0
        self.up = False
        self.frame = 0
        self._aim()

    def _aim(self):
        a = self.a
        self.c = math.cos(a)
        self.s = math.sin(a)
        self.tx = self.px + self.sx * FL_L * self.c
        self.ty = self.py + FL_L * self.s

    def move(self, h):
        goal = UPA if self.up else REST
        d = goal - self.a
        if d == 0:
            self.w = 0.0
            return
        step = (FL_SPEED_UP if self.up else FL_SPEED_DN) * h
        if abs(d) <= step:
            self.w = d / h
            self.a = goal
        else:
            self.w = step / h if d > 0 else -step / h
            self.a += step if d > 0 else -step
        self._aim()


def _walls():
    out = []
    for x1, y1, x2, y2, sr, kick in WALLS:
        dx = x2 - x1
        dy = y2 - y1
        n = math.sqrt(dx * dx + dy * dy)
        nx = dy / n
        ny = -dx / n
        if kick > 0 and nx * (MX2 / 2 - x1) + ny * (60 - y1) < 0:
            nx = -nx           # a slingshot kicks towards the middle of the table
            ny = -ny
        if kick < 0 and ny > 0:
            nx = -nx           # the gate's solid side is the upper one
            ny = -ny
        out.append((x1, y1, dx, dy, dx * dx + dy * dy, sr, kick, nx, ny,
                    min(x1, x2) - sr, min(y1, y2) - sr, max(x1, x2) + sr, max(y1, y2) + sr))
    return out


class Physics:
    def __init__(self):
        self.walls = _walls()
        self.left = Flipper(FL_X, 1)
        self.right = Flipper(MX2 - FL_X, -1)
        self.events = []
        self.pen = 0.0         # deepest a ball has pushed into a flipper (the tests read it)

    def flippers(self, left_up, right_up):
        self.left.up = left_up
        self.right.up = right_up

    def step(self, dt, balls):
        """Advance every ball by dt seconds. Events collect in self.events."""
        sp = 0.0
        low = False
        for b in balls:
            if b.mode == PLAY:
                v = _sqrt(b.vx * b.vx + b.vy * b.vy) + G * dt
                if v > sp:
                    sp = v
                if b.y > FL_Y - 24:
                    low = True
        lf = self.left
        rf = self.right
        if low and (lf.a != (UPA if lf.up else REST) or rf.a != (UPA if rf.up else REST)):
            sp += FL_SPEED_UP * FL_L      # a swinging flipper and a ball can meet head on
        n = int(sp * dt / STEP) + 1
        if n > 12:
            n = 12
        h = dt / n
        near = []
        for b in balls:
            if b.mode != PLAY:
                continue
            m = (_sqrt(b.vx * b.vx + b.vy * b.vy) + G * dt) * dt + R + 2
            near.append([w for w in self.walls
                         if w[9] < b.x + m and w[11] > b.x - m and w[10] < b.y + m
                         and w[12] > b.y - m])
        for _ in range(n):
            lf.move(h)
            rf.move(h)
            k = 0
            for b in balls:
                if b.mode == PLAY:
                    self._sub(b, h, near[k])
                    k += 1
        for f in (lf, rf):
            # the flipper picture: the nearest of its drawn angles
            f.frame = int((REST - f.a) / (REST - UPA) * 5 + 0.5)

    def _sub(self, b, h, near):
        ev = self.events
        vx = b.vx
        vy = b.vy + G * h
        x = b.x + vx * h
        y = b.y + vy * h
        # the walls of the table
        if x < XL + R:
            x = XL + R
            if vx < 0:
                vx = -vx * E_WALL
        elif x > XR - R:
            x = XR - R
            if vx > 0:
                vx = -vx * E_WALL
        if y < TOP + R:
            y = TOP + R
            if vy < 0:
                vy = -vy * E_WALL
        if y < AY and (x < ALX or x > ARX):
            cx = ALX if x < ALX else ARX
            dx = cx - x
            dy = AY - y
            d2 = dx * dx + dy * dy
            lim = AR - R
            if d2 > lim * lim:
                d = _sqrt(d2)
                nx = dx / d
                ny = dy / d
                x = cx - nx * lim
                y = AY - ny * lim
                vn = vx * nx + vy * ny
                if vn < 0:
                    vx -= (1 + 0.25) * vn * nx
                    vy -= (1 + 0.25) * vn * ny
        # the plunger lane floor
        if x > DIV and y > FLOOR - R:
            y = FLOOR - R
            if vy > 0:
                vy = -vy * 0.2
            if -25 < vy < 25 and b.mode == PLAY:
                b.mode = LANE
                b.x = LANE_X
                b.y = FLOOR - R
                b.vx = b.vy = 0.0
                return
        # lines
        for w in near:
            x1, y1, dx, dy, l2, sr, kick, nx0, ny0 = w[:9]
            t = ((x - x1) * dx + (y - y1) * dy) / l2
            if t < 0:
                t = 0.0
            elif t > 1:
                t = 1.0
            ex = x - x1 - t * dx
            ey = y - y1 - t * dy
            if kick < 0:
                if ex * nx0 + ey * ny0 < 0:
                    continue       # below the gate: a rising ball is let through
                kick = 0
            rr = R + sr
            d2 = ex * ex + ey * ey
            if d2 < rr * rr:
                if d2 < 1e-6:
                    nx = nx0
                    ny = ny0
                    d = 0.0
                else:
                    d = _sqrt(d2)
                    nx = ex / d
                    ny = ey / d
                x += nx * (rr - d)
                y += ny * (rr - d)
                vn = vx * nx + vy * ny
                if vn < 0:
                    e = E_WALL if vn < -30 else 0.0
                    vx -= (1 + e) * vn * nx
                    vy -= (1 + e) * vn * ny
                    if kick and vn < -12 and nx * nx0 + ny * ny0 > 0.3:
                        vx += kick * nx
                        vy += kick * ny
                        ev.append((E_SLING, 0 if x1 < 75 else 1))
        # bumpers and stars
        i = 0
        for bx, by, br in BUMPERS:
            dx = x - bx
            dy = y - by
            rr = br + R
            d2 = dx * dx + dy * dy
            if d2 < rr * rr:
                d = _sqrt(d2) if d2 > 1e-6 else 0.01
                nx = dx / d
                ny = dy / d
                x = bx + nx * rr
                y = by + ny * rr
                vn = vx * nx + vy * ny
                if vn < 0:
                    vx -= (1 + BUMP_E) * vn * nx
                    vy -= (1 + BUMP_E) * vn * ny
                if vn < 0 or d2 < rr * rr * 0.8:
                    vx += BUMP_KICK * nx
                    vy += BUMP_KICK * ny
                    ev.append((E_BUMP, i))
            i += 1
        i = 0
        for bx, by, br in STARS:
            dx = x - bx
            dy = y - by
            rr = br + R
            d2 = dx * dx + dy * dy
            if d2 < rr * rr:
                d = _sqrt(d2) if d2 > 1e-6 else 0.01
                nx = dx / d
                ny = dy / d
                x = bx + nx * rr
                y = by + ny * rr
                vn = vx * nx + vy * ny
                if vn < 0:
                    vx -= 1.5 * vn * nx
                    vy -= 1.5 * vn * ny
                    vx += STAR_KICK * nx
                    vy += STAR_KICK * ny
                    ev.append((E_STAR, i))
            i += 1
        # flippers
        for f in (self.left, self.right):
            if y > f.py - 14:
                vx, vy, x, y = self._flip(f, x, y, vx, vy)
        sp2 = vx * vx + vy * vy
        if sp2 > VMAX * VMAX:
            k = VMAX / _sqrt(sp2)
            vx *= k
            vy *= k
        # the cauldron, the lanes, the drain
        dx = x - POT_X
        dy = y - POT_Y
        if dx * dx + dy * dy < POT_CATCH * POT_CATCH and sp2 < 260 * 260:
            b.mode = POT
            b.t = 0.0
            b.x = POT_X
            b.y = POT_Y
            b.vx = b.vy = 0.0
            ev.append((E_POT, 0))
            return
        if y < LANE_Y:
            i = int((x - LANE_L) / LANE_W)
            if LANE_L < x < LANE_L + LANE_W * LANE_N and i != b.lane:
                b.lane = i
                ev.append((E_LANE, i))
        elif y > LANE_Y + 3:
            b.lane = -1
        if y > DRAIN:
            b.mode = OFF
            ev.append((E_DRAIN, 0))
        b.x = x
        b.y = y
        b.vx = vx
        b.vy = vy

    def _flip(self, f, x, y, vx, vy):
        px = f.px
        py = f.py
        dx = f.tx - px
        dy = f.ty - py
        t = ((x - px) * dx + (y - py) * dy) / (FL_L * FL_L)
        if t < 0:
            t = 0.0
        elif t > 1:
            t = 1.0
        ex = x - px - t * dx
        ey = y - py - t * dy
        rr = R + FL_RP + (FL_RT - FL_RP) * t
        d2 = ex * ex + ey * ey
        if d2 >= rr * rr:
            return vx, vy, x, y
        d = _sqrt(d2)
        if d - rr < self.pen:
            self.pen = d - rr
        if d < 1e-4:
            nx = 0.0
            ny = -1.0
            d = 0.0
        else:
            nx = ex / d
            ny = ey / d
        x += nx * (rr - d)
        y += ny * (rr - d)
        # the speed of the flipper where the ball touches it
        s = t * FL_L * f.w
        svx = -f.sx * f.s * s
        svy = f.c * s
        vn = (vx - svx) * nx + (vy - svy) * ny
        if vn < 0:
            e = E_FLIP if vn < -35 else 0.0
            vx -= (1 + e) * vn * nx
            vy -= (1 + e) * vn * ny
        return vx, vy, x, y
