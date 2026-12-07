import sys, random, math
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import games.rocks as R
a = Arcade()
g = R.Game(a)
class Done(Exception): pass
shots={'t5':5,'t20':20,'t40':40}
taken=set(); last=[0]
def hook(t):
    if t-last[0] < 0.033: return
    last[0]=t
    # bot: aim at nearest rock, fire, thrust sometimes
    fakes.KEYQ.clear()
    if fakes.starting(g): return
    best=None;bd=1e9
    for k in range(3):
        for i in range(R.ROCK_POOL[k]):
            if g.r_on[k][i]:
                dx=g._wd(g.r_x[k][i],g.sx,160);dy=g._wd(g.r_y[k][i],g.sy,128)
                d=dx*dx+dy*dy
                if d<bd:bd=d;best=(dx,dy)
    fakes.JOY[0]=fakes.JOY[1]=32768
    held=a.input.held
    if best and g.alive:
        want=math.atan2(best[0],-best[1])
        diff=(want-g.ang+math.pi)%(2*math.pi)-math.pi
        if diff>0.15: fakes.JOY[0]=65535
        elif diff<-0.15: fakes.JOY[0]=0
        if bd>50*50 and t%6<1: fakes.JOY[1]=0
        if abs(diff)<0.3 and not held[R.A]: fakes.press(R.A)
    if int(t*3)%2==0 and held[R.A]: fakes.release(R.A)
    for n,s in shots.items():
        if t>s and n not in taken:
            taken.add(n); fakes.save_png(fakes.render(g.root),SIM + '/shot_rocks_%s.png'%n)
    if t>75 or g.ended and g._ended_t>1:
        print('done t=%.1f state=%s score=%d level=%d lives=%d'%(t,g.state,g.score,g.level,g.lives)); raise Done
fakes.HOOK[0]=hook
try: g.run()
except Done: pass
fakes.save_png(fakes.render(g.root),SIM + '/shot_rocks_end.png')
