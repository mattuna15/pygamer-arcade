"""The Blue Baron: scripted checks, a bot game and screenshots.
  python src/sim/run_baron.py            checks + ghost-proof bot long run
  python src/sim/run_baron.py mortal     checks + bot with real lives
"""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, B, SELECT
import games.baron as G
import games.baron_data as D
import games.baron_land as L
import games.baron_boss as BS

MORTAL = 'mortal' in sys.argv
SEED = int(([a for a in sys.argv[1:] if a.isdigit()] or ['5'])[0])
a = Arcade()
DT = 0.05
moving = []
done = set()

def snap(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_baron_%s.png' % name)

def check(g):
    """Pools and land stay consistent with what is drawn."""
    for c in range(D.HCOLS * 2):
        h, cc = c // D.HCOLS, c % D.HCOLS
        tg = g.strips[c]
        col = [g.cells[h * D.HCOLS * D.ROWS + r * D.HCOLS + cc] for r in range(D.ROWS)]
        assert list(tg.tiles) == col, c
        plain = len(set(col)) == 1 and col[0] in (L.GRASS, L.MUD)
        assert plain or g.moving[c], ('still column with detail', c, col)
        if g.moving[c]:
            assert tg.y == D.TOP - D.CW + g.off[h], (c, tg.y, g.off[h])
        assert D.TOP - D.CW <= tg.y <= D.TOP and tg.x == c * D.CW
    for i in range(D.MAX_FOES):
        assert g.e_spr[i].hidden == (not g.e_kind[i]), i
    for i in range(D.MAX_SHOTS):
        assert g.s_spr[i].hidden == (not g.s_on[i]), i
    for i in range(D.MAX_EBULLETS):
        assert g.b_spr[i].hidden == (not g.b_on[i]), i
    for i in range(D.MAX_GROUND):
        assert g.g_spr[i].hidden == (not g.g_on[i]), i
    # redraw cost: the columns of the half that moved
    moving.append(sum(g.moving[g.turn * D.HCOLS:(g.turn + 1) * D.HCOLS]))

def fresh(seed=1, stage=0):
    random.seed(seed)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    a.input.held[A] = a.input.held[B] = False
    g = G.Game(a); g.setup()
    g.stage = stage
    if stage:
        g._set_sections(D.STAGES[stage % len(D.STAGES)][1])
    g._start_stage(); g.banner.set(''); g.banner_t = 0
    g.wave_t = g.ground_t = 1e9; g.stage_t = -1e9
    return g

def step(g, n=1, x=0, y=0, hold_a=False, b=False):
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

def foe(g, kind=D.SCOUT, dx=0, dy=-40, mode=D.STRAIGHT, vy=0):
    i = g._add_foe(kind, mode, g.px + 1 + dx, g.py + dy, 0, vy)
    assert i >= 0
    g.e_fire[i] = 1e9
    return i

# ------------------------------------------------------------------ scenarios
def scenarios():
    g = G.Game(a); g.setup(); snap(g, 'ready')
    fakes.press(A); fakes.release(A); a.input.update(DT); g.update(DT)
    assert g.state == 'play' and g.banner.lines[1].text == 'WESTERN FRONT'
    snap(g, 'stage1')

    # every kind of country scrolls past
    names = ('fields', 'river', 'village', 'railway', 'forest', 'front')
    for sec, name in enumerate(names):
        g = fresh(10 + sec)
        g.invuln = 1e9
        g._set_sections((sec,)); g.ground_t = 0.5
        step(g, 190)
        assert g.section == sec
        snap(g, 'land_%s' % name)

    # guns kill a scout; a triplane takes two hits
    g = fresh(); i = foe(g)
    step(g, 6, hold_a=True)
    assert g.kills == 1 and g.score == 100, (g.kills, g.score)
    g = fresh(); i = foe(g, D.FOKKER)
    g._hit_foe(i, 1); assert g.e_kind[i] == D.FOKKER and g.e_spr[i][0] == D.F_FLASH
    g._hit_foe(i, 1); assert not g.e_kind[i] and g.score == 200

    # formations
    for w, name in ((0, 'vee'), (1, 'snake'), (2, 'dive'), (3, 'strafe'), (4, 'loop'),
                    (5, 'rear'), (6, 'marked')):
        g = fresh(20 + w); g.invuln = 1e9
        real = random.randrange
        if w < 6:
            random.randrange = lambda n, w=w: w
            g.wave_n = 4
        else:
            g.wave_n = 1
        g.stage_t = 30.0
        g._wave()
        random.randrange = real
        g.stage_t = -1e9
        assert sum(1 for k in g.e_kind if k) >= 2, name
        step(g, {0: 36, 1: 45, 2: 34, 3: 40, 4: 44, 5: 30, 6: 34}[w])
        snap(g, 'wave_%s' % name)
        step(g, 220)
        assert not any(g.e_kind), (name, g.e_kind, g.e_x, g.e_y)

    # marked plane drops triple guns, which fire a spread
    g = fresh(); i = foe(g, D.MARKED, 0, -40)
    g._hit_foe(i, 5)
    assert g.pick_kind == D.P_GUNS
    snap(g, 'pickup')
    for _ in range(80):
        step(g)
        if g.spread: break
    assert g.spread and g.gun_text.text == 'TRIPLE'
    step(g, 6, hold_a=True); snap(g, 'triple')
    assert sum(1 for s in g.s_on if s == 2) >= 2

    # each other power-up
    g = fresh()
    g._collect(D.P_SPEED); assert g.fast
    g._collect(D.P_LIFE); assert g.lives == 4
    g._collect(D.P_ROLL); assert g.rolls == 5
    for k in range(4):
        foe(g, D.SCOUT, -60 + k * 35, -50)
    g._enemy_shot(80, 40, 0, 40)
    # a bomb pickup is carried, not set off; SELECT drops one
    g._collect(D.P_BOMB)
    assert g.bombs == 2 and sum(1 for k in g.e_kind if k) == 4
    g._collect(D.P_BOMB); g._collect(D.P_BOMB)
    assert g.bombs == D.MAX_BOMBS and g.roll_text.text == 'R5  B3'
    fakes.press(SELECT); fakes.release(SELECT)
    step(g)
    assert not any(g.e_kind) and not any(g.b_on) and g.kills == 4 and g.bombs == 2
    snap(g, 'bomb')
    g.bombs = 0; i = foe(g)
    fakes.press(SELECT); fakes.release(SELECT)
    step(g)
    assert g.e_kind[i] and g.bombs == 0

    # a hit costs energy; a roll dodges everything and uses one up
    g = fresh()
    g._enemy_shot(g.px + 7, g.py + 4, 0, 10); step(g)
    assert g.energy == 2 and g.state == 'play'
    g = fresh()
    step(g, 1, b=True)
    assert g.rolls == 2
    for k in range(17):
        g._enemy_shot(g.px + 7, g.py + 6, 0, 0)
        step(g)
        if k == 7: snap(g, 'roll')
        g._clear_bullets()
    assert g.energy == 3
    step(g, 30); assert g.roll_t <= 0 and g.player[0] == 0 and g.p_group.scale == 1
    g.rolls = 0; step(g, 1, b=True); assert g.roll_t <= 0

    # lose all energy, then all lives
    g = fresh()
    for life in range(3):
        while g.state == 'play':
            g.invuln = 0; g._hurt()
        if life == 0: step(g, 3); snap(g, 'shot_down')
        step(g, 36)
    assert g.state == 'over' and g.lives == 0
    snap(g, 'over')
    g = fresh(); g.add_score(D.EXTRA_LIFE); assert g.lives == 4

    # ground targets, balloon and train
    g = fresh(); g._set_sections((D.RAILWAY,)); g.invuln = 1e9
    step(g, 160)
    g._add_train()
    g._add_ground(D.G_GUN, 56, 0); g._add_ground(D.G_BALLOON, 90, 1)
    step(g, 30); g._add_ground(D.G_FUEL, 58, 0); g._add_ground(D.G_TENT, 88, 1)
    step(g, 35)
    snap(g, 'targets')
    s0 = g.score
    for j in range(D.MAX_GROUND):
        if g.g_on[j]: g._hit_ground(j, 9)
    g._hit_train(9)
    assert g.score - s0 == 300 + 350 + 400 + 150 + 500, g.score - s0
    snap(g, 'wrecks')
    # bullets reach a ground target too
    g = fresh(); j = g._add_ground(D.G_TENT, int(g.px) + 1, 0); g.g_y[j] = 40.0
    step(g, 20, hold_a=True)
    assert g.g_kind[j] == D.G_WRECK

    # the Red Baron: every trick, then downed
    g = fresh(); g.stage_t = D.BARON_AT; g.wave_t = 0; g.invuln = 1e9
    step(g, 2)
    assert g.big == D.BARON and g.phase == 1
    modes = set()
    for k in range(1400):
        step(g, 1, x=0.6 if (k // 40) % 2 else -0.6)
        if g.big_mode not in modes:
            modes.add(g.big_mode)
        if g.big_mode == BS.STALK and sum(g.b_on) >= 2 and 'baron' not in done:
            done.add('baron'); snap(g, 'red_baron')
        if g.big_mode == BS.BEHIND and g.big_y < 90 and 'behind' not in done:
            done.add('behind'); snap(g, 'red_baron_behind')
        if g.big_mode == BS.FAN and 'fan' not in done:
            done.add('fan')
        if g.big_mode == BS.STALK and 'fan' in done and sum(g.b_on) >= 5 and 'fanshot' not in done:
            done.add('fanshot'); snap(g, 'red_baron_fan')
    assert modes == {0, 1, 2, 3, 4}, modes
    for _ in range(300):
        g._hit_big(1)
        if g.big_roll > 0:
            if 'rolled' not in done:
                done.add('rolled'); step(g, 4); snap(g, 'red_baron_roll')
            hp = g.big_hp; g._hit_big(1); assert g.big_hp == hp
            step(g, 16); g.big_wait = 0
        if g.big_dead > 0: break
    assert 'rolled' in done
    step(g, 20)
    assert not g.big and g.phase == 2 and g.boss_bar.hidden

    # both bosses, then the stage clears and the next one starts
    for stage, kind, name in ((0, D.GOTHA, 'gotha'), (1, D.ZEPPELIN, 'zeppelin')):
        g = fresh(30 + stage, stage); g.invuln = 1e9
        g.phase = 2; g.phase_t = 1e9; g.stage_t = 0; g.wave_t = 0
        step(g, 2)
        assert g.big == kind and g.phase == 3
        step(g, 130)
        g.wave_t = 1e9
        snap(g, 'boss_%s' % name)
        # shots from below do damage
        hp = g.big_hp
        g.px = g.big_x + BS.BIG_W[kind] // 2 - 7
        step(g, 12, hold_a=True)
        assert g.big_hp < hp, (g.big_hp, hp)
        g._hit_big(999); step(g, 12); snap(g, 'boss_%s_dying' % name)
        step(g, 30)
        assert g.state == 'clear', (g.state, g.big, g.phase)
        snap(g, '%s_clear' % name)
        step(g, 62)
        assert g.state == 'play' and g.stage == stage + 1 and g.phase == 0
        step(g, 3); snap(g, 'stage%d' % (stage + 2))
    # the boss going down as you are shot down still clears the stage
    g = fresh(); g.phase = 3; g._start_big(D.GOTHA); step(g, 40)
    g._hit_big(999); g.energy = 1; g.invuln = 0; g._hurt()
    step(g, 70)
    assert g.state in ('clear', 'play') and g.phase in (4, 0) and not g.big, (g.state, g.phase)
    print('scenarios OK')

# ------------------------------------------------------------------ bot game
def bot(g):
    px, py = g.px, g.py
    targets = [(g.e_x[i] + 6, g.e_y[i]) for i in range(D.MAX_FOES) if g.e_kind[i]]
    if g.big:
        targets.append((g.big_x + BS.BIG_W[g.big] // 2, g.big_y))
    if g.pick_kind:
        want, wy = g.pick_x, g.pick_y
    else:
        above = [t for t in targets if D.TOP - 5 < t[1] < py - 12]
        want = max(above, key=lambda t: t[1])[0] - 7 if above else 72
        wy = 96
    threat = 0
    for i in range(D.MAX_EBULLETS):
        if g.b_on[i] and abs(g.b_x[i] - px - 7) < 9 and -22 < g.b_y[i] - py < 14:
            threat += 1
            want = px + (18 if g.b_x[i] < px + 7 else -18)
    for i in range(D.MAX_FOES):
        if g.e_kind[i] and abs(g.e_x[i] - px) < 14 and -26 < g.e_y[i] - py < 10:
            threat += 1
    fakes.JOY[0] = 32768 + int(max(-1, min(1, (want - px) / 6.0)) * 32700)
    fakes.JOY[1] = 32768 + int(max(-1, min(1, (wy - py) / 8.0)) * 32700)
    fakes.KEYQ.append(fakes._Ev(A, bool(targets)))
    if sum(1 for k in g.e_kind if k) >= 4 and g.bombs and random.random() < 0.05:
        fakes.press(SELECT); fakes.release(SELECT)
    if threat > 1 and g.rolls and g.roll_t <= 0 and random.random() < 0.5:
        fakes.press(B); fakes.release(B)

def long_run():
    random.seed(SEED)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    a.input.held[A] = a.input.held[B] = False
    g = G.Game(a)
    st = {'last': 0.0, 'lives': 3, 'deaths': [], 'stages': [], 'stage': 0, 'peak': 0}
    class Done(Exception): pass
    def hook(t):
        if t - st['last'] < DT * 0.9:
            return
        st['last'] = t
        check(g)
        if g.state == 'ready':
            fakes.press(A); fakes.release(A)
            return
        if g.state in ('play', 'clear'):
            bot(g)
            if not MORTAL:
                g.invuln = max(g.invuln, 0.1)
        if g.lives < st['lives']:
            st['deaths'].append((round(t), g.stage + 1))
        st['lives'] = g.lives
        if g.stage != st['stage']:
            st['stage'] = g.stage; st['stages'].append(round(t))
        busy = sum(1 for k in g.e_kind if k) + sum(g.b_on)
        if busy > st['peak']:
            st['peak'] = busy
            if t > 8: snap(g, 'busy')
        if t > 600 or (g.state == 'over' and g.timer > 1):
            print('t=%.0f state=%s score=%d stage=%d lives=%d kills=%d stages cleared at %s' % (
                t, g.state, g.score, g.stage + 1, g.lives, g.kills, st['stages']))
            print('deaths=%d %s' % (len(st['deaths']), st['deaths']))
            raise Done
    fakes.HOOK[0] = hook
    try:
        g.run()
    except Done:
        pass
    fakes.HOOK[0] = None
    assert MORTAL or st['stages'], 'bot never cleared a stage'

scenarios()
long_run()
m = sorted(moving)
print('columns redrawn per frame (of 10 in a half): mean %.1f, 90%% under %d, max %d' % (
    sum(m) / len(m), m[len(m) * 9 // 10], m[-1]))
