"""Leaving a game must free it: no game module may stay loaded or stay
referenced by the `games` package, or the board runs out of memory after a
few different games."""
import sys, os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
fakes.install()
from arcade import menu, game

errors = []
menu._error_screen = lambda arcade, title, err: errors.append((title, repr(err)))
game.Game.run = lambda self: self.setup()       # load, build, leave

arcade = menu.Arcade()
for mod, _, title, _ in menu.GAMES:
    menu._launch(arcade, mod, title)
    loaded = [k for k in sys.modules if k.startswith('games.')]
    held = [n for n in dir(sys.modules['games']) if not n.startswith('__')]
    assert not errors, errors
    assert not loaded and not held, (mod, 'still loaded', loaded, held)
    print(mod, 'unloaded')
print('unload OK')
