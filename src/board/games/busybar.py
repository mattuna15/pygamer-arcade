# BUSY BAR - four bars, thirsty regulars and not one dropped glass (original art).
# Joystick up/down: change bar.  Left/right: run along it for glasses and tips.
# A: hold to pour, let go when full.  B: ring the bell.  START: pause.
# The art lives in busybar_art.py.
import gc
import random
import sys
import displayio
import vectorio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B


def _load_art():
    """Draw every bitmap, then throw the art module away."""
    import games.busybar_art as art
    out = art.sheets()
    art = None
    del sys.modules["games.busybar_art"]
    try:
        delattr(sys.modules["games"], "busybar_art")
    except AttributeError:
        pass
    return out


gc.collect()
_ART = _load_art()

LANES = 4
LANE_Y = 10              # top of the first bar
LANE_H = 27
CUST_DY = 3              # customer and barman, from the top of their bar
MUG_DY = 10              # mugs and coins sit on the counter
COUNTER_DY = 17

DOOR_X = 4               # a customer pushed back to here has gone home
END_X = 124              # a customer who gets this far has had enough
HOME_X = 132             # the barman at the taps
FAR_X = 8                # as far down the bar as the barman can run
TAP_X = 146

MAX_CUST = 12
PER_BAR = 3
MAX_MUGS = 8
MAX_EMPTIES = 8
START_LIVES = 3
MAX_LIVES = 5
EXTRA_LIFE = 10000

FILL_TIME = 0.4          # seconds of A for a full glass
RUN_SPEED = 75.0
MUG_SPEED = 100.0
PUSH_SPEED = 70.0
DRINK_TIME = 0.5
BELL_PUSH = 40.0
STRIDE = 60.0            # newcomers hurry in to somewhere between these
SPOT_MIN = 18
SPOT_MAX = 62
MELLOW = 14              # each extra drink sends them this much further back

WALK, PUSHED, DRINKING = 1, 2, 3


def level_rules(level):
    """(customers, seconds between them, walk speed, push back, glass speed)"""
    n = level - 1
    return (min(5 + 2 * n, 18), max(1.8, 3.4 - 0.2 * n), min(6.0 + 0.8 * n, 12.0),
            max(30.0, 44.0 - 2 * n), min(26.0 + 2.5 * n, 40.0))


def lane_y(lane, dy=0):
    return LANE_Y + lane * LANE_H + dy


class Slider:
    """Something on a bar: a full mug going out or a glass coming back."""

    def __init__(self, parent, sheet, frame):
        self.tg = sheet.sprite(frame, 0, 0)
        self.tg.hidden = True
        parent.append(self.tg)
        self.on = False
        self.lane = 0
        self.x = 0.0

    def start(self, lane, x):
        self.on = True
        self.lane = lane
        self.x = x
        self.tg.x = int(x)
        self.tg.y = lane_y(lane, MUG_DY)
        self.tg.hidden = False

    def stop(self):
        self.on = False
        self.tg.hidden = True


class LifeIcon:
    """Hud shows frame 0 of a sheet; this hands it the full mug instead."""

    def __init__(self, sheet):
        self.w = sheet.w
        self.sheet = sheet

    def sprite(self, frame, x, y):
        return self.sheet.sprite(3, x, y)


class Customer:
    def __init__(self, parent, sheet):
        self.tg = sheet.sprite(0, 0, 0)
        self.tg.hidden = True
        parent.append(self.tg)
        self.state = 0           # 0 = not in the bar
        self.lane = 0
        self.kind = 0
        self.x = 0.0
        self.t = 0.0             # push distance left, or drinking time left
        self.spot = 0            # strides in this far, then ambles
        self.drinks = 0

    def enter(self, lane, kind):
        self.lane = lane
        self.kind = kind
        self.x = float(DOOR_X + 1)
        self.t = 0.0
        self.drinks = 0
        self.spot = random.randint(SPOT_MIN, SPOT_MAX)
        self.state = WALK
        self.tg[0] = kind * 3
        self.tg.x = int(self.x)
        self.tg.y = lane_y(lane, CUST_DY)
        self.tg.hidden = False

    def leave(self):
        self.state = 0
        self.tg.hidden = True


def _free(pool):
    for item in pool:
        if not item.on:
            return item
    return None


def _scenery(root):
    """Walls, doors, counters and taps: plain rectangles, drawn once."""
    def pal(colour):
        p = displayio.Palette(1)
        p[0] = colour
        return p

    def rect(p, x, y, w, h):
        root.append(vectorio.Rectangle(pixel_shader=p, width=w, height=h, x=x, y=y))

    root.append(gfx.background(0x24101C))
    door, top, front, trim = pal(0x502810), pal(0xE0A860), pal(0x8A4A20), pal(0x582810)
    brass, handle = pal(0xFFC840), pal(0xE03040)

    def counters(group):
        for i in range(LANES):
            y = lane_y(i, COUNTER_DY)
            for p, dy, h in ((top, 0, 2), (front, 2, 6), (trim, 8, 1)):
                group.append(vectorio.Rectangle(pixel_shader=p, width=152, height=h, x=6, y=y + dy))

    for i in range(LANES):
        rect(door, 0, lane_y(i, 1), 5, 24)
        rect(brass, 3, lane_y(i, 12), 1, 2)
        rect(brass, TAP_X + 7, lane_y(i, 5), 3, 12)
        rect(brass, TAP_X + 2, lane_y(i, 5), 5, 3)
        rect(handle, TAP_X + 7, lane_y(i, 1), 3, 4)
    return counters


class Game(Game):
    ID = "busybar"
    TITLE = "BUSY BAR"
    FPS = 30
    PROMPT_Y = 90

    def setup(self):
        gc.collect()
        people, barman, mugs, smash, coin = _ART
        root = self.root
        counters = _scenery(root)
        behind = displayio.Group()     # people stand behind the counters
        root.append(behind)
        self.customers = [Customer(behind, people) for _ in range(MAX_CUST)]
        self.barman = barman.sprite(0, HOME_X, 0)
        behind.append(self.barman)
        counters(root)
        self.mugs = [Slider(root, mugs, 3) for _ in range(MAX_MUGS)]
        self.empties = [Slider(root, mugs, 0) for _ in range(MAX_EMPTIES)]
        self.tip = Slider(root, coin, 0)
        self.glass = mugs.sprite(0, TAP_X, 0)       # the one being poured
        root.append(self.glass)
        self.smash = smash.sprite(0, 0, 0)
        self.smash.hidden = True
        root.append(self.smash)

        self.attach_hud(Hud(root, LifeIcon(mugs), gfx.WHITE, lives_y=121, max_lives=MAX_LIVES))
        self.level_text = gfx.Text(72, 1, 5, gfx.GREY)
        self.bell_text = gfx.Text(114, 121, 7, gfx.YELLOW)
        root.append(self.level_text.group)
        root.append(self.bell_text.group)
        self.banner = gfx.Overlay([(14, gfx.YELLOW, 1), (17, gfx.WHITE, 1), (17, gfx.GREY, 1)])
        root.append(self.banner.group)

        self.lives = START_LIVES
        self.level = 1
        self.next_extra = EXTRA_LIFE
        self.clock = 0.0
        self.hud.set_lives(self.lives)
        self._new_level()
        self.banner.set("BUSY BAR", "HOLD A: POUR", "B: RING THE BELL", cy=42)
        self.sound.play("start")

    # --- levels and lives ---------------------------------------------------------
    def _new_level(self):
        (self.to_come, self.gap, self.walk, self.push,
         self.glass_speed) = level_rules(self.level)
        self.level_text.set("LV %d" % self.level)
        self._ring_ready(True)
        self._reset_bar()

    def _reset_bar(self):
        """Clear the bars; anyone not yet sent home will be back."""
        for c in self.customers:
            if c.state:
                self.to_come += 1
                c.leave()
        for s in self.mugs + self.empties:
            s.stop()
        self.tip.stop()
        self.tip_t = 0.0
        self.smash.hidden = True
        self.lane = 1
        self.px = float(HOME_X)
        self.fill = 0.0
        self.a_down = False
        self.spawn_t = 0.0
        self.state = "ready"
        self.timer = 0.0
        self._place()

    def _ring_ready(self, ready):
        self.bell = ready
        self.bell_text.set("B: BELL" if ready else "")

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += EXTRA_LIFE
            if self.lives < MAX_LIVES:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self.lights.flash((255, 220, 0), 0.3)

    def _lose(self, why, lane, x):
        self.state = "crash"
        self.timer = 0.0
        self.cause = why
        self.lives -= 1
        self.hud.set_lives(self.lives if self.lives > 0 else 0)
        self.smash.x = int(min(max(x, 0), 150))
        self.smash.y = lane_y(lane, COUNTER_DY - 6)
        self.smash.hidden = False
        self.banner.set(why, "MIND THE GLASS!" if why != "TOO SLOW!" else "THIRSTY MOB!", cy=64)
        self.sound.play("die")
        self.lights.flash((255, 40, 20), 0.5)

    # --- the barman ----------------------------------------------------------------
    def _place(self, step=0):
        b = self.barman
        b.x = int(self.px)
        b.y = lane_y(self.lane, CUST_DY)
        b[0] = step
        g = self.glass
        g.y = lane_y(self.lane, MUG_DY)
        g[0] = min(3, int(self.fill * 3 / FILL_TIME))
        g.hidden = self.fill <= 0

    def _barman(self, dt):
        inp = self.input
        step = 0
        move = -1 if inp.dir_pressed[2] else (1 if inp.dir_pressed[3] else 0)
        if move:
            self.lane = (self.lane + move) % LANES
            self.px = float(HOME_X)
            self.fill = 0.0
        a = inp.held[A] or inp.pressed[A]
        if a:
            self.px = float(HOME_X)          # straight back to the taps
            if self.fill < FILL_TIME:
                self.fill += dt
                if self.fill >= FILL_TIME:
                    self.sound.play("blip")
        else:
            if self.a_down and self.fill >= FILL_TIME:
                self._serve()
            self.fill = 0.0                  # a part-poured glass is tipped away
            x = inp.x
            if x:
                self.px = min(float(HOME_X), max(float(FAR_X), self.px + x * RUN_SPEED * dt))
                step = int(self.clock * 8) & 1
        self.a_down = a
        self._place(step)

    def _serve(self):
        m = _free(self.mugs)
        if m:
            m.start(self.lane, float(HOME_X - 4))
            self.sound.play("shoot")

    def _ring(self):
        """B, once a round: everybody takes a big step back."""
        self._ring_ready(False)
        for c in self.customers:
            if not c.state:
                continue
            c.spot = 0
            if c.state == PUSHED:
                c.t += BELL_PUSH             # slides on that much further
                continue
            c.x -= BELL_PUSH                 # walking or drinking
            if c.x <= DOOR_X:
                self._gone_home(c)
            else:
                c.tg.x = int(c.x)
        self.sound.play("ufo")
        self.lights.flash((255, 200, 40), 0.4)

    # --- customers ------------------------------------------------------------------
    def _arrive(self, dt):
        self.spawn_t -= dt
        if self.spawn_t > 0 or self.to_come <= 0:
            return
        counts = [0] * LANES
        blocked = [False] * LANES
        free = None
        for c in self.customers:
            if c.state:
                counts[c.lane] += 1
                if c.x < DOOR_X + 18:
                    blocked[c.lane] = True
            elif free is None:
                free = c
        lanes = [i for i in range(LANES) if counts[i] < PER_BAR and not blocked[i]]
        if free is None or not lanes:
            return
        # prefer the quietest bars, so the crowd spreads out
        low = min([counts[i] for i in lanes])
        lanes = [i for i in lanes if counts[i] == low]
        free.enter(lanes[random.randint(0, len(lanes) - 1)], random.randint(0, 2))
        self.to_come -= 1
        self.spawn_t = self.gap

    def _gone_home(self, c):
        lane = c.lane
        c.leave()
        self.add_score(50)
        # now and then somebody leaves a tip on the bar
        if not self.tip.on and random.randint(0, 4) == 0:
            self.tip.start(lane, float(random.randint(30, 100)))
            self.tip_t = 7.0

    def _customers(self, dt):
        step = int(self.clock * 4) & 1
        for c in self.customers:
            s = c.state
            if not s:
                continue
            if s == WALK:
                c.x += (STRIDE if c.x < c.spot else self.walk) * dt
                if c.x >= END_X:
                    self._lose("TOO SLOW!", c.lane, c.x)
                    return
                c.tg[0] = c.kind * 3 + step
            elif s == PUSHED:
                d = PUSH_SPEED * dt
                c.x -= d
                c.t -= d
                if c.x <= DOOR_X:
                    self._gone_home(c)
                    continue
                if c.t <= 0:
                    c.state = DRINKING
                    c.t = DRINK_TIME
            else:
                c.t -= dt
                if c.t <= 0:
                    e = _free(self.empties)
                    if e:
                        e.start(c.lane, c.x + 6)
                    c.state = WALK
                    c.tg[0] = c.kind * 3
            c.tg.x = int(c.x)

    # --- glasses --------------------------------------------------------------------
    def _mugs(self, dt):
        for m in self.mugs:
            if not m.on:
                continue
            m.x -= MUG_SPEED * dt
            # the thirsty customer nearest the taps that the mug has reached
            best = None
            for c in self.customers:
                if c.state == WALK and c.lane == m.lane and c.x + 9 >= m.x and c.x <= m.x + 7:
                    if best is None or c.x > best.x:
                        best = c
            if best:
                m.stop()
                best.state = PUSHED
                best.spot = 0
                best.t = self.push + MELLOW * best.drinks
                best.drinks += 1
                best.tg[0] = best.kind * 3 + 2
                self.add_score(50)
                self.sound.play("hit")
            elif m.x <= DOOR_X:
                m.stop()
                self._lose("SPLOSH!", m.lane, DOOR_X)
                return
            else:
                m.tg.x = int(m.x)

    def _empties(self, dt):
        here = self.lane
        px = self.px
        for e in self.empties:
            if not e.on:
                continue
            e.x += self.glass_speed * dt
            if e.lane == here and e.x + 7 >= px and e.x <= px + 11:
                e.stop()
                self.add_score(100)
                self.sound.play("blip")
            elif e.x >= HOME_X + 6:
                e.stop()
                self._lose("SMASH!", e.lane, e.x)
                return
            else:
                e.tg.x = int(e.x)

    def _tip(self, dt):
        t = self.tip
        if not t.on:
            return
        self.tip_t -= dt
        if t.lane == self.lane and t.x + 7 >= self.px and t.x <= self.px + 11:
            t.stop()
            self.add_score(500)
            self.sound.play("bonus")
            self.lights.flash((255, 220, 0), 0.3)
        elif self.tip_t <= 0:
            t.stop()

    def _cleared(self):
        if self.to_come:
            return False
        for c in self.customers:
            if c.state:
                return False
        for s in self.mugs:
            if s.on:
                return False
        for s in self.empties:
            if s.on:
                return False
        return True

    # --- main loop ------------------------------------------------------------------
    def on_start(self):
        self._show_round()

    def _show_round(self):
        self.state = "ready"
        self.timer = 0.0
        self.banner.set("ROUND %d" % self.level, "GET POURING!", cy=64)

    def update(self, dt):
        self.clock += dt
        st = self.state
        if st == "play":
            self._play(dt)
            return
        self.timer += dt
        if st == "ready":
            if self.timer >= 1.2:
                self.banner.hidden = True
                self.state = "play"
                self.a_down = False
        elif st == "crash":
            if self.timer >= 1.5:
                if self.lives <= 0:
                    self.state = "over"
                    self.finish(self.banner)
                else:
                    self._reset_bar()
                    self._show_round()
        elif st == "clear":
            if self.timer >= 2.0:
                self.level += 1
                self._new_level()
                self._show_round()

    def _play(self, dt):
        if self.input.pressed[B] and self.bell:
            self._ring()
        self._barman(dt)
        self._arrive(dt)
        self._mugs(dt)
        if self.state != "play":
            return
        self._customers(dt)
        if self.state != "play":
            return
        self._empties(dt)
        if self.state != "play":
            return
        self._tip(dt)
        if self._cleared():
            bonus = 500 + 100 * self.level
            self.state = "clear"
            self.timer = 0.0
            self.tip.stop()
            self.fill = 0.0
            self._place()
            self.add_score(bonus)
            self.banner.set("LAST ORDERS!", "BONUS %d" % bonus, cy=64)
            self.sound.play("start")
            self.lights.flash((60, 255, 60), 0.5)

