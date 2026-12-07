"""Canyon Raider bot game. The autopilot flies the gap, shoots and bombs.
Checks terrain/pool invariants every frame and saves screenshots.
  python src/sim/run_raider.py            bot plays (ghost-proof) past one loop
  python src/sim/run_raider.py mortal     bot plays with real lives to game over
"""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import games.raider as G
import games.raider_data as D
for _n in dir(D):                # the checks below read sizes from G
    if not _n.startswith('_') and not hasattr(G, _n):
        setattr(G, _n, getattr(D, _n))

MORTAL = 'mortal' in sys.argv
SEED = int(([a for a in sys.argv[1:] if a.isdigit()] or ['4'])[0])
random.seed(SEED)
a = Arcade()
g = G.Game(a)
class Done(Exception): pass
ev = set()
st = {'last': 0, 'lives': 3, 'deaths': [], 'fuel': 100.0, 'bomb_t': 0, 'min_gap': 999,
      'refuels': 0, 'bombkills': 0, 'loops': 0, 'score': 0}

def shot(name):
    if name not in ev:
        ev.add(name)
        fakes.save_png(fakes.render(g.root), SIM + '/shot_raider_%s.png' % name)

# spies: count what bombs destroy
_bombs, _kill = g._update_bombs, g._kill_ground
inbomb = [False]
def upd_bombs(dt):
    inbomb[0] = True; _bombs(dt); inbomb[0] = False
def kill(i):
    kind = g.g_kind[i]
    _kill(i)
    if inbomb[0]:
        st['bombkills'] += 1; st['shotbomb'] = 2
    if kind == G.FUEL:
        st['refuels'] += 1; st['shotfuel'] = 2
g._update_bombs, g._kill_ground = upd_bombs, kill

def reachable(i):
    """Some ship position clear of the rock must touch this person."""
    x, y = g.g_x[i], int(g.g_y[i])
    for sx in range(x - 13, x + 10):
        top = max(g.ceil_y(sx + d) for d in (1, 4, 7, 10)) - 1
        low = min(g.floor_y(sx + d) for d in (1, 4, 7, 10)) - G.SHIP_H + 1
        for sy in range(max(top, y - G.SHIP_H - 3), low + 1):
            if g._person_touch(i, sx, sy):
                st['people_ok'] = st.get('people_ok', 0) + 1
                return
    raise AssertionError(('person cannot be reached', x, y, g.stage))

def check():
    """Invariants: gap always flyable, columns continuous, tiles in range."""
    for i in range(G.COLS):
        assert 0 <= g.fh[i] <= G.UNITS and 0 <= g.fh[i] + g.fd[i] <= G.UNITS, (i, g.fh[i], g.fd[i])
        assert 0 <= g.ch[i] <= G.UNITS and 0 <= g.ch[i] + g.cd[i] <= G.UNITS, (i, g.ch[i], g.cd[i])
        assert g.fd[i] in (-1, 0, 1) and g.cd[i] in (-1, 0, 1)
        # what is drawn must match the heights used for collisions
        for r in range(G.ROWS):
            low = (G.ROWS - 1 - r) * G.CW; deep = r * G.CW
            f, c = g.strips[G.ROWS + r][i], g.strips[r][i]
            assert 0 <= f < G.TILES and 0 <= c < G.TILES
            assert (f == G.T_EMPTY) == (max(g.fh[i], g.fh[i] + g.fd[i]) * G.STEP <= low), (i, r, f)
            assert (c == G.T_EMPTY) == (max(g.ch[i], g.ch[i] + g.cd[i]) * G.STEP <= deep), (i, r, c)
    for k in range(G.ROWS * 2):
        tg = g.strips[k]
        assert list(tg.tiles) == list(g.rows[k])
        assert tg.hidden == (set(tg.tiles) == {G.T_EMPTY}), k
        if g.moving[k]:
            assert tg.x == -g.off, (k, tg.x, g.off)
        elif not tg.hidden:
            assert set(tg.tiles) == {G.T_FILL} and -G.CW <= tg.x <= 0, (k, tg.x)
    st['moving'] = st.get('moving', 0) + sum(g.moving); st['frames'] = st.get('frames', 0) + 1
    for x in range(0, G.SW):
        gap = g.floor_y(x) - g.ceil_y(x)
        st['min_gap'] = min(st['min_gap'], gap)
    # ground objects stay sitting on their column
    for i in range(G.MAX_GROUND):
        if g.g_kind[i] == G.PERSON and 20 <= g.g_x[i] < G.SW - 20:
            reachable(i)
        if g.g_kind[i] in (G.FUEL, G.SILO, G.GUN, G.PERSON) and 0 <= g.g_x[i] < G.SW - 8:
            for x in (g.g_x[i], g.g_x[i] + 7):
                assert g.floor_y(x) == int(g.g_y[i]) + 8, (g.g_kind[i], g.g_x[i], x, g.floor_y(x), g.g_y[i])

def autopilot():
    px, py = int(g.px), int(g.py)
    # the tightest gap over the ship and the next stretch
    top, low = 0, G.BOT
    for x in range(px, min(px + 44, G.SW), 4):
        top = max(top, g.ceil_y(x)); low = min(low, g.floor_y(x))
    if low - top < G.SHIP_H + 2:
        top, low = g._clearance()
    want = (top + low - G.SHIP_H) / 2
    if low - top > 40:
        want = low - 24
    if g.boss_on and g.boss.x <= G.BOSS_STOP:
        want = g.boss.y + G.BOSS_CORE_Y + 1
    # dodge shots and saucers
    for i in range(G.MAX_ESHOTS):
        if g.e_on[i] and 0 < g.e_x[i] - px < 26 and abs(g.e_y[i] - py - 3) < 7:
            want = py + (-14 if g.e_y[i] > py + 3 else 14)
    want = max(top, min(want, low - G.SHIP_H))
    # swoop down on a person just ahead, as low as the rock allows
    for i in range(G.MAX_GROUND):
        if g.g_kind[i] == G.PERSON and -6 < g.g_x[i] - px < 40:
            floor = min(g.floor_y(min(G.SW - 1, x)) for x in range(px + 1, px + 24, 3))
            want = min(g.g_y[i] - 2, floor - G.SHIP_H - 1)
    dy = want - py
    fakes.JOY[1] = 65535 if dy > 1.5 else (0 if dy < -1.5 else 32768)
    dx = 24 - px
    fakes.JOY[0] = 65535 if dx > 3 else (0 if dx < -3 else 32768)

def hook(t):
    if t - st['last'] < 0.033:
        return
    st['last'] = t
    check()
    if g.state == 'ready':
        if t > 0.4: shot('ready'); fakes.press(G.A)
        return
    if g.state in ('play', 'clear'):
        autopilot()
        # hold fire (and bombs) while a person is anywhere ahead
        careful = any(g.g_kind[i] == G.PERSON and -8 < g.g_x[i] - g.px < 170
                      for i in range(G.MAX_GROUND))
        if careful:
            fakes.release(G.A)      # A held down is rapid fire: let go
        elif int(t * 30) % 8 == 0:
            fakes.press(G.A)
        if t - st['bomb_t'] > 0.7 and not careful:
            for i in range(G.MAX_GROUND):
                if g.g_kind[i] not in (0, G.PERSON, G.SPLAT) and 14 < g.g_x[i] - g.px < 55:
                    fakes.press(G.B); st['bomb_t'] = t; break
    if not MORTAL and g.state == 'play':
        g.invuln = max(g.invuln, 0.5); g.ship.hidden = False
    # screenshots
    if g.state == 'play' and g.banner.hidden:
        for i in range(G.MAX_GROUND):
            if g.g_kind[i] == G.PERSON and 10 < g.g_x[i] - g.px < 40:
                shot('person_%d' % g.stage)
    if g.rescued:
        st.setdefault('stages_rescued', set()).add(g.stage)
    name = ('cavern', 'city', 'maze', 'base')[g.stage]
    if g.state == 'play' and g.banner.hidden and any(g.g_kind) and not g.boss_on:
        st.setdefault('in_' + name, t)
        if t - st['in_' + name] > 9: shot(name)
    if g.boss_on and g.state == 'play' and g.boss.x <= G.BOSS_STOP and g.banner.hidden:
        if any(g.l_on) or any(g.e_on): shot('boss')
    if g.state == 'clear' and g.timer > 0.1: shot('boss_down')
    if g.loop and g.state == 'play' and g.banner_t > 0: shot('loop2')
    if g.state == 'dying' and g.timer > 0.08:
        shot('crash' if g.banner.lines[0].text == 'CRASH!' else 'death')
    if g.state == 'over' and g.timer > 0.5: shot('over')
    for key, nm in (('shotfuel', 'fuel_pickup'), ('shotbomb', 'bomb_hit')):
        if st.get(key):
            st[key] -= 1
            if not st[key] and t > 8: shot(nm)
    if g.lives < st['lives']:
        st['deaths'].append((round(t, 1), g.stage, g.banner.lines[0].text))
    st['lives'] = g.lives
    if (not MORTAL and g.loop >= 1 and g.stage >= 1) or t > 400 or (g.state == 'over' and g.timer > 1):
        print('t=%.0f state=%s score=%d loop=%d stage=%d lives=%d fuel=%d min_gap=%d' % (
            t, g.state, g.score, g.loop, g.stage, g.lives, g.fuel, st['min_gap']))
        print('refuels=%d bomb_kills=%d deaths=%d %s' % (st['refuels'], st['bombkills'], len(st['deaths']), st['deaths']))
        print(sorted(ev))
        print('people checked=%d rescued=%d' % (st.get('people_ok', 0), g.rescued))
        if not MORTAL:
            assert g.rescued >= 5, 'bot picked up too few people'
        assert st.get('people_ok', 0) > 0
        print('strips redrawn per scroll: %.1f' % (st['moving'] / st['frames']))
        if not MORTAL:
            assert g.loop >= 1, 'never beat the base'
        assert st['min_gap'] >= G.SHIP_H + 8, st['min_gap']
        raise Done

def crash_demo():
    """Fly into the floor on purpose, then run dry: both must cost a life."""
    h = G.Game(a); h.setup()
    h.state = 'play'; h.invuln = 0
    h.py = float(G.BOT - G.SHIP_H); h.update(0.033)
    assert h.state == 'dying' and h.lives == 2, (h.state, h.lives)
    fakes.save_png(fakes.render(h.root), SIM + '/shot_raider_crash.png')
    for _ in range(60): h.update(0.033)
    assert h.state == 'play' and h.invuln > 0
    h.invuln = 0; h.fuel = 0.01; h.update(0.033)
    assert h.state == 'dying' and h.lives == 1 and h.banner.lines[0].text == 'OUT OF FUEL'
    for _ in range(60): h.update(0.033)
    h.invuln = 0; h.py = float(G.TOP); h.update(0.033)
    assert h.lives == 0
    for _ in range(60): h.update(0.033)
    assert h.state == 'over'
    # extra life at 10000
    h = G.Game(a); h.setup(); h.add_score(10000)
    assert h.lives == 4 and h.extra_at == 20000
    print('crash / fuel / game over / extra life OK')

def rescue_demo():
    """People: flying into one rescues it and every fifth one pays a growing
    bonus; shooting or bombing one costs points and leaves a splat."""
    h = G.Game(a); h.setup(); h.state = 'play'; h.invuln = 0
    def person_at_ship():
        return h._add_ground(G.PERSON, int(h.px) + 4, int(h.py) + 2)
    i = h._add_ground(G.PERSON, 80, 90)
    assert h._ground_hit(80, 90, 88, 98) == -1, 'the hull must not hit people'
    assert h._ground_hit(80, 90, 88, 98, True) == i, 'weapons must hit people'
    h._free_ground(i)
    gained = []
    for n in range(1, 11):
        person_at_ship(); before = h.score
        h._check_ship()
        gained.append(h.score - before)
        assert h.rescued == n and h.state == 'play' and h.lives == 3
        assert G.PERSON not in h.g_kind
    assert gained == [250] * 4 + [1250] + [250] * 4 + [2250], gained
    assert h.rescue_text.text == '10', h.rescue_text.text
    assert h.banner.lines[0].text == '10 RESCUED!'
    h.invuln = 1.0; person_at_ship(); h._check_ship()
    assert h.rescued == 11, 'a shielded ship can still rescue'
    h.ship.hidden = False
    fakes.save_png(fakes.render(h.root), SIM + '/shot_raider_rescue_bonus.png')
    print('rescue rules OK')
    splat_demo()

def splat_demo():
    for weapon in ('laser', 'bomb'):
        h = G.Game(a); h.setup(); h.state = 'play'; h.add_score(2000)
        h.banner.set('')
        gy = h.floor_y(84) - 8
        i = h._add_ground(G.PERSON, 80, gy)
        if weapon == 'laser':
            h.l_on[0] = True; h.l_x[0] = 70.0; h.l_spr[0].y = gy + 3
            h._update_lasers(0.05)
        else:
            h.b_on[0] = True; h.b_x[0] = 82.0; h.b_y[0] = float(gy - 3)
            h.b_vx[0] = 0.0; h.b_vy[0] = 40.0
            h._update_bombs(0.05)
        assert h.score == 1500 and h.rescued == 0, (weapon, h.score)
        assert h.g_kind[i] == G.SPLAT and not h.splat_text.hidden, weapon
        assert h.hud.score.text == 'SCORE 01500' and h.hud.hi.text == 'HI 01500', h.hud.hi.text
        # a splat is scenery: nothing can hit it, and it fades away
        assert h._ground_hit(80, gy, 88, gy + 8, True) == -1
        h._update_ground(0.3)
        assert h.g_spr[i][0] == G.PUDDLE
        if weapon == 'laser':
            h.ship.hidden = False
            fakes.save_png(fakes.render(h.root), SIM + '/shot_raider_splat.png')
        for _ in range(30): h._update_ground(0.05)
        assert h.g_kind[i] == G.EMPTY and h.splat_text.hidden
    # the score never goes below zero, and a saved best is not lowered
    h = G.Game(a); h.setup(); h.add_score(100)
    h.add_score(-500)
    assert h.score == 0 and h.hi == a.store.get_hi('raider'), (h.score, h.hi)
    # a penalty can never make a high score: only the final score is saved
    best = a.store.get_hi('raider')
    h = G.Game(a); h.setup(); h.add_score(best + 300); h.add_score(-500)
    assert h.hi == max(best, h.score) and h.commit_score() == (h.score > best)
    assert a.store.get_hi('raider') == max(best, h.score)
    # no hitting someone who has only just appeared at the right edge
    h = G.Game(a); h.setup()
    h._add_ground(G.PERSON, 150, 90)
    assert h._ground_hit(150, 90, 158, 98, True) == -1
    print('splat rules OK')

crash_demo()
rescue_demo()
random.seed(SEED)
fakes.KEYQ.clear()
fakes.HOOK[0] = hook
try: g.run()
except Done: pass
