import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
random.seed(3)
from arcade.menu import Arcade
from arcade.inputs import A, B, START
import games.invaders as inv

arcade = Arcade()
arcade.sound.enabled = True  # exercise sound code path too
g = inv.Game(arcade)
shots = {1.0: 'ready', 6.0: 'play6', 30.0: 'play30'}
state = {'nextshot': sorted(shots), 'frame': 0}
mode = sys.argv[1] if len(sys.argv) > 1 else 'bot'
maxt = float(sys.argv[2]) if len(sys.argv) > 2 else 120

class Done(Exception): pass

def bot(t):
    if fakes.starting(g): return
    # chase the column of the lowest alien; always hold fire
    st = g
    sx = g.ship.x + 4
    tgt = 80
    cols = [c for c in range(inv.COLS) if any(g.alive[r][c] for r in range(inv.ROWS))]
    if cols and g.count:
        c = min(cols, key=lambda c: abs(g.fleet.x + c*inv.CELL_W + 7 - sx))
        tgt = g.fleet.x + c*inv.CELL_W + 7
    fakes.JOY[0] = 32768 + (20000 if tgt > sx + 2 else -20000 if tgt < sx - 2 else 0)
    if not g.input.held[A]:
        fakes.press(A)
    for nt in list(state['nextshot']):
        if t >= nt:
            fakes.save_png(fakes.render(g.root), SIM + '/shot_%s.png' % shots[nt])
            state['nextshot'].remove(nt)
    if t > maxt or g.ended and g._ended_t > 1.0:
        fakes.save_png(fakes.render(g.root), SIM + '/shot_end.png')
        print('end t=%.1f state=%s score=%d level=%d lives=%d count=%d' % (t, g.state, g.score, g.level, g.lives, g.count))
        raise Done
fakes.HOOK[0] = bot
try:
    g.run()
except Done:
    pass
