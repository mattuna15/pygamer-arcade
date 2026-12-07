"""Busy Bar bot game, screenshots and rule checks."""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, B
import games.busybar as G

DT = 1 / 30
MID, LO, HI = 32768, 0, 65535


def shot(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_busybar_%s.png' % name)


def check(g):
    assert 0 <= g.lane < G.LANES and G.FAR_X <= g.px <= G.HOME_X
    for c in g.customers:
        if c.state:
            assert G.DOOR_X - 1 <= c.x <= G.END_X + 3, c.x
    for i in range(G.LANES):
        assert sum(1 for c in g.customers if c.state and c.lane == i) <= G.PER_BAR


def new_game(a):
    fakes.KEYQ.clear()
    fakes.JOY[0] = fakes.JOY[1] = MID
    g = G.Game(a)
    g.setup()
    g.at_start = False
    g.on_start()
    a.input.held[:] = [False] * 4
    return g


def step(g, dt=DT):
    g.input.update(dt)
    g.update(dt)


def ready(g):
    while g.state == 'ready':
        step(g)


# --- the bot ------------------------------------------------------------------
class Bot:
    def __init__(self):
        self.a = False
        self.full = False

    def hold(self, on):
        if on != self.a:
            self.a = on
            (fakes.press if on else fakes.release)(A)

    def wanted(self, g):
        """(lane, x) to be at, and whether to pour once there."""
        back = [e for e in g.empties if e.on]
        if back:
            e = max(back, key=lambda e: e.x)
            if (G.HOME_X - e.x) / g.glass_speed < 1.6:
                return e.lane, G.HOME_X, False
        need = []
        for i in range(G.LANES):
            walking = [c.x for c in g.customers if c.state == G.WALK and c.lane == i]
            flying = sum(1 for m in g.mugs if m.on and m.lane == i)
            if len(walking) > flying:
                need.append((sorted(walking, reverse=True)[flying], i))
        if need:
            return max(need)[1], G.HOME_X, True
        if g.tip.on:
            return g.tip.lane, g.tip.x, False
        if back:
            return max(back, key=lambda e: e.x).lane, G.HOME_X, False
        return g.lane, G.HOME_X, False

    def drive(self, g, n):
        fakes.JOY[0] = fakes.JOY[1] = MID
        if g.state != 'play':
            self.hold(False)
            return
        if g.bell and any(c.state == G.WALK and c.x > 100 for c in g.customers):
            fakes.press(B); fakes.release(B)
        lane, x, pour = self.wanted(g)
        if lane != g.lane:
            self.hold(False)
            g.fill = 0                      # moving off tips the glass away
            if n % 4 < 2:
                fakes.JOY[1] = LO if (g.lane - lane) % G.LANES <= 2 else HI
        elif pour:
            self.hold(g.fill < G.FILL_TIME)
        else:
            self.hold(False)
            if x < g.px - 3:
                fakes.JOY[0] = LO
            elif x > g.px + 3:
                fakes.JOY[0] = HI


a = Arcade()
random.seed(3)
g = new_game(a)
g.banner.set("BUSY BAR", "HOLD A: POUR", "B: RING THE BELL", cy=42)
shot(g, 'title')
bot = Bot()
shots, causes, best = set(), [], 1
was = g.state
returned, live = 0, 0
for n in range(30 * 600):
    bot.drive(g, n)
    step(g, random.choice((DT, DT, 0.05)))
    check(g)
    now = sum(e.on for e in g.empties)
    returned += max(0, now - live); live = now
    if g.state == 'crash' and was != 'crash':
        causes.append((g.level, g.cause))
    was = g.state
    best = max(best, g.level)
    for name, want in (('play', n > 200 and g.state == 'play' and any(e.on for e in g.empties)),
                       ('tip', g.tip.on and g.state == 'play'),
                       ('pour', g.state == 'play' and g.fill >= G.FILL_TIME),
                       ('crash', g.state == 'crash'), ('clear', g.state == 'clear')):
        if want and name not in shots:
            shots.add(name); shot(g, name)
    if g.ended or g.level >= 9:
        break
print('bot: frames=%d level=%d score=%d lives=%d crashes=%s' % (n, best, g.score, g.lives, causes))
assert best >= 4, 'bot should get through three rounds'
print(sorted(shots), 'glasses sent back: %d' % returned)
for need in ('play', 'pour', 'tip', 'clear'):
    assert need in shots, need
assert returned > 10, 'empties should be a real part of the game'

# --- each way of losing a life ------------------------------------------------
fakes.KEYQ.clear()
for why in ('SPLOSH!', 'SMASH!', 'TOO SLOW!'):
    g = new_game(a); ready(g); g.spawn_t = 999
    if why == 'SPLOSH!':
        g._serve()
    elif why == 'SMASH!':
        g.empties[0].start(3, 120.0); g.to_come = 1
    else:
        g.customers[0].enter(2, 0); g.customers[0].x = G.END_X - 1.0
    for _ in range(90):
        step(g)
        if g.state == 'crash':
            break
    assert g.state == 'crash' and g.cause == why and g.lives == 2, (why, g.state, g.lives)
    before = g.to_come + sum(1 for c in g.customers if c.state)
    while g.state != 'play':
        step(g)
    assert g.to_come + sum(1 for c in g.customers if c.state) == before and g.lives == 2
    print('lose', why, 'OK')

# a short pour serves nothing; a full one serves on release
g = new_game(a); ready(g); g.spawn_t = 999
for secs, served in ((0.2, 0), (0.6, 1)):
    fakes.press(A)
    for _ in range(int(secs / DT)):
        step(g)
    fakes.release(A); step(g)
    assert sum(m.on for m in g.mugs) == served, (secs, served)

# a glass caught further down the bar, and the bell
g = new_game(a); ready(g); g.spawn_t = 999; g.to_come = 1
g.empties[0].start(g.lane, 40.0); fakes.JOY[0] = LO
for _ in range(60):
    step(g)
    if not g.empties[0].on:
        break
assert g.state == 'play' and g.score == 100 and g.px < G.HOME_X
fakes.JOY[0] = MID
g.customers[0].enter(0, 1); g.customers[0].x = 90.0; g.customers[0].spot = 0
fakes.press(B); step(g); fakes.release(B)
assert not g.bell and g.customers[0].x < 52
fakes.press(B); step(g); fakes.release(B)
assert g.customers[0].x > 49

# the bell reaches everybody: walking, sliding back or drinking
for state in (G.WALK, G.PUSHED, G.DRINKING):
    for start in (100.0, 30.0):
        g = new_game(a); ready(g); g.spawn_t = 999; g.to_come = 1
        c = g.customers[0]; c.enter(0, 1); c.x = start; c.spot = 0
        c.state = state; c.t = {G.WALK: 0.0, G.PUSHED: 10.0, G.DRINKING: 0.3}[state]
        fakes.press(B); step(g); fakes.release(B)
        for _ in range(45):
            step(g)
            if c.state == G.WALK:
                break
        if start < G.BELL_PUSH:
            assert c.state == 0 and not any(e.on for e in g.empties), ('bell: not home', state, c.x)
        else:
            assert c.x <= start - G.BELL_PUSH + 2, ('bell missed', state, c.x)
print('bell OK')

# doing nothing ends in GAME OVER
g = new_game(a)
for n in range(30 * 120):
    step(g)
    check(g)
    if g.ended:
        break
assert g.ended and g.lives == 0
shot(g, 'over')
print('busy bar OK')
