"""Space Battle: scripted scenario checks, a bot game and screenshots.
  python src/sim/run_space.py            checks + bot that cannot die
  python src/sim/run_space.py mortal     checks + bot with real lives
"""
import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
fakes.install()
from arcade.menu import Arcade
from arcade.inputs import A
import games.space as G
import games.space_foes as F
import games.space_beam as M

G.VOICE_DIR = os.path.join(SIM, '..', 'board', 'voice') + os.sep
MORTAL = 'mortal' in sys.argv
SEED = int(([a for a in sys.argv[1:] if a.isdigit()] or ['5'])[0])
a = Arcade()
DT = 1 / 30


def snap(g, name):
    fakes.save_png(fakes.render(g.root), SIM + '/shot_space_%s.png' % name)


def fresh(stage=1, seed=1):
    random.seed(seed)
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    a.input.held[:] = [False] * 4
    g = G.Game(a); g.setup()
    g.logo.hidden = True
    g.stage = stage - 1
    g._next_stage()
    return g


def step(g, n=1, x=0.0, hold_a=False):
    for _ in range(n):
        fakes.JOY[0] = 32768 + int(x * 32700)
        a.input.update(DT)
        a.input.held[A] = hold_a
        g.update(DT)
        a.sound.update(DT)


def until(g, cond, limit=2000, **kw):
    for _ in range(limit):
        if cond():
            return
        step(g, **kw)
    raise AssertionError('condition never met')


def formed(stage=2):
    """A wave sitting in formation, with no dives of its own."""
    g = fresh(stage)
    until(g, lambda: g.state == 'play')
    g.fleet.dive_t = 1e9
    g.safe_t = 1e9                     # they shoot as they arrive
    until(g, lambda: all(e.state == F.FORM for e in g.fleet.all))
    g.safe_t = 0.0
    for shot in g.bombs:
        shot.stop()
    return g


def start_beam(g):
    boss = g.fleet.all[1]
    g.fleet._dive(boss, g.ship_x, True)
    until(g, lambda: g.beam.state == M.BEAMING)
    return boss


def checks():
    g = formed()
    assert g.fleet.alive() == 20
    snap(g, 'formation')

    # shooting: a bee dies in one hit, a boss needs two
    bee = g.fleet.all[12]
    before = g.score
    g._strike(bee)
    assert bee.state == F.OFF and g.score == before + 50
    boss = g.fleet.all[0]
    g._strike(boss)
    assert boss.state == F.FORM and boss.tg[0] >= 6
    g._strike(boss)
    assert boss.state == F.OFF

    # dives come back to their place
    g = formed()
    e = g.fleet.all[8]
    g.fleet._dive(e, g.ship_x, False)
    g.safe_t = 1e9
    until(g, lambda: e.state == F.RETURN)
    until(g, lambda: e.state == F.FORM)

    # an unused beam closes and the boss goes home
    g = formed()
    boss = start_beam(g)
    g.safe_t = 1e9
    until(g, lambda: g.beam.state == M.IDLE)
    assert boss.state in (F.RETURN, F.FORM) and g.lives == 3 and g.beam.beam.hidden

    # capture: lose a life, the boss carries your ship home
    g = formed()
    boss = start_beam(g)
    snap(g, 'beam')
    until(g, lambda: g.beam.state == M.HELD)
    assert g.lives == 2 and g.beam.holder is boss and g.caption.lines[0].text == 'YOUR FIGHTER IS MINE!'
    until(g, lambda: g.alive and boss.state == F.FORM)
    snap(g, 'captive')
    # rescue: shoot the captor while it swoops
    g.safe_t = 1e9
    g.fleet._dive(boss, g.ship_x, False)
    step(g, 10)
    g._strike(boss)
    before = g.score
    g._strike(boss)
    assert g.score == before + 800 and g.beam.state == M.FREE
    g.safe_t = 0.0
    for b in g.bombs:
        b.stop()
    for other in g.fleet.all:
        if other is not boss:
            other.gone()
    until(g, lambda: g.dual)
    assert g.caption.lines[0].text == 'FIGHTER RESCUED!' and g.lives == 2
    step(g, 1)
    assert not g.wing.hidden
    snap(g, 'dual')
    # a pair fires two at once, and a hit costs one ship but no life
    for s in g.shots:
        s.stop()
    g.fire_t = 0
    g._fire()
    assert sum(s.on for s in g.shots) == 2
    g._hit_ship(g.ship_x - 4)
    assert not g.dual and g.alive and g.lives == 2

    # captor shot in formation: the fighter is lost
    g = formed()
    boss = start_beam(g)
    until(g, lambda: g.beam.state == M.HELD)
    until(g, lambda: boss.state == F.FORM)
    g._strike(boss); g._strike(boss)
    assert g.beam.state == M.IDLE and g.beam.ship.hidden and not g.dual

    # boss shot while pulling you up: you drop back, no life lost
    g = formed()
    boss = start_beam(g)
    until(g, lambda: g.beam.state == M.CATCHING)
    g._strike(boss); g._strike(boss)
    assert g.beam.state == M.IDLE and not g.held and g.lives == 3

    # your own shot can destroy the captive
    g = formed()
    boss = start_beam(g)
    until(g, lambda: g.beam.state == M.HELD)
    until(g, lambda: boss.state == F.FORM)
    step(g)
    assert g.beam.hit_by(g.beam.x + 5, g.beam.y + 4) and g.beam.state == M.IDLE

    # the last life: no beam, and being hit ends the game with the spoken line
    g = formed()
    g.lives = 1
    assert not g.beam.available(g)
    g.safe_t = 0.0
    g._hit_ship(g.ship_x)
    until(g, lambda: g.state == 'over')
    assert g.ended and g.caption.lines[0].text == 'GAME OVER,'
    snap(g, 'over')

    # challenge stage: no bombs, no ramming, perfect bonus
    g = fresh(3)
    assert g.caption.lines[0].text == 'CHALLENGE STAGE!'
    snap(g, 'challenge_intro')
    until(g, lambda: g.state == 'play')
    step(g, 150)
    snap(g, 'challenge')
    assert not any(b.on for b in g.bombs)
    g2 = fresh(3)
    until(g2, lambda: g2.state == 'play')
    until(g2, lambda: g2.state == 'clear')
    assert g2.lives == 3 and g2.banner.lines[0].text == 'HITS 0 OF 20'
    for e in g.fleet.all:
        if e.state != F.OFF:
            e.state = F.PASS
            g._strike(e)
    g.hits = 20
    before = g.score
    g._stage_cleared()
    assert g.score == before + 5000 and g.banner.lines[0].text == 'PERFECT!'

    # extra life
    g = formed()
    g.add_score(10000)
    assert g.lives == 4

    # speech: plays when sound is on, effects wait, teardown closes the file
    a.sound.enabled = True
    try:
        g = fresh(1)
        g.say('fight')
        assert a.sound.speaking
        a.sound.play('shoot')
        assert not a.sound._queue
        a.sound._audio.playing = False
        a.sound.update(DT)
        assert not a.sound.speaking
        for key in G.LINES:
            g.say(key)
            assert a.sound.speaking, ('no voice file', key)
        g.teardown()
        assert not a.sound.speaking
        assert a.sound.say(G.VOICE_DIR + 'missing.wav') is False and a.sound._ok
    finally:
        a.sound.enabled = False
    # sound off: captions still show, nothing is opened
    g = fresh(1)
    g.say('rescued')
    assert not a.sound.speaking and g.caption.lines[0].text == 'FIGHTER RESCUED!'
    # the start screen
    g = G.Game(a); g.setup(); snap(g, 'title')
    print('scenario checks OK')


def bot(seconds=600):
    g = fresh(1, SEED)
    deaths = [0]
    real = g._lose_ship

    def lose():
        deaths[0] += 1
        real()
        if not MORTAL:
            g.lives = 3
    g._lose_ship = lose
    top = captures = rescues = 0
    shot = 0
    for n in range(int(seconds / DT)):
        # chase the nearest thing, dodge what is falling
        targets = [e for e in g.fleet.all if e.state > F.WAIT]
        x = 0.0
        if targets:
            t = max(targets, key=lambda e: e.y if e.state != F.DIVE or e.y < 80 else 0)
            x = max(-1.0, min(1.0, (t.x + 5 - g.ship_x) / 8))
        for b in g.bombs:
            if b.on and b.y > 75 and abs(b.x - g.ship_x) < 9:
                x = 1.0 if b.x < g.ship_x else -1.0
        step(g, x=x, hold_a=True)
        top = max(top, g.stage)
        captures += g.beam.state == M.CATCHING
        rescues += g.dual
        assert g.fleet.alive() <= 20
        assert 0 <= g.ship_x <= 160
        for e in g.fleet.all:
            if e.state != F.OFF and e.state != F.WAIT:
                assert -60 < e.x < 220 and -40 < e.y < 160, (e.x, e.y, e.state)
        if n % 900 == 450 and shot < 6:
            shot += 1
            snap(g, 'play%d' % (n // 900))
        if g.state == 'over':
            break
    print('bot: stage %d, score %d, deaths %d, %.0f s, capture frames %d, dual frames %d'
          % (top, g.score, deaths[0], n * DT, captures, rescues))
    assert top >= (2 if MORTAL else 6)


checks()
bot()
