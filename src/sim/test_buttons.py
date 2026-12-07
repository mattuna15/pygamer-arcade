"""The shared button rules, checked on every game through its real run() loop.
START starts, pauses, resumes and leaves GAME OVER; SELECT quits from the
start screen or the pause screen; A and B never do any of those. In the menu
A or START launches, and the press that launched a game never starts it."""
import sys, os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
fakes.install()
from arcade import menu
from arcade.inputs import A, B, START, SELECT


class Done(Exception):
    pass


def tap(key):
    fakes.press(key)
    fakes.release(key)


def drive(g, steps):
    """Run g, doing one step per frame. True if the game quit by itself."""
    fakes.KEYQ.clear()
    it = iter(steps(g))

    def hook(t):
        try:
            next(it)
        except StopIteration:
            raise Done
    fakes.HOOK[0] = hook
    try:
        g.run()
        return True
    except Done:
        return False
    finally:
        fakes.HOOK[0] = None


def frames(n=3):
    for _ in range(n):
        yield


def begin(g):
    yield from frames()
    tap(START)
    yield from frames()
    assert not g.at_start and not g.paused, (g.ID, 'START did not start')


def full_round(g):
    updates = [0]
    real = g.update

    def counted(dt):
        updates[0] += 1
        real(dt)
    g.update = counted
    # start screen: only START begins, nothing runs until then
    yield from frames()
    for key in (A, B):
        tap(key)
        yield from frames()
        assert g.at_start and updates[0] == 0, (g.ID, 'key started the game', key)
    assert g._prompt.lines[0].text == 'START: PLAY' and not g._prompt.hidden
    yield from begin(g)
    assert updates[0] > 0 and g._prompt.hidden, g.ID
    # pause: only START resumes
    tap(START)
    yield from frames()
    assert g.paused, g.ID
    assert [t.text for t in g._pause.lines] == ['PAUSED', 'START: RESUME', 'SELECT: QUIT']
    n = updates[0]
    for key in (A, B):
        tap(key)
        yield from frames()
        assert g.paused and updates[0] == n, (g.ID, 'key resumed', key)
    tap(START)
    yield from frames()
    assert not g.paused and updates[0] > n, g.ID
    # game over: START (after a short hold) is the only way out
    g._game_over() if hasattr(g, '_game_over') else (setattr(g, 'state', 'over'), g.finish(g.banner))
    tap(START)                       # too soon: ignored, and it must not pause
    yield from frames()
    assert g.ended and not g.paused, g.ID
    yield from frames(40)
    for key in (A, B, SELECT):
        tap(key)
        yield from frames()
    hint = g.banner.lines[1].text
    if hint == 'NEW HIGH SCORE!':
        assert g._prompt.lines[0].text == 'START: MENU' and not g._prompt.hidden, g.ID
    else:
        assert hint == 'START: MENU', (g.ID, hint)
    tap(START)
    yield from frames()
    raise AssertionError('%s: START did not leave GAME OVER' % g.ID)


def quit_from_pause(g):
    yield from begin(g)
    tap(START)
    yield from frames()
    tap(SELECT)
    yield from frames()
    raise AssertionError('%s: SELECT did not quit from pause' % g.ID)


def quit_from_start(g):
    yield from frames()
    tap(SELECT)
    yield from frames()
    raise AssertionError('%s: SELECT did not quit from the start screen' % g.ID)


arcade = menu.Arcade()
for mod, gid, _, _ in menu.GAMES:
    m = getattr(__import__('games.' + mod), mod)
    for scored in (0, 50):           # without and with a new high score
        g = m.Game(arcade)
        if scored:
            def steps(g, n=scored):
                it = full_round(g)
                next(it)
                g.add_score(n)
                yield
                yield from it
        else:
            steps = full_round
        assert drive(g, steps), gid
    assert drive(m.Game(arcade), quit_from_pause), gid
    assert drive(m.Game(arcade), quit_from_start), gid
    print(gid, 'OK')

# --- the menu -----------------------------------------------------------------
launched = []
menu._available = lambda: [True] * len(menu.GAMES)    # no /games on the desktop
menu._launch = lambda a, mod, title: launched.append(mod)
for key in (A, START):
    del launched[:]
    n = [0]

    def hook(t, key=key):
        n[0] += 1
        if n[0] == 3:
            tap(key)
        if n[0] == 8:
            raise Done
    fakes.KEYQ.clear()
    fakes.HOOK[0] = hook
    try:
        menu.main()
    except Done:
        pass
    fakes.HOOK[0] = None
    assert len(launched) == 1, ('menu launch', key, launched)
print('menu OK')
print('button tests OK')
