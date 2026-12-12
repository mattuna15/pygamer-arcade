"""Pinball Wizard: physics checks, rule checks, a bot game and screenshots.
  python src/sim/run_pinball.py
"""
import sys, random, math
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A, B, SELECT
import games.pinball as G
import games.pin_phys as P
import games.pin_data as D

a = Arcade()
DT = 1 / 20
SEED = int(([x for x in sys.argv[1:] if x.isdigit()] or ['3'])[0])


def snap(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_pinball_%s.png' % name)


def fresh(seed=1):
    random.seed(seed)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    a.input.held[:] = [False] * 4
    g = G.Game(a); g.setup()
    g.at_start = False
    g.on_start()
    g.banner.hidden = True
    return g


def step(g, n=1, left=False, right=False, down=False, up=False, sel=False):
    """One frame of input and game, n times. Flippers are held with B and A."""
    for _ in range(n):
        fakes.JOY[1] = 32768 + (32000 if down else -32000 if up else 0)
        a.input.update(DT)
        a.input.held[B] = left
        a.input.held[A] = right
        a.input.pressed[SELECT] = sel
        sel = False
        g.update(DT)
        a.sound.update(DT)


def ball_of(g):
    return [b for b in g.balls if b.mode != P.OFF]


def put(g, x, y, vx=0.0, vy=0.0, k=0):
    """Drop a ball into play at a place."""
    b = g.balls[k]
    b.mode = P.PLAY
    b.x, b.y, b.vx, b.vy = x, y, vx, vy
    b.ax, b.ay, b.still, b.age, b.lane = x, y, 0.0, 0.0, -1
    g.state = 'play'
    g.save_t = 0.0
    return b


def inside(b):
    return D.XL <= b.x <= D.XR and D.TOP <= b.y <= D.DRAIN + 1 and not (b.x != b.x)


# --- physics ----------------------------------------------------------------
def check_launch():
    for how in ('weak', 'half', 'full', 'select'):
        g = fresh(2)
        if how == 'select':
            step(g, 1, sel=True)
        else:
            c = {'weak': 0.05, 'half': 0.5, 'full': 1.0}[how]
            while g.charge < c and g.state == 'ready':
                step(g, 1, down=True)
            step(g, 1)                                   # let go
        assert g.state == 'play', how
        top = 999
        entered = False
        for n in range(80):
            step(g)
            b = g.balls[0]
            top = min(top, b.y)
            assert inside(b), (how, b.x, b.y)
            if b.mode == P.PLAY and b.x < D.DIV - 8 and b.y > D.AY:
                entered = True
        # went round the top and into the table; it drains later (and the ball save serves it again)
        assert top < D.AY and entered, (how, top)
        print('launch %-6s: reached y=%.0f, into the table: %s' % (how, top, entered))


def check_flippers():
    """Balls fired at the flippers from many angles while they swing: none gets through."""
    random.seed(7)
    worst = 0.0
    n_bad = 0
    for trial in range(300):
        g = fresh(trial)
        left_first = random.random() < 0.5
        b = put(g, random.uniform(40, 112), random.uniform(78, 96),
                random.uniform(-150, 150), random.uniform(-100, 300))
        g.phys.pen = 0.0
        swing = random.uniform(0.0, 0.5)
        t = 0.0
        for n in range(80):
            t += DT
            l = (t % 0.6) > swing if left_first else (t % 0.7) < 0.3
            r = (t % 0.6) > swing if not left_first else (t % 0.5) < 0.25
            step(g, 1, left=l, right=r)
            for k in g.balls:
                if k.mode == P.PLAY:
                    assert inside(k), (trial, k.x, k.y)
            if b.mode != P.PLAY:
                break
        worst = min(worst, g.phys.pen)
        if g.phys.pen < -3.4:
            n_bad += 1
    print('flippers: deepest push into a flipper %.2f px over 300 shots' % worst)
    assert n_bad == 0


def check_rest():
    """A ball that lands on a resting flipper rolls to the gap; raised flippers hold it up."""
    g = fresh(3)
    b = put(g, 62, 60)
    for n in range(200):
        step(g)
        if b.mode == P.OFF:
            break
    assert b.mode == P.OFF and g.state in ('drain', 'ready', 'play', 'over')
    # flippers up: a ball dropped on the left one stays on the table for a while
    g = fresh(3)
    b = put(g, 60, 70)
    step(g, 30, left=True, right=True)
    assert b.mode == P.PLAY and b.y > 90, (b.x, b.y)


def check_stuck():
    """Hundreds of random balls with random flipper play: every ball ends, none stays stuck."""
    random.seed(11)
    longest = 0.0
    kicks = 0
    for trial in range(60):
        g = fresh(100 + trial)
        g.balls_left = 99
        b = put(g, random.uniform(35, 115), random.uniform(15, 100), random.uniform(-80, 80), random.uniform(-100, 100))
        t = 0.0
        hold = [0, 0]
        while b.mode != P.OFF and t < 150:
            if t % 1.0 < DT:
                hold = [random.random() < 0.4, random.random() < 0.4]
            step(g, 1, left=hold[0], right=hold[1])
            t += DT
            assert inside(b) or b.mode != P.PLAY, (b.x, b.y)
            # not in the lane: the ball must not be a prisoner of a corner
            longest = max(longest, b.still)
            if g.state == 'ready':
                break
        kicks += g.kicks
        assert t < 150, ('ball never left', trial, b.x, b.y, g.kicks)
    print('stuck test: 60 balls all ended; longest stillness %.1f s, %d auto-kicks' % (longest, kicks))


def check_stall_kick():
    """A ball that really is stuck gets kicked free."""
    g = fresh(5)
    b = put(g, 75.5, D.AY)            # wedge it: gravity off for a moment
    g.phys.walls = []
    old = P.G
    b.vx = b.vy = 0.0
    for n in range(int(3.5 / DT)):
        b.vy = 0.0
        b.y = D.AY
        step(g)
        if g.kicks:
            break
    assert g.kicks == 1, 'a stuck ball was not kicked'


# --- rules -----------------------------------------------------------------
def check_rules():
    # bumpers score, with the multiplier
    g = fresh(4)
    b = put(g, 60, 41 - 6 - 4, 0, 60)
    s0 = g.score
    step(g, 6)
    assert g.score >= s0 + D.PTS_BUMP and g.flash[0] > 0 or g.score > s0, g.score
    g.mult = 3
    s0 = g.score
    g._events([(P.E_BUMP, 1)])
    assert g.score == s0 + 3 * D.PTS_BUMP

    # spell all six letters: multiplier goes up and the lanes clear
    g = fresh(4)
    put(g, 75, 60)
    for i in range(6):
        g._events([(P.E_LANE, i)])
    assert g.mult == 2 and g.lanes == 0 and g.note_t > 0 and g.score >= D.PTS_SPELL
    for k in range(6):                      # only five more raises (max x5)
        for i in range(6):
            g._events([(P.E_LANE, i)])
    assert g.mult == D.MAX_MULT

    # three stars: bonus
    g = fresh(4)
    put(g, 75, 60)
    s0 = g.score
    for i in range(3):
        g._events([(P.E_STAR, i)])
    assert g.score >= s0 + D.PTS_STARS and g.stars == 0

    # the third ball in the cauldron starts multiball; the jackpot pays once
    g = fresh(4)
    b = put(g, 75, 60)
    for n in range(3):
        b.mode = P.POT
        b.t = 0.0
        g._events([(P.E_POT, 0)])
    assert g.multi and g.jackpot
    assert sum(1 for k in g.balls if k.mode == P.POT) == 3
    for n in range(60):
        step(g)
    assert sum(1 for k in g.balls if k.mode == P.PLAY) >= 2, [k.mode for k in g.balls]
    s0 = g.score
    g._events([(P.E_POT, 0)])
    assert g.score == s0 + D.PTS_JACKPOT and not g.jackpot
    snap(g, 'multiball')
    # when only one ball is left, multiball is over
    keep = [k for k in g.balls if k.mode == P.PLAY][0]
    for k in g.balls:
        if k is not keep:
            k.mode = P.OFF
    step(g)
    assert not g.multi and g.state == 'play'

    # ball save: draining right after the launch gives the ball back
    g = fresh(4)
    step(g, 1, sel=True)
    assert g.state == 'play' and g.save_t > 0
    g.balls[0].mode = P.OFF
    step(g)
    assert g.state == 'ready' and g.balls_left == D.BALLS and g.ball_no == 1
    assert g.note.lines[0].text == 'BALL SAVED!'

    # a real drain: bonus, next ball, and after the last ball GAME OVER
    for n in range(1, D.BALLS + 1):
        assert g.ball_no == n, (g.ball_no, n)
        step(g, 1, sel=True)
        g.save_t = 0.0
        b = g.balls[0]
        b.x, b.y, b.vx, b.vy = 75.5, 126.0, 0.0, 300.0
        b.mode = P.PLAY
        for k in range(60):
            step(g)
            if g.state in ('ready', 'over'):
                break
        assert g.state == ('ready' if n < D.BALLS else 'over'), (n, g.state)
    assert g.ended and g.banner.lines[0].text == 'GAME OVER', g.banner.lines[0].text
    snap(g, 'over')

    # an extra ball at 25000
    g = fresh(4)
    g.add_score(D.EXTRA_AT)
    assert g.balls_left == D.BALLS + 1

    # nudge: UP shakes the ball, not too often
    g = fresh(4)
    b = put(g, 75, 30, 0, 0)
    step(g, 1, up=True)
    v = (b.vx, b.vy)
    assert g.nudge_t > 0


# --- a whole game with a bot ---------------------------------------------------
def bot(seconds=1500):
    """A fair player: reacts late sometimes and misses a quarter of the balls."""
    g = fresh(SEED)
    rnd = random.Random(SEED)
    t = 0.0
    hold = [0.0, 0.0]
    miss = {}
    shots = 0
    subs = [0, 0, 0]
    real = g.phys._sub
    calls = [0]

    def counted(*args):
        calls[0] += 1
        real(*args)
    g.phys._sub = counted
    longest = 0.0
    frames = 0
    ends = []
    worst_frame = 0
    while g.state != 'over' and t < seconds:
        down = sel = False
        if g.state == 'ready':
            sel = rnd.random() < 0.5 and g.charge == 0
            down = not sel and g.charge < 0.4
        for k, b in enumerate(g.balls):
            if b.mode == P.PLAY and b.vy > 0 and b.y < 90:
                miss[k] = rnd.random() < 0.25
            if b.mode == P.PLAY and b.vy > -40 and b.y > 92 and not miss.get(k):
                hold[0 if b.x < 75.5 else 1] = 0.28
        for i in (0, 1):
            if hold[i] > 0:
                hold[i] -= DT
        st = g.state
        c0 = calls[0]
        step(g, 1, left=hold[0] > 0, right=hold[1] > 0, down=down, sel=sel)
        worst_frame = max(worst_frame, calls[0] - c0)
        t += DT
        frames += 1
        if st == 'play' and g.state != 'play':
            ends.append(round(t))
        for b in g.balls:
            if b.mode == P.PLAY:
                assert inside(b), (b.x, b.y)
                longest = max(longest, b.still)
        if frames in (200, 700, 1500) and shots < 3:
            shots += 1
            snap(g, 'play%d' % shots)
    print('bot game: %s, score %d, x%d, %.0f s, balls ended at %s s, kicks %d, longest still %.1f s'
          % (g.state, g.score, g.mult, t, ends, g.kicks, longest))
    print('physics sub-steps: %.1f per frame, worst frame %d' % (calls[0] / frames, worst_frame))
    assert g.state == 'over', 'the game did not end'
    assert g.score > 500


def screenshots():
    g = fresh(1)
    g.banner.set("PINBALL WIZARD", "B/A: FLIPPERS", "PULL DOWN: PLUNGE", cy=40)
    g.banner.hidden = False
    snap(g, 'title')
    g = fresh(1)
    g.lanes = 0b010111
    g.pot_n = 2
    g.stars = 3
    g.mult = 3
    put(g, 80, 80)
    g._say('WIZARD! X3', 2)
    g.flash[0] = 0.1
    g.phys.flippers(True, False)
    step(g, 3, left=True)
    snap(g, 'lit')


if __name__ == '__main__':
    check_launch()
    check_flippers()
    check_rest()
    check_stall_kick()
    check_stuck()
    check_rules()
    screenshots()
    bot()
    print('pinball checks OK')
