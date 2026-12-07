import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import games.grub as G
a = Arcade()
g = G.Game(a)
class Done(Exception): pass
shots={'t3':3,'t12':12,'t30':30,'t50':50}
taken=set(); last=[0]; stats={'maxseg':0}
fakes.press(G.A)
def hook(t):
    if t-last[0] < 0.033: return
    last[0]=t
    # bot: slide under the lowest grub segment, stay in the zone
    best=None
    for i in range(G.MAX_SEG):
        if g.s_on[i]:
            if best is None or g.s_y[i]>g.s_y[best]: best=i
    fakes.JOY[0]=fakes.JOY[1]=32768
    if best is not None and g.alive:
        tx=g.s_x[best]
        if tx>g.px+2: fakes.JOY[0]=65535
        elif tx<g.px-2: fakes.JOY[0]=0
        if g.py < 112: fakes.JOY[1]=65535
    if g.state=='over' and not a.input.held[G.A] and g.timer>0.1: pass
    stats['maxseg']=max(stats['maxseg'],g._segs_left())
    for n,s in shots.items():
        if t>s and n not in taken:
            taken.add(n); fakes.save_png(fakes.render(g.root),SIM + '/shot_grub_%s.png'%n)
    if t>62 or (g.state=='over' and g.timer>1):
        print('done t=%.1f state=%s score=%d level=%d lives=%d segs=%d'%(t,g.state,g.score,g.level,g.lives,g._segs_left())); raise Done
fakes.HOOK[0]=hook
try: g.run()
except Done: pass
fakes.save_png(fakes.render(g.root),SIM + '/shot_grub_end.png')
