"""Moon Hopper: terrain checks, an autopilot game with screenshots (landing,
crash, out of fuel, level clear), pause, game over and score saving."""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, START, SELECT
import games.hopper as G

class Done(Exception): pass
a = Arcade()
DT = 1 / 30

def png(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_hopper_%s.png' % name)

def check_terrain(g):
    widths = G.level_rules(g.level)[3]
    assert sorted(p[2] for p in g.pads) == [1, 2, 4]
    last = -1
    for px, w, mult, y in g.pads:
        assert w == widths[G.PAD_MULT.index(mult)] and w >= 2 * G.FOOT + 1
        assert px - 1 > last and px + w <= G.SW - 1, g.pads
        last = px + w
        assert all(g.height[x] == y for x in range(px - 1, px + w + 1))
        assert y + 3 + 7 <= G.BOTTOM
    assert all(G.TOP + 40 <= h < G.BOTTOM for h in g.height), (min(g.height), max(g.height))
    # what you see is what you hit: the top lit pixel of a column is its height
    solid = []
    for x in range(G.SW):
        lit = [y for y in range(G.FIELD_H) if g.ground[x, y] in (1, 2)]
        assert lit and lit[0] + G.TOP == g.height[x], ('column', x, lit[:1], g.height[x] - G.TOP)
        solid.append(lit)
    for x in range(1, G.SW):          # and the surface line has no gaps
        assert any(abs(i - j) <= 1 for i in solid[x - 1] for j in solid[x]), ('gap', x)
    # on every pad a centred, upright lander rests just clear and one pixel lower touches
    keep = (g.x, g.y, g.tilt)
    for px, w, mult, y in g.pads:
        g.tilt = 0
        g.x = float(px + w // 2); g.y = float(y - 1 - G.LEG)
        assert not g._touching() and g.pad_under()[0] == px
        g.y += 1
        assert g._touching()
    g.x, g.y, g.tilt = keep

# --- 1. terrain is valid for many seeds and levels ------------------------------
for seed in range(60):
    random.seed(seed)
    g = G.Game(a); g.setup()
    for level in (1, 2, 3, 5, 8, 20):
        g.level = level; g._load_level(); check_terrain(g)
print('terrain OK: 60 seeds x 6 levels')

# --- 2. autopilot ---------------------------------------------------------------
def pad_x(g, mult):
    px, w = [p for p in g.pads if p[2] == mult][0][:2]
    return px + w // 2, [p for p in g.pads if p[2] == mult][0][3]

def autopilot(g, mult):
    """Returns (stick x, thrust)."""
    tx, ty = pad_x(g, mult)
    err = tx - g.x
    # cruise above every hill between here and the pad, then drop straight in
    lo, hi = sorted((int(g.x), tx))
    ridge = min(g.height[max(0, lo - 8):min(G.SW, hi + 9)])
    over = abs(err) <= 2 and abs(g.vx) < 3
    want_vx = max(-14.0, min(14.0, err * 0.5))
    ax = (want_vx - g.vx) * 1.5 - g.wind
    if over:
        want_vy = max(5.0, min(16.0, (ty - g.y) * 0.4))
    else:
        want_y = ridge - 16
        want_vy = max(-10.0, min(8.0, (want_y - g.y) * 0.6))
    thrust = g.vy > want_vy
    want_ang = 0.0
    if abs(ax) > 1.0:
        want_ang = 30.0 if ax > 0 else -30.0
        if abs(ax) < 3: want_ang /= 2
        if not over: thrust = thrust or g.vy > want_vy - 4
    if ty - g.y < 12 and over: want_ang = 0.0
    d = want_ang - g.angle
    stick = max(-1.0, min(1.0, d / (G.TURN_RATE * DT)))
    return stick, thrust

def fly(g, mult, limit=4000):
    for f in range(limit):
        stick, thrust = autopilot(g, mult)
        g.input.x = stick; g.input.held[A] = thrust; g.input.pressed[A] = False
        g.update(DT)
        if g.state != 'fly':
            return f
    raise AssertionError('never came down')

def go(g):
    g.on_start()
    assert g.state == 'fly'

total = {'landed': 0, 'boom': 0}
by_level = {}
for seed in range(60):
    random.seed(seed)
    g = G.Game(a); g.setup()
    g.input.x = 0.0; g.input.y = 0.0
    g.level = 1 + seed % 8; g._load_level()
    g.tank = G.FULL_TANK * 4          # the bot is not thrifty
    g.fuel = g.tank
    go(g)
    fly(g, (1, 2, 4)[seed % 3])
    total[g.state] += 1
    r = by_level.setdefault(g.level, [0, 0]); r[0] += g.state == 'landed'; r[1] += 1
print('autopilot:', total, 'landed/tries by level', sorted(by_level.items()))
assert total['landed'] >= 40, 'levels may be unfair'

# --- 3. real game loop: land, next level, crash, run dry, game over --------------
random.seed(4)
g = G.Game(a)
shots = set(); st = {'n': 0, 'phase': 'land', 'pause_at': 0}
def shot(name):
    if name not in shots:
        shots.add(name); png(g, name)

def stick(v, up=False):
    dz = config.JOY_DEADZONE
    mag = 0 if abs(v) < 0.02 else dz + (1 - dz) * abs(v)
    fakes.JOY[0] = int(32768 + (1 if v > 0 else -1) * mag * 32767)
    fakes.JOY[1] = 0 if up else 32768

held = [False]
def button(on):
    if on != held[0]:
        held[0] = on
        (fakes.press if on else fakes.release)(A)

def hook(t):
    st['n'] += 1; n = st['n']
    ph = st['phase']
    if n == 3: shot('ready')
    if ph == 'crash' and g.level == 2 and g.at_start: shot('level2')
    if n % 30 == 0 and fakes.starting(g): return
    if g.at_start: return
    if g.state == 'lost' and n % 30 == 0:
        button(False); button(True); return
    if g.state == 'fly':
        if ph == 'land':
            s, th = autopilot(g, 2)
            g.fuel = max(g.fuel, 40.0)
            stick(s, up=False); button(th)
            if th and g.tilt: shot('flying')
            if not st['pause_at'] and g.y > 35:
                st['pause_at'] = n; fakes.press(START)
            elif st['pause_at'] and n == st['pause_at'] + 3:
                assert g.paused; shot('pause'); fakes.press(START)
        elif ph == 'crash':
            stick(0); button(False)
        else:                       # burn the tank dry going up and sideways
            stick(0.3 if g.angle < 20 else 0); button(True)
            if g.fuel <= 0: shot('nofuel')
            elif g.fuel < G.LOW_FUEL: shot('lowfuel')
    else:
        stick(0); button(False)
    if g.state == 'landed':
        shot('landed')
        st['phase'] = 'crash'
    if g.state == 'boom' and g.timer > 0.3: shot('boom')
    if g.state == 'lost':
        shot('crashed')
        st['phase'] = 'dry'
    if g.state == 'over':
        shot('over')
        if g.timer > 1.0: fakes.press(START)
    assert n < 6000, (g.state, g.level, g.lives, st)

a.input.held[A] = False          # the stress test above drives it directly
fakes.HOOK[0] = hook
g.run()
fakes.HOOK[0] = None
print('game: score=%d level=%d lives=%d frames=%d' % (g.score, g.level, g.lives, st['n']))
print(sorted(shots))
for need in ('ready', 'flying', 'pause', 'landed', 'level2', 'boom', 'crashed',
             'lowfuel', 'nofuel', 'over'):
    assert need in shots, need
assert g.level == 2 and g.lives == 0 and g.score > 0
assert a.store.get_hi('hopper') == g.score and g.new_hi

# --- 4. each crash reason, and a clean landing at the limits --------------------
random.seed(9)
g = G.Game(a); g.setup()
px, w, mult, y = g.pads[0]
def touch(**kw):
    g.lives = 3
    g.state = 'fly'; g.tilt = 0
    g.x = float(px + w // 2); g.y = float(y - 1 - G.LEG)
    g.vx = 0.0; g.vy = 10.0; g.fuel = 50.0
    for k, v in kw.items(): setattr(g, k, v)
    g._touchdown()
    return g.state, getattr(g, 'why', None)
assert touch()[0] == 'landed'
assert touch(vy=G.SAFE_VY, vx=G.SAFE_VX, tilt=1)[0] == 'landed'
assert touch(vy=G.SAFE_VY + 1) == ('boom', 'CAME DOWN TOO FAST')
assert touch(vx=-G.SAFE_VX - 1) == ('boom', 'SLIDING SIDEWAYS')
assert touch(tilt=2) == ('boom', 'NOT UPRIGHT')
assert touch(x=float(px + w + 3)) == ('boom', 'MISSED THE PAD')
assert all(len(s) <= 26 for s in ('CAME DOWN TOO FAST', 'X4 PAD  +9999'))
print('landing rules OK')
