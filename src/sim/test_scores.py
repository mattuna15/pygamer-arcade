"""High-score handling is in the framework: test it for every game.
Scenarios: SD card present, no SD (flash writable), no SD + flash read-only;
game over, quit from pause, crash mid-game, score below the saved best,
and an old save file ({"hi": {"invaders": 10}}) still being read."""
import sys, os, types, builtins, tempfile, json, shutil
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '..', 'board'))
import fakes
fakes.install()

tmp = tempfile.mkdtemp()
flash = os.path.join(tmp, 'flash'); sd = os.path.join(tmp, 'sd')
os.makedirs(flash); os.makedirs(sd)
state = {'sd_dir': True, 'flash_ro': True, 'card': True, 'mounted': False}
real_open, real_listdir = builtins.open, os.listdir

def remap(p):
    return sd + p[3:] if p.startswith('/sd') else flash + p
def fopen(p, mode='r', *a, **k):
    if isinstance(p, str) and p.startswith('/') and not p.startswith(tmp):
        if p.startswith('/sd'):
            if not state['mounted']: raise OSError(2)
        elif 'w' in mode and state['flash_ro']: raise OSError(30, 'read-only')
        p = remap(p)
    return real_open(p, mode, *a, **k)
def flistdir(p='.'):
    if p == '/sd':
        if not state['mounted']:
            if state['sd_dir']: return []      # empty mount-point folder on flash
            raise OSError(2)
        return real_listdir(sd)
    return real_listdir(p)
def fmkdir(p, *a):
    assert p == '/sd'
    if state['flash_ro']: raise OSError(30, 'read-only')
    state['sd_dir'] = True
os.mkdir = fmkdir
builtins.open = fopen; os.listdir = flistdir

class SDCard:
    def __init__(s, spi, cs):
        if not state['card']: raise OSError('no SD card')
board = sys.modules['board']
board.SD_CS = 'SDCS'; board.SCK = 's'; board.MOSI = 'o'; board.MISO = 'i'
board.SPI = lambda: object()
sys.modules['sdcardio'] = types.SimpleNamespace(SDCard=SDCard)
def mount(vfs, path): state['mounted'] = True
def getmount(path):
    if not state['mounted']: raise OSError(22, 'no mount')
    return object()
sys.modules['storage'] = types.SimpleNamespace(VfsFat=lambda d: d, mount=mount, getmount=getmount)

from arcade.menu import Arcade
from arcade.inputs import A, START, SELECT
import games.invaders, games.rocks, games.grub, games.bonk, games.raider, games.rascal
GAMES = (games.invaders, games.rocks, games.grub, games.bonk, games.raider, games.rascal)

def disk(where):
    try:
        with real_open((sd if where == 'sd' else flash) + '/arcade_save.json') as f:
            return json.load(f)
    except Exception:
        return None

def setup(card, flash_ro, preset=None):
    state.update(mounted=False, flash_ro=flash_ro, card=card)
    for d in (sd, flash):
        for f in real_listdir(d): os.remove(os.path.join(d, f))
    if preset:
        d = sd if card else flash
        with real_open(d + '/arcade_save.json', 'w') as f: json.dump(preset, f)

class Crash(Exception): pass

def play(mod, script):
    """Run one game; script(g, frame) is called every frame."""
    arcade = Arcade()
    g = mod.Game(arcade)
    n = [0]
    fakes.KEYQ.clear(); fakes.JOY[0] = fakes.JOY[1] = 32768
    def hook(t):
        if fakes.starting(g):
            return
        n[0] += 1
        script(g, n[0])
        if n[0] > 600: raise AssertionError('game did not end')
    fakes.HOOK[0] = hook
    err = None
    try:
        g.run()
    except Crash as e:
        err = e
    fakes.HOOK[0] = None
    return g, arcade, err

def ends_by_gameover(g, f):
    if f == 2: g.add_score(1234)
    if f == 3:
        assert g.hud.score.text == 'SCORE 01234', g.hud.score.text
        g._game_over()
    if f > 5 and g.ended and g._ended_t > 0.9 and f % 3 == 0:
        fakes.press(START)

def ends_by_pause(g, f):
    if f == 2: g.add_score(777)
    if f == 3: fakes.press(START)
    if f == 5: assert g.paused; fakes.press(SELECT)

def ends_by_crash(g, f):
    if f == 2: g.add_score(555)
    if f == 4: raise Crash()

for mod in GAMES:
    gid = mod.Game.ID
    # 1. SD present, flash read-only (USB plugged in)
    for name, script, want in (('game over', ends_by_gameover, 1234),
                               ('pause quit', ends_by_pause, 777),
                               ('crash', ends_by_crash, 555)):
        setup(True, True)
        g, a, err = play(mod, script)
        d = disk('sd')
        assert d and d['hi'].get(gid) == want, (gid, name, d)
        assert g.new_hi and a.store.persistent and a.store.on_sd
        assert (err is not None) == (name == 'crash')
        if name == 'game over':
            assert g.banner.lines[1].text == 'NEW HIGH SCORE!', g.banner.lines[1].text
        assert disk('flash') is None                   # flash untouched
        # reboot: the new best is loaded and shown in the HUD
        state['mounted'] = False
        a2 = Arcade(); g2 = mod.Game(a2); g2.setup()
        assert g2.hi == want and g2.hud.hi.text == 'HI %05d' % want, g2.hud.hi.text
    # 2. no SD, flash writable
    setup(False, False)
    g, a, _ = play(mod, ends_by_pause)
    assert disk('flash')['hi'][gid] == 777 and a.store.persistent and not a.store.on_sd
    # 3. no SD, flash read-only: nothing saved, nothing crashes, warning flag set
    setup(False, True)
    g, a, _ = play(mod, ends_by_gameover)
    assert not a.store.persistent and a.store.get_hi(gid) == 1234 and g.new_hi
    # 4. score below the saved best: not a new high, best untouched
    setup(True, True, {'hi': {gid: 5000}, 'sound': False, 'lights': True})
    g, a, _ = play(mod, ends_by_gameover)
    assert not g.new_hi and disk('sd')['hi'][gid] == 5000
    assert g.banner.lines[1].text == 'START: MENU'
    assert g.hi == 5000
    # 5. zero score saves nothing
    setup(True, True)
    g, a, _ = play(mod, lambda g, f: (fakes.press(START) if f == 2 else fakes.press(SELECT) if f == 4 else None))
    assert disk('sd')['hi'].get(gid, 0) == 0 and not g.new_hi
    print(gid, 'OK')

# 6. old-format file keeps the stored Invaders score, other games unaffected
setup(False, False, {'lights': True, 'hi': {'invaders': 10}, 'sound': True})
g, a, _ = play(games.invaders, lambda g, f: (g.add_score(5) if f == 2 else fakes.press(START) if f == 3 else fakes.press(SELECT) if f == 5 else None))
assert g.hi == 10 and not g.new_hi and disk('flash')['hi']['invaders'] == 10
setup(False, False, {'lights': True, 'hi': {'invaders': 10}, 'sound': True})
g, a, _ = play(games.invaders, ends_by_pause)
d = disk('flash'); assert d['hi']['invaders'] == 777 and d['sound'] is True, d
print('all score tests OK')
builtins.open = real_open; shutil.rmtree(tmp)
