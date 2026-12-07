"""Road Rascal: scripted scenario checks, a bot game and screenshots.
  python src/sim/run_rascal.py            checks + ghost-proof bot long run
  python src/sim/run_rascal.py mortal     checks + bot with real lives
"""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, B, START, SELECT
import games.rascal as G
import games.rascal_data as D

MORTAL = 'mortal' in sys.argv
SEED = int(([a for a in sys.argv[1:] if a.isdigit()] or ['5'])[0])
a = Arcade()
DT = 0.05

def snap(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_rascal_%s.png' % name)

g_moving = []

def check(g):
    """Road stays inside its limits and what is drawn matches collisions."""
    for r in range(D.ROWS + 1):
        left, right = g.lt[r], g.rt[r]
        assert left % 4 == 0 and right % 4 == 0
        assert D.LEFT_MIN <= left and right <= D.RIGHT_MAX, (r, left, right)
        assert D.WIDTH_MIN <= right - left <= D.WIDTH_MAX, (r, left, right)
        if r:
            assert abs(left - g.lt[r - 1]) <= 4 and abs(right - g.rt[r - 1]) <= 4
    for c in range(D.COLS):
        tg = g.strips[c]
        col = [g.cells[r * D.COLS + c] for r in range(D.ROWS)]
        assert list(tg.tiles) == col, c
        plain = len(set(col)) == 1 and col[0] in (D.GRASS, D.ROAD)
        assert plain or g.moving[c], ('still column with detail', c, col)
        if g.moving[c]:
            assert tg.y == g.gy, (c, tg.y, g.gy)
        assert D.TOP - D.CW <= tg.y <= D.TOP and tg.x == D.OX + c * D.CW
    assert D.TOP - D.CW <= g.gy < D.TOP
    g_moving.append(sum(g.moving))
    # drawn pixels agree with left_at / right_at
    tarmac = (D.ROAD_COL[2], D.ROAD_COL[5])
    for y in range(D.TOP, D.BOT, 7):
        def colour(sx):
            gx = sx - D.OX
            tg = g.strips[gx // 8]
            # a still column is uniform, so its own offset does not matter
            tile = tg.tiles[(y - tg.y) // 8]
            return D.ROAD_COL[tg.bitmap[tile * 8 + gx % 8, (y - tg.y) % 8]]
        l, r = g.left_at(y), g.right_at(y)
        assert colour(l + 2) in tarmac, ('left inside', y, l)
        # no stray kerb pixels further into the road
        for dx in (5, 6, 7, 8):
            assert colour(l + dx) in tarmac and colour(r - 1 - dx) in tarmac, (y, l, r, dx)
        assert colour(l - 1) not in tarmac, ('left outside', y, l)
        assert colour(r - 3) in tarmac, ('right inside', y, r)
        assert colour(r) not in tarmac, ('right outside', y, r)

def fresh(seed=1):
    random.seed(seed)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    g = G.Game(a); g.setup()
    g.state = 'play'; g.banner.set('')
    g.free_t = 0.0; g.note.hidden = True
    g.van_wait = g.car_t = g.fuel_t = g.hazard_t = 1e9
    return g

def step(g, n=1, x=0, y=0, hold_a=False, b=False):
    """Run frames with the joystick at x, y (-1..1)."""
    inp = a.input
    for k in range(n):
        fakes.JOY[0] = 32768 + int(x * 32700); fakes.JOY[1] = 32768 + int(y * 32700)
        if b and k == 0:
            fakes.press(B); fakes.release(B)
        if hold_a and k == 0:
            fakes.press(A)
        if hold_a and k == n - 1:
            fakes.release(A)
        inp.update(DT)
        g.update(DT)
        check(g)

def straight(g):
    """A straight, middle-width road so scripted positions stay valid."""
    g.road_wait = 10 ** 9; g.aim_l, g.aim_r = g.lt[0], g.rt[0]

def car(g, kind, dx=0, dy=-30, speed=None):
    i = g._add_car(kind, g.py + dy, g.speed if speed is None else speed, 0)
    assert i >= 0
    g.c_x[i] = g.px + dx; g.c_lat[i] = g.c_x[i] - (g.centre_at(int(g.c_y[i]) + 7) - 5)
    g.c_spr[i].x = int(g.c_x[i])
    return i

def settle(g):
    straight(g); g.speed = 62.0; step(g, 5)

# ------------------------------------------------------------------ scenarios
def scenarios():
    # curves: let the road wander for a while
    g = fresh(3); g.invuln = 1e9
    widths = set(); lefts = set()
    for _ in range(900):
        g.level = 3
        step(g)
        widths.add(g.rt[0] - g.lt[0]); lefts.add(g.lt[0])
        if g.lt[3] != g.lt[11] and 'curve' not in done:
            done.add('curve'); snap(g, 'curve')
    assert len(widths) > 3 and len(lefts) > 6, (widths, lefts)

    # traffic of every kind
    g = fresh(); settle(g)
    car(g, D.CIVIL, -18, -50); car(g, D.HOG, 16, -30); car(g, D.SLASHER, -17, -8)
    car(g, D.ARMOUR, 12, -74)
    g._add_item(D.I_OIL, int(g.px) - 14, 30); g._add_item(D.I_FUEL, int(g.px) + 4, 52)
    snap(g, 'traffic')

    # guns: one shot kills a red car, with a single explosion on it; a black
    # car sparks on the first hit and explodes on the second
    g = fresh(); settle(g)
    i = car(g, D.SLASHER, 0, -40); g.c_t[i] = 0
    g._hit_car(i, 1)
    assert g.c_kind[i] == D.SLASHER and [g.k_spr[k][0] for k in range(D.MAX_BOOMS) if g.k_t[k] > 0] == [D.F_SPARK]
    g._hit_car(i, 1)
    assert g.c_kind[i] == D.WRECK and g.kills == 1
    for kind in (D.HOG,):
        g = fresh(); settle(g)
        i = car(g, kind, 0, -40); g.c_t[i] = 0
        step(g, 1, hold_a=True)
        for _ in range(10):
            g.c_v[i] = g.speed
            if g.kills: break
            step(g)
        assert g.kills == 1 and sum(1 for t in g.k_t if t > 0) == 1, (kind, g.kills, g.k_t)
    # an armoured car only sparks until the last of its 8 hits
    g = fresh(); settle(g)
    i = car(g, D.ARMOUR, 0, -40); g.c_t[i] = 0
    g._hit_car(i, 1)
    assert g.c_hp[i] == 7 and g.c_kind[i] == D.ARMOUR and D.F_SPARK in [s[0] for s in g.k_spr]
    step(g, 4)
    assert all(s.hidden for s in g.k_spr)

    # guns: hog, armoured, civilian costs points
    g = fresh(); settle(g)
    i = car(g, D.HOG, 0, -40); g.c_t[i] = 0; g.c_v[i] = g.speed
    before = g.score
    for _ in range(30):
        g.c_v[i] = g.speed; step(g, 1, hold_a=True)
    assert g.c_kind[i] in (D.WRECK, D.NONE) and g.kills == 1, g.c_kind[i]
    assert g.score >= before + 150
    g = fresh(); settle(g)
    i = car(g, D.ARMOUR, 0, -40); g.c_v[i] = g.speed
    for _ in range(8):
        step(g, 4, hold_a=True); g.c_v[i] = g.speed; g.c_y[i] = g.py - 40
        if g.c_kind[i] == D.ARMOUR and g.c_hp[i] == 5: snap(g, 'shooting')
        if g.c_kind[i] != D.ARMOUR: break
    assert g.kills == 1
    g = fresh(); settle(g); g.add_score(2000)
    i = car(g, D.CIVIL, 0, -40)
    step(g, 20, hold_a=True)
    assert 1500 <= g.score < 1700 and g.kills == 0, g.score

    # crash into the back of a civilian costs a life, then respawn
    g = fresh(); settle(g)
    car(g, D.CIVIL, 0, -18, speed=20.0)
    for _ in range(40):
        step(g)
        if g.state == 'dying': break
    assert g.state == 'dying' and g.lives == 2 and g.banner.lines[0].text == 'CRASH!'
    step(g, 3); snap(g, 'crash')
    step(g, 40)
    assert g.state == 'play' and g.invuln > 0

    # touching: a nudge, the black car's blades, barging a car off
    g = fresh(); settle(g)
    i = car(g, D.HOG, 7, 0); g.c_t[i] = 0.0; g.c_v[i] = g.speed
    x = g.px; step(g, 1); step(g, 3)
    assert g.px < x and g.lives == 3, (x, g.px)
    g = fresh(); settle(g)
    i = car(g, D.SLASHER, 11, 0); g.c_s[i] = 1.0; step(g, 1)
    assert g.state == 'dying' and g.banner.lines[0].text == 'SLASHED!', g.state
    g = fresh(); settle(g)
    g.px = float(g.right_at(90) - 22)
    i = car(g, D.HOG, 8, 0)
    for _ in range(30):
        step(g, 1, x=0.6 if g.c_kind[i] == D.HOG and not g.c_vx[i] else 0)
        if g.kills: break
    assert g.kills == 1 and g.state == 'play', (g.kills, g.state)

    # the black car pulls alongside with blades in, then they pop out and cut
    g = fresh(); settle(g)
    i = car(g, D.SLASHER, 15, 0)
    assert g.c_spr[i][0] == D.F_SLASHER
    for n in range(60):
        step(g)
        if g.c_spr[i][0] == D.F_SPIKES and g._attacking(i):
            if 'blades' not in done:
                done.add('blades'); snap(g, 'blades')
        if g.state != 'play': break
    assert n > 10 and g.banner.lines[0].text == 'SLASHED!', (n, g.state, g.c_s[i])
    # with its blades in, it can be barged off like any other car
    g = fresh(); settle(g)
    i = car(g, D.SLASHER, 11, 0)
    for _ in range(30):
        step(g, 1, x=1 if not g.c_vx[i] and g.c_kind[i] == D.SLASHER else 0)
        if g.kills: break
    assert g.kills == 1 and g.state == 'play', (g.kills, g.state)
    # barging from the middle of the road throws a car right off it
    for kind in (D.HOG, D.CIVIL):
        g = fresh(); settle(g); g.add_score(1000)
        i = car(g, kind, 10, 0)
        for _ in range(30):
            step(g, 1, x=1 if not g.c_vx[i] and g.c_kind[i] == kind else 0)
            if g.c_kind[i] != kind: break
        assert g.c_kind[i] == D.WRECK and g.state == 'play', (kind, g.c_kind[i], g.state)
        assert g.score == (500 if kind == D.CIVIL else 1150), g.score
    # the armoured car is too heavy to throw from the middle
    g = fresh(); settle(g)
    i = car(g, D.ARMOUR, 10, 0)
    step(g, 4, x=1); step(g, 20)
    assert g.c_kind[i] != D.WRECK and g.kills == 0
    # bad guys barge back: sitting still, a hog swings in and shoves us hard
    for kind in (D.HOG, D.ARMOUR):
        g = fresh(); settle(g)
        i = car(g, kind, 16, 0)
        x = g.px; low = x
        for _ in range(50):
            step(g)
            low = min(low, g.px)
            if g.state != 'play': break
        assert x - low > 12, (kind, x, low)
        assert g.c_kind[i] == kind
    # and from near the verge that barge puts us off the road
    g = fresh(); settle(g)
    g.px = float(g.left_at(90) + 4)
    car(g, D.ARMOUR, 16, 0)
    for _ in range(60):
        step(g)
        if g.state != 'play': break
    assert g.banner.lines[0].text == 'OFF ROAD!', (g.state, g.px, g.left_at(90))

    # forced off the road
    g = fresh(); settle(g)
    step(g, 30, x=1)
    assert g.state in ('dying', 'play') and g.lives == 2, (g.state, g.lives)

    # fuel can refills, empty tank costs a life
    g = fresh(); settle(g); g.fuel = 30.0
    g._add_item(D.I_FUEL, int(g.px) + 1, int(g.py) - 24)
    step(g, 2); snap(g, 'fuel')
    step(g, 12)
    assert g.fuel > 50, g.fuel
    g.fuel = 0.05; step(g)
    assert g.state == 'dying' and g.banner.lines[0].text == 'OUT OF FUEL'
    snap(g, 'outoffuel')

    # oil on the road skids, a barrel wrecks
    g = fresh(); settle(g)
    g._add_item(D.I_OIL, int(g.px) + 1, int(g.py) - 12)
    for _ in range(8):
        step(g)
        if g.skid_t > 0: break
    assert g.skid_t > 0
    g = fresh(); settle(g)
    g._add_item(D.I_BARREL, int(g.px) + 1, int(g.py) - 12)
    step(g, 8)
    assert g.state == 'dying' and g.lives == 2

    # the weapons van: both arrival styles, dock four times, every upgrade
    g = fresh(); settle(g)
    want = (D.W_OIL, D.W_SMOKE, D.W_MISSILE, D.W_ARMOUR, D.W_OIL)
    styles = set()
    for n, w in enumerate(want):
        g.van_wait = 0.0; random.seed(n); step(g)
        styles.add(g.from_side)
        for _ in range(12): step(g)
        snap(g, 'van_arriving_%s' % ('side' if g.from_side else 'behind'))
        for _ in range(120):
            if g.van == D.V_WAIT: break
            step(g)
        assert g.van == D.V_WAIT
        for _ in range(100):
            dx = (g.van_x + 9) - (g.px + 5)
            lined = abs(dx) < 3
            step(g, 1, x=max(-1, min(1, dx / 4.0)) if not lined else 0,
                 y=-1 if lined else 0.3)
            if n == 0 and lined and g.py < g.van_y + D.VAN_H + 14 and 'ramp' not in done:
                done.add('ramp'); snap(g, 'van_ramp')
            if g.docked: break
        assert g.docked, (n, g.px, g.py, g.van_x, g.van_y, g.state)
        assert g.weapon == w and g.ammo == D.W_AMMO[w] and g.player.hidden
        if n == 0: snap(g, 'docked')
        step(g, 45)
        assert not g.docked and g.state == 'play', (g.docked, g.state)
        step(g, 50)
        assert g.van == D.V_NONE and not g.player.hidden
        g.invuln = 0.0; g.van_wait = 1e9; settle(g)
    assert styles == {True, False}, styles

    # each special weapon does its job
    def armed(w):
        g = fresh(); settle(g); g.weapon = w; g.ammo = D.W_AMMO[w]; g._show_weapon()
        return g
    g = armed(D.W_OIL)
    i = car(g, D.HOG, 0, 17); g.c_t[i] = 9
    step(g, 1, b=True); snap(g, 'oil')
    step(g, 40)
    assert g.kills == 1 and g.ammo == 4, (g.kills, g.ammo, g.c_kind)
    g = armed(D.W_SMOKE)
    i = car(g, D.SLASHER, 0, 17); g.c_v[i] = g.speed + 20
    step(g, 1, b=True); snap(g, 'smoke')
    step(g, 6)
    assert g.kills == 1 and g.ammo == 3, (g.kills, g.ammo)
    g = armed(D.W_MISSILE)
    car(g, D.ARMOUR, 0, -50)
    step(g, 1, b=True); step(g, 2); snap(g, 'missile')
    step(g, 14)
    assert g.kills == 1 and g.ammo == 5
    g = armed(D.W_ARMOUR)
    step(g, 1, b=True)
    car(g, D.SLASHER, 7, 0); step(g, 1); snap(g, 'armour')
    assert g.kills == 1 and g.state == 'play' and g.lives == 3 and g.armour_t > 0
    step(g, int(D.ARMOUR_TIME / DT) + 5)
    assert g.armour_t <= 0 and g.player[0] == D.F_PLAYER
    # no ammo: B does nothing
    g = armed(D.W_MISSILE); g.ammo = 0; step(g, 1, b=True)
    assert max(g.m_y) < 0

    # free play: crashing costs nothing; then lives run out -> game over
    g = fresh(); settle(g); g.free_t = 10.0
    g._die('CRASH!')
    assert g.lives == 3 and g.banner.lines[1].text == 'FREE PLAY'
    g = fresh()
    for _ in range(3):
        g._die('CRASH!'); step(g, 32)
    assert g.state == 'over' and g.lives == 0
    snap(g, 'over')
    g = fresh(); g.add_score(D.EXTRA_LIFE)
    assert g.lives == 4
    g = G.Game(a); g.setup(); snap(g, 'ready')
    print('scenarios OK')

# ------------------------------------------------------------------ gears
def tap(g, key=SELECT):
    fakes.press(key); fakes.release(key); step(g)

def cruise(high, secs, y=0, level=0):
    g = fresh(); settle(g); g.invuln = 1e9
    if high: tap(g)
    for _ in range(int(secs / DT)):
        g.level = level; step(g, 1, y=y)
    return g

def gears():
    g = fresh(); settle(g)
    assert g.high == 0 and g.gear_text.text == 'LO'
    snap(g, 'gear_lo')
    v = g.speed
    tap(g)
    assert g.high == 1 and g.gear_text.text == 'HI' and g.shift_t > 0
    assert v < g.speed < v + 5, ('no jump in speed', v, g.speed)
    # only the press shifts: holding the button does nothing more
    fakes.press(SELECT); step(g, 1); step(g, 20); fakes.release(SELECT); step(g)
    assert g.high == 0
    tap(g); step(g, 30)
    assert g.high == 1 and g.shift_t <= 0 and g.gear_pal[0] == D.GEAR_RGB[1]
    snap(g, 'gear_hi')
    # top and cruising speeds
    for level in (0, 8):
        lo, hi = cruise(False, 4, level=level), cruise(True, 4, level=level)
        assert hi.speed > lo.speed + 35, (level, lo.speed, hi.speed)
        lo, hi = cruise(False, 4, -1, level), cruise(True, 4, -1, level)
        assert lo.speed <= 92 and 118 <= hi.speed <= 140, (level, lo.speed, hi.speed)
    # high gear scores much faster
    lo, hi = cruise(False, 20), cruise(True, 20)
    assert hi.score >= lo.score * 2.2, (lo.score, hi.score)
    # low gear steers at once, high gear has to build up (and slides on)
    moved = []
    for high in (False, True):
        g = cruise(high, 1)
        x = g.px; step(g, 1, x=1); first = g.px - x
        step(g, 5, x=1); x = g.px; step(g, 1, x=1); full = g.px - x
        x = g.px; step(g, 1); moved.append((first, full, g.px - x))
    lo, hi = moved
    assert abs(lo[0] - lo[1]) < 0.01 and lo[2] == 0, lo
    assert hi[0] < hi[1] * 0.5 and hi[1] > lo[1] and hi[2] > 0, hi
    # traffic and hazards arrive faster, and enemies strike sooner
    left = []
    for high in (False, True):
        g = cruise(high, 3)
        g.car_t = g.hazard_t = 100.0; step(g, 10)
        left.append((g.car_t, g.hazard_t, g._windup(D.HOG)))
    assert all(h < l for l, h in zip(left[0], left[1])), left
    # running into the back of a car at high speed is a crash, not a side swipe
    g = cruise(True, 3)
    i = car(g, D.CIVIL, 2, -8, speed=20.0); g.invuln = 0.0; g._collide()
    assert g.state == 'dying' and g.banner.lines[0].text == 'CRASH!', g.state
    # any death drops back to low, and SELECT does nothing until driving again
    assert g.high == 0 and g.gear_text.text == 'LO' and g.steer_v == 0
    tap(g); assert g.high == 0
    step(g, 40); assert g.state == 'play' and g.high == 0
    g = cruise(True, 1); g.invuln = 0.0; g.fuel = 0.01; step(g)
    assert g.state == 'dying' and g.high == 0
    # not while in the van, nor on the title screen
    g = fresh(); settle(g); g.docked = True; g.van = D.V_DOCKED; g.van_t = 5.0
    tap(g); assert g.high == 0
    g = G.Game(a); g.setup(); fakes.press(SELECT); fakes.release(SELECT)
    a.input.update(DT); g.update(DT)
    assert g.high == 0 and g.state == 'ready'
    # paused, SELECT still quits and does not shift
    random.seed(1); fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    g = G.Game(a); n = [0]; last = [0.0]
    def hook(t):
        if t - last[0] < DT * 0.9:
            return
        last[0] = t; n[0] += 1
        if n[0] in (2, 5): key = A if n[0] == 2 else START
        elif n[0] == 8: key = SELECT
        else:
            assert n[0] < 20, 'did not quit'
            return
        fakes.press(key); fakes.release(key)
    fakes.HOOK[0] = hook
    g.run()
    fakes.HOOK[0] = None
    assert g.paused and not g.running and g.high == 0
    print('gears OK')

# ------------------------------------------------------------------ bot game
done = set()
shifts = [0, 0, 0]          # presses, frames in high, frames driving

def bot(g):
    """Steer for the emptiest lane, collect fuel, dock with the van, shoot."""
    px, py = g.px, g.py
    y = int(py) - 14
    left, right = g.left_at(y), g.right_at(y)
    best, cost = (left + right) / 2 - 5, 1e9
    for x in range(left + 3, right - D.CAR_W - 2, 3):
        c = abs(x - px) * 0.4 + abs(x - ((left + right) / 2 - 5)) * 0.15
        for i in range(D.MAX_CARS):
            if g.c_kind[i] and abs(g.c_x[i] - x) < 13 and -48 < g.c_y[i] - py < 14:
                c += 200 if g.c_kind[i] in (D.CIVIL, D.SLASHER) else 60
        for i in range(D.MAX_ITEMS):
            k = g.i_kind[i]
            if k and abs(g.i_x[i] - x) < 10 and -40 < g.i_y[i] - py < 8:
                c += -50 if k == D.I_FUEL else (120 if k < D.I_FUEL else 0)
        if c < cost:
            best, cost = x, c
    throttle = 0
    if g.van == D.V_WAIT:
        best = g.van_x + 4
        throttle = -1 if abs(best - px) < 3 else 0.2
    dx = best - px
    fakes.JOY[0] = 32768 + int(max(-1, min(1, dx / 5.0)) * 32700)
    fakes.JOY[1] = 32768 + int(throttle * 32700)
    ahead = any(g.c_kind[i] > D.CIVIL and g.c_kind[i] < D.WRECK and
                abs(g.c_x[i] - px) < 7 and 0 < py - g.c_y[i] < 70 for i in range(D.MAX_CARS))
    fakes.KEYQ.append(fakes._Ev(A, ahead))
    if g.ammo and random.random() < 0.03:
        fakes.press(B); fakes.release(B)
    # high gear on a clear road, low for traffic and for the van
    busy = g.van != D.V_NONE or any(
        g.c_kind[i] and -34 < g.c_y[i] - py < 10 and abs(g.c_x[i] - px) < 24 for i in range(D.MAX_CARS))
    shifts[1] += g.high; shifts[2] += 1
    if bool(g.high) == busy and not g.docked and random.random() < 0.2:
        shifts[0] += 1
        fakes.press(SELECT); fakes.release(SELECT)

def long_run():
    random.seed(SEED)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    g = G.Game(a)
    st = {'last': 0.0, 'lives': 3, 'deaths': [], 'docks': 0, 'was': False, 'weapons': set()}
    class Done(Exception): pass
    def hook(t):
        if t - st['last'] < DT * 0.9:
            return
        st['last'] = t
        check(g)
        if g.state == 'ready':
            fakes.press(A); fakes.release(A)
            return
        if g.state == 'play':
            bot(g)
            if not MORTAL:
                g.invuln = max(g.invuln, 0.1); g.fuel = max(g.fuel, 5.0)
        if g.docked and not st['was']:
            st['docks'] += 1; st['weapons'].add(g.weapon)
        st['was'] = g.docked
        if g.lives < st['lives']:
            st['deaths'].append((round(t), g.banner.lines[0].text))
        st['lives'] = g.lives
        if t > 30 and sum(1 for k in g.c_kind if k) >= 3 and 'busy' not in done:
            done.add('busy'); snap(g, 'busy')
        if t > 300 or (g.state == 'over' and g.timer > 1):
            print('t=%.0f state=%s score=%d level=%d lives=%d kills=%d docks=%d weapons=%s fuel=%d' % (
                t, g.state, g.score, g.level, g.lives, g.kills, st['docks'],
                sorted(st['weapons']), g.fuel))
            print('deaths=%d %s' % (len(st['deaths']), st['deaths']))
            print('gear shifts=%d time in high=%d%%' % (shifts[0], 100 * shifts[1] // shifts[2]))
            assert shifts[0] > 4 and 0 < shifts[1] < shifts[2]
            raise Done
    fakes.HOOK[0] = hook
    try:
        g.run()
    except Done:
        pass
    fakes.HOOK[0] = None

scenarios()
gears()
long_run()
print('road columns redrawn per frame: %.1f of %d' % (sum(g_moving) / len(g_moving), D.COLS))
