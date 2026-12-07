import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import arcade.menu as menu
import games.invaders as inv
# menu screenshot
a = Arcade()
class Done(Exception): pass
n=[0]
def hook(t):
    n[0]+=1
    if n[0]==3:
        fakes.save_png(fakes.render(disp.root_group), SIM + '/shot_menu.png'); raise Done
fakes.HOOK[0]=hook
try: menu.main()
except Done: pass
# wave clear + level 2
g = inv.Game(a); fired=[0]
def hook2(t):
    if fakes.starting(g): return
    if g.state=='play' and g.count>0 and fired[0]<2:
        for r in range(inv.ROWS):
            for c in range(inv.COLS):
                if g.alive[r][c]: g._kill_alien(r,c)
        fired[0]+=1
    if g.level==2 and g.state=='play':
        fakes.save_png(fakes.render(g.root), SIM + '/shot_l2.png'); print('level2 ok'); raise Done
    if t>60: print("timeout", g.state, g.level, g.count); raise Done
fakes.HOOK[0]=hook2
try: g.run()
except Done: pass
