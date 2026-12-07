"""Brick Bonk bot game, screenshots and collision checks.
Every frame it asserts that no ball is inside a brick or outside the court."""
import sys, random, math
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, START
import games.bonk as G

class Done(Exception): pass

def check(g):
    for i in range(G.MAX_BALLS):
        if not g.live[i]:
            continue
        x, y = g.bx[i], g.by[i]
        assert 0 <= x <= G.SW - G.BALL and G.TOP <= y < G.LOST_Y + G.BALL, ('out of court', x, y)
        assert g._touching(x, y) < 0, ('ball inside a brick', x, y)
        assert abs(math.hypot(g.dx[i], g.dy[i]) - 1) < 1e-6 or g.state == 'ready'
        assert g.state == 'ready' or abs(g.dy[i]) > 0.4, ('ball nearly flat', g.dy[i])
    assert g.bricks_left == sum(1 for h in g.hp if h)

def steer(g, target):
    d = target - (g.px + g.pw / 2)
    v = max(-1.0, min(1.0, d / 5))
    if abs(v) < 0.05:
        fakes.JOY[0] = 32768
    else:
        fakes.JOY[0] = int(32768 + math.copysign(0.25 + 0.75 * abs(v), v) * 32767)

# --- 1. levels are well formed -------------------------------------------------
for n, lv in enumerate(G.LEVELS):
    assert len(lv) <= G.ROWS and all(len(r) == G.COLS for r in lv), n
    assert all(c in '.T' + G.KEYS for r in lv for c in r), n
for art in G.CAPSULES:
    assert all(len(r) == 9 for r in art)

# --- 2. bot game with screenshots ---------------------------------------------
random.seed(5)
a = Arcade(); g = G.Game(a)
shots = set(); bot_powers = set()
st = {'frames': 0, 'lives': 3, 'aim': 0.0, 'powers': bot_powers}
def shot(name):
    if name not in shots:
        shots.add(name); fakes.save_png(fakes.render(g.root), SIM + '/shot_bonk_%s.png' % name)

real_power = g.__class__._power
def power(self, kind):
    bot_powers.add(kind)
    real_power(self, kind)
g.__class__._power = power

def hook(t):
    st['frames'] += 1
    n = st['frames']
    check(g)
    if n == 3: shot('title')
    if fakes.starting(g): return
    if n == 6: shot('ready')
    if g.state == 'ready' and n % 20 == 0: fakes.press(A)
    # lose the first ball on purpose after a while
    live = [i for i in range(G.MAX_BALLS) if g.live[i]]
    if live and g.state == 'play':
        i = max(live, key=lambda i: g.by[i])
        if n % 45 == 0: st['aim'] = random.uniform(-9, 9)
        target = g.bx[i] + 1 + st['aim']
        if g.cap_kind >= 0 and g.by[i] < 70:
            target = g.capsules[g.cap_kind].x + 4
        if st['lives'] == 3 and 250 < n < 600:
            target = 5 if g.bx[i] > 80 else 155
        steer(g, target)
    if n == 150: shot('play')
    # force each power-up once so all three are exercised
    if g.state == 'play' and g.cap_kind < 0 and n % 200 == 0:
        k = (n // 200 - 1) % 3
        g._drop_capsule(k, int(g.px + g.pw / 2) - 4, 70)
    if g.cap_kind >= 0 and g.cap_y > 60: shot('capsule')
    if sum(g.live) == 3 and g.state == 'play' and g.by[2] < 90: shot('multi')
    if g.wide_t > 0 and g.wide_t < 14: shot('wide')
    if g.state == 'lost': shot('lost')
    st['lives'] = g.lives
    # finish off the wall once it is thin, to reach level clear and level 2
    if n > 1500 and g.level == 1 and g.state == 'play' and g.bricks_left > 2:
        left = 2
        for j in range(G.COLS * G.ROWS):
            if g.hp[j]:
                if left: left -= 1; continue
                g.hp[j] = 0; g.wall[j % G.COLS, j // G.COLS] = 0; g.bricks_left -= 1
    if n > 3000 and g.level == 1 and g.state == 'play':
        for j in range(G.COLS * G.ROWS):
            if g.hp[j]:
                g.hp[j] = 1; g._hit_brick(j)
    if g.state == 'clear': shot('clear')
    if g.level == 2 and g.state == 'ready': shot('level2')
    if g.level == 2 and 'paused' not in shots and g.state == 'play' and g.timer == 0:
        fakes.press(START); st['pause_at'] = n; shots.add('paused')
    if st.get('pause_at') and n == st['pause_at'] + 3:
        assert g.paused; shot('pause'); fakes.press(START)
    if n > 4200 or (g.ended and g._ended_t > 0.5):
        raise Done
fakes.HOOK[0] = hook
try: g.run()
except Done: pass
print('bot: frames=%d state=%s score=%d level=%d lives=%d powers=%s' %
      (st['frames'], g.state, g.score, g.level, g.lives, sorted(st['powers'])))
print(sorted(shots))
for need in ('ready', 'play', 'capsule', 'multi', 'wide', 'lost', 'clear', 'level2', 'pause'):
    assert need in shots, need
assert st['powers'] == {0, 1, 2}

# --- 3. game over ---------------------------------------------------------------
fakes.HOOK[0] = None; fakes.JOY[0] = 32768
g = G.Game(a); g.setup(); g.add_score(120)
g.lives = 1; g.state = 'play'; g.banner.set(''); g.by[0] = 115.0; g.bx[0] = 5.0; g.dx[0] = 0.1; g.dy[0] = 0.99
g.px = 100.0
g.update(0.033)
assert g.state == 'over' and g.lives == 0
fakes.save_png(fakes.render(g.root), SIM + '/shot_bonk_over.png')

g.__class__._power = real_power

# --- 4. only START resumes, and neither it nor an A while paused launches ----------
g = G.Game(a); st = {'n': 0}
def hook_p(t):
    st['n'] += 1; n = st['n']
    if fakes.starting(g): return
    if n == 4: fakes.press(START)
    if n == 6: fakes.release(START); fakes.press(A)
    if n == 8: assert g.paused; fakes.release(A); fakes.press(START)
    if n == 12:
        assert not g.paused and g.state == 'ready', (g.paused, g.state)
        raise Done
fakes.HOOK[0] = hook_p
try: g.run()
except Done: pass
fakes.HOOK[0] = None

# --- 5. stress: random shots at every level, slow frames, narrow and wide bat ----
frames = 0
for seed in range(40):
    random.seed(seed)
    g = G.Game(a); g.setup()
    g.level = 1 + seed % 12; g._load_level(); g._serve()
    g.lives = 10 ** 6
    g._launch()
    for f in range(1500):
        dt = random.choice((0.033, 0.033, 0.05, 0.1))
        if g.state == 'ready': g._launch()
        live = [i for i in range(G.MAX_BALLS) if g.live[i]]
        if live:
            i = max(live, key=lambda i: g.by[i])
            g.px = max(0.0, min(float(G.SW - g.pw), g.bx[i] - g.pw / 2 + random.uniform(-12, 12)))
        if f % 300 == 299 and g.state == 'play': g._multi_ball()
        if g.state == 'clear': break
        g.update(dt)
        check(g)
        frames += 1
print('stress: %d frames, no ball inside a brick or out of the court' % frames)
