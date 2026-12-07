# Space Battle: the alien fleet - fly-in, formation, swooping dives and the
# challenge stage flights. Every path is a cubic curve.
import random
import displayio

FW = 11                  # enemy sprite size
FH = 9
BEE, FLY, BOSS = 0, 1, 2

# states
OFF, WAIT, ENTER, FORM, DIVE, RETURN, BEAMGO, BEAM, PASS = range(9)
ATTACKING = (DIVE, RETURN, BEAMGO, BEAM)

# (kind, column, row) for the 20 places in the formation
SLOTS = tuple([(BOSS, c, 0) for c in (2, 3, 4, 5)] +
              [(FLY, c, 1) for c in range(8)] +
              [(BEE, c, 2) for c in range(8)])
COL_X = 23               # x of column 0 when the fleet is centred
COL_W = 15
ROW_Y = (22, 33, 44)
SWAY = 17
BEAM_Y = 66              # a boss opens its beam from here

# points: (in formation, while attacking)
POINTS = ((50, 100), (80, 160), (150, 400))

# fly-in curves: start and two bends (the end is the enemy's own place)
ENTRIES = (
    (60, -10, -20, 60, 60, 110),
    (89, -10, 169, 60, 89, 110),
    (-12, 96, 70, 104, 100, 40),
    (161, 96, 80, 104, 50, 40),
    (75, -10, 190, 40, -40, 80),
)
# which formation places each of the five fly-in groups fills
GROUPS = ((5, 6, 13, 14), (1, 2, 8, 9), (4, 7, 15, 16), (0, 3, 12, 17),
          (10, 11, 18, 19))

# challenge flights: start, two bends and the way out
FLIGHTS = (
    (-12, 30, 90, 0, 150, 110, -12, 100),
    (161, 30, 59, 0, -1, 110, 161, 100),
    (50, -10, 50, 150, 190, 90, 161, 20),
    (99, -10, 99, 150, -41, 90, -12, 20),
    (-12, 90, 190, 80, -40, 30, 161, 24),
)


def rules(stage):
    """(most divers, seconds between dives, dive seconds, bombs per dive,
    bomb speed)"""
    return (min(1 + (stage + 1) // 2, 7), max(0.4, 1.8 - 0.16 * stage),
            max(1.4, 2.8 - 0.14 * stage), min(1 + stage // 2, 4),
            min(62 + 5 * stage, 115))


class Enemy:
    def __init__(self, parent, bitmap, palette, i):
        self.kind, col, row = SLOTS[i]
        self.slot_x = COL_X + col * COL_W
        self.slot_y = ROW_Y[row]
        self.tg = displayio.TileGrid(bitmap, pixel_shader=palette, tile_width=FW,
                                     tile_height=FH, default_tile=self.kind * 2)
        self.tg.hidden = True
        parent.append(self.tg)
        self.state = OFF
        self.x = 0.0
        self.y = 0.0
        self.hp = 1
        self.t = 0.0             # 0..1 along the curve, or a countdown
        self.dur = 1.0
        self.path = None
        self.bombs = 0

    def place(self):
        tg = self.tg
        x = int(self.x)
        y = int(self.y)
        if tg.x != x:
            tg.x = x
        if tg.y != y:
            tg.y = y

    def gone(self):
        self.state = OFF
        self.tg.hidden = True

    def curve(self, ex, ey):
        """Move to point t of the curve that ends at (ex, ey)."""
        t = self.t if self.t < 1.0 else 1.0
        u = 1.0 - t
        a = u * u * u
        b = 3 * u * u * t
        c = 3 * u * t * t
        d = t * t * t
        p = self.path
        self.x = a * p[0] + b * p[2] + c * p[4] + d * ex
        self.y = a * p[1] + b * p[3] + c * p[5] + d * ey


class Fleet:
    def __init__(self, parent, sheet):
        self.all = [Enemy(parent, sheet[0], sheet[1], i) for i in range(len(SLOTS))]
        self.sway = 0.0
        self.sway_v = 9.0
        self.flap = 0
        self.flap_t = 0.0
        self.dive_t = 1.0
        self.challenge = False
        self.stage = 1
        self.rules = rules(1)

    def clear(self):
        for e in self.all:
            e.gone()

    def alive(self):
        return sum(1 for e in self.all if e.state != OFF)

    def arriving(self):
        return any(e.state in (WAIT, ENTER) for e in self.all)

    def new_wave(self, stage):
        self.challenge = False
        self.stage = stage
        self.rules = rules(stage)
        self.sway = 0.0
        self.dive_t = 2.2          # the first dive while others still arrive
        speed = min(1.0 + 0.07 * stage, 1.5)
        for g, places in enumerate(GROUPS):
            path = ENTRIES[(g + stage) % len(ENTRIES)]
            for n, i in enumerate(places):
                e = self.all[i]
                self._reset(e, 2 if e.kind == BOSS else 1)
                e.path = path
                e.dur = 1.5 / speed
                e.t = (g * 0.75 + n * 0.2) / speed    # wait before setting off
                e.state = WAIT

    def new_challenge(self, stage):
        self.challenge = True
        self.rules = rules(stage)
        for i, e in enumerate(self.all):
            self._reset(e, 1)
            g = i // 4
            e.path = FLIGHTS[(g + stage // 4) % len(FLIGHTS)]
            e.dur = max(2.4, 3.4 - 0.1 * stage)
            e.t = g * 2.1 + (i % 4) * 0.22
            e.state = WAIT

    def _reset(self, e, hp):
        e.hp = hp
        e.bombs = 0
        e.tg[0] = e.kind * 2 + self.flap
        e.tg.hidden = True

    def hurt(self, e):
        """One hit. Returns points if that destroyed it, else 0."""
        e.hp -= 1
        if e.hp > 0:
            e.tg[0] = 6 + self.flap
            return 0
        points = POINTS[e.kind][0 if e.state == FORM else 1]
        e.gone()
        return points

    def go_home(self, e):
        e.state = RETURN
        e.bombs = 0

    def _dive(self, e, target, beam):
        side = -1.0 if e.x + FW / 2 < 80 else 1.0
        x = e.x
        y = e.y
        if beam:
            tx = min(max(target - FW / 2, 14.0), 135.0)
            e.path = (x, y, x + side * 26, y - 22, tx + side * 20, 30.0)
            e.dur = 1.8
            e.t = 0.0
            e.state = BEAMGO
            e.bombs = 0
            self.beam_x = tx
            return
        wide = 40 if e.kind == FLY else 22
        e.path = (x, y, x + side * 30, y - 24, target - side * wide, 84.0)
        e.end_x = min(max(target - FW / 2 + side * wide * 0.6, 2.0), 147.0)
        e.dur = self.rules[2] * (1.15 if e.kind == BOSS else 1.0)
        e.t = 0.0
        e.bombs = self.rules[3]
        e.state = DIVE

    def _pick_diver(self, game):
        beam = game.beam
        if beam.holder is not None and beam.holder.state == FORM and random.random() < 0.6:
            self._dive(beam.holder, game.ship_x, False)   # give you a rescue chance
            return True
        ready = [e for e in self.all if e.state == FORM]
        if not ready:
            return False
        e = ready[random.randrange(len(ready))]
        wants_beam = False
        if beam.available(game):
            bosses = [b for b in ready if b.kind == BOSS]
            if bosses and random.random() < 0.3:
                e = bosses[random.randrange(len(bosses))]
                wants_beam = True
        self._dive(e, game.ship_x, wants_beam)
        return wants_beam

    def update(self, dt, game):
        self.sway += self.sway_v * dt
        if self.sway > SWAY:
            self.sway = SWAY
            self.sway_v = -abs(self.sway_v)
        elif self.sway < -SWAY:
            self.sway = -SWAY
            self.sway_v = abs(self.sway_v)
        sway = int(self.sway)
        self.flap_t += dt
        flapped = self.flap_t >= 0.28
        if flapped:
            self.flap_t = 0.0
            self.flap ^= 1
        attacking = 0
        for e in self.all:
            s = e.state
            if s == OFF:
                continue
            if s == WAIT:
                e.t -= dt
                if e.t <= 0:
                    e.t = 0.0
                    e.state = ENTER if not self.challenge else PASS
                    e.x = float(e.path[0])
                    e.y = float(e.path[1])
                    e.place()
                    e.tg.hidden = False
                continue
            if flapped:
                e.tg[0] = (6 if e.kind == BOSS and e.hp == 1 and not self.challenge
                           else e.kind * 2) + self.flap
            home_x = e.slot_x + sway
            if s == FORM:
                e.x = home_x
                e.y = e.slot_y
            elif s == ENTER:
                e.t += dt / e.dur
                e.curve(home_x, e.slot_y)
                # from stage 2 they shoot as they arrive
                if (self.stage >= 2 and 30 < e.y < 80
                        and random.random() < dt * min(0.08 * self.stage, 0.6)):
                    game.drop_bomb(e.x + 4, e.y + FH, self.rules[4])
                if e.t >= 1.0:
                    e.state = FORM
            elif s == PASS:
                e.t += dt / e.dur
                e.curve(e.path[6], e.path[7])
                if e.t >= 1.0:
                    e.gone()
            elif s == DIVE:
                attacking += 1
                e.t += dt / e.dur
                e.curve(e.end_x, 132)
                # drop bombs on the way down
                if e.bombs and e.y > 40 and e.y < 90 and random.random() < dt * 6:
                    e.bombs -= 1
                    game.drop_bomb(e.x + 4, e.y + FH, self.rules[4])
                if e.t >= 1.0:
                    e.y = -float(FH)       # off the bottom: come back over the top
                    e.x = float(home_x)
                    self.go_home(e)
            elif s == RETURN:
                attacking += 1
                dx = home_x - e.x
                dy = e.slot_y - e.y
                dist = abs(dx) + abs(dy)
                step = 70.0 * dt
                if dist <= step + 1:
                    e.x = home_x
                    e.y = e.slot_y
                    e.state = FORM
                else:
                    e.x += dx * step / dist
                    e.y += dy * step / dist
            elif s == BEAMGO:
                attacking += 1
                e.t += dt / e.dur
                e.curve(self.beam_x, BEAM_Y)
                if e.t >= 1.0:
                    e.state = BEAM
                    game.beam.open(e)
            else:                          # BEAM: space_beam says when to leave
                attacking += 1
            e.place()
        if self.challenge or not game.attack_ok():
            return
        self.dive_t -= dt
        most = self.rules[0]
        if self.arriving():                # only a few while others fly in
            most = min(1 + self.stage // 4, most)
        if self.dive_t <= 0 and attacking < most:
            self.dive_t = self.rules[1] * (0.6 + random.random() * 0.8)
            if self.alive() <= 3:
                self.dive_t *= 0.5         # the last few get restless
            if self._pick_diver(game):
                self.dive_t = 2.5          # leave the tractor beam to itself
