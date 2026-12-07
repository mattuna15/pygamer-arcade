import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import games.chomp as G
random.seed(3)
FAST = len(sys.argv) > 1 and sys.argv[1] == 'fast'
a = Arcade()
g = G.Game(a)
class Done(Exception): pass
last=[0]; ev=set(); st={'maxlvl':1,'deaths':0,'lives':3}
def shot(name):
    if name not in ev:
        ev.add(name); fakes.save_png(fakes.render(g.root),SIM + '/shot_chomp_%s.png'%name)
def bfs_dir(avoid_ghosts):
    c0,r0=g.p_c,g.p_r
    danger=set()
    if avoid_ghosts:
        for i in range(4):
            if g.g_st[i]==G.G_NORMAL and not g.g_fr[i]:
                for dc in range(-3,4):
                    for dr in range(-3,4):
                        if abs(dc)+abs(dr)<=3: danger.add(((g.g_c[i]+dc)%G.COLS,g.g_r[i]+dr))
    seen={(c0,r0):-1}; q=[(c0,r0)]
    while q:
        nq=[]
        for c,r in q:
            if g.dots[r*G.COLS+c] and (c,r)!=(c0,r0) or ((c,r)==(g.fruit_c,g.fruit_r) and not g.fruit.hidden if hasattr(g,'fruit_c') else False):
                x=(c,r)
                while seen[x]!=-1 and seen[x][0]!=(c0,r0) if False else False: pass
                # walk back
                path=(c,r)
                while True:
                    prev=seen[path]
                    if prev[0]==(c0,r0): return prev[1]
                    path=prev[0]
            for d in range(4):
                if not g._free(c,r,d): continue
                n=((c+G.DX[d])%G.COLS,r+G.DY[d])
                if n in seen or n in danger: continue
                seen[n]=((c,r),d if (c,r)==(c0,r0) else seen[(c,r)][1]); nq.append(n)
        q=nq
    return None
cache={'t':0,'d':None,'tile':None}
def hook(t):
    if t-last[0] < 0.033: return
    last[0]=t
    if g.lives<st['lives']: st['deaths']+=1; st['lives']=g.lives; shot('death%d'%st['deaths'])
    st['maxlvl']=max(st['maxlvl'],g.level)
    if g.state=='ready' and t<0.2: fakes.press(G.A)
    if FAST and g.state=='play' and g.dots_left>6 and t>2:
        for i in range(G.COLS*G.ROWS):
            if g.dots[i]==1 and g.dots_left>6:
                g.dots[i]=0; g.grid[i%G.COLS,i//G.COLS]=G.T_EMPTY; g.dots_left-=1
    if g.fright>3 : shot('power')
    if g.state=='clear': shot('clear%d'%g.level)
    if g.state=='ready' and g.level==2: shot('level2')
    if any(s==G.G_EATEN for s in g.g_st): shot('eaten')
    if g.fruit_n and not g.fruit.hidden: shot('fruit')
    tile=(g.p_c,g.p_r)
    if cache['tile']!=tile or g.p_d<0:
        cache['tile']=tile
        # first 15s: ignore ghosts (to show a death); then evade
        d=bfs_dir(t>(2 if FAST else 15))
        if d is None: d=bfs_dir(False)
        cache['d']=d
    d=cache['d']; fakes.JOY[0]=fakes.JOY[1]=32768
    if d is not None:
        if d==1: fakes.JOY[0]=0
        elif d==3: fakes.JOY[0]=65535
        elif d==0: fakes.JOY[1]=0
        else: fakes.JOY[1]=65535
    if t in ev: pass
    if t>(60 if FAST else 90) or (g.state=='over' and g.timer>1):
        print('done t=%.1f state=%s score=%d level=%d lives=%d dots=%d deaths=%d maxlvl=%d'%(t,g.state,g.score,g.level,g.lives,g.dots_left,st['deaths'],st['maxlvl'])); print(sorted(ev)); raise Done
fakes.HOOK[0]=hook
try: g.run()
except Done: pass
fakes.save_png(fakes.render(g.root),SIM + '/shot_chomp_end%s.png'%('_fast' if FAST else ''))
