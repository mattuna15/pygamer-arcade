import sys, random
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
from arcade.menu import Arcade
import games.toad as G
random.seed(5)
FAST = len(sys.argv) > 1 and sys.argv[1] == 'fast'
a = Arcade(); g = G.Game(a)
class Done(Exception): pass
ev=set(); st={'lives':3,'deaths':0,'level':1,'bays':0,'hop':0}
last=[0]; tog=[0]
def shot(name):
    if name not in ev:
        ev.add(name); fakes.save_png(fakes.render(g.root),SIM + '/shot_toad_%s.png'%name)
def safe_at(row, x, tt):
    """would toad at (row,x) be safe tt seconds from now"""
    ln=g.lane_of[row]
    if ln is None: return True
    L=ln.L; v=ln.vx*g.spd
    for i in range(ln.n):
        ix=(ln.off+v*tt+i*ln.sp)%L-ln.w
        if ln.vehicle:
            if x+9>ix+1-3 and x+1<ix+ln.w-1+3: return False
        else:
            cx=x+5+ (v*tt if False else 0)
            if ix+4<=cx<=ix+ln.w-4:
                if ln.diving:
                    # avoid diving: check phase at tt..tt+1.5
                    ok=all(ln.dive_frame(i,g.clock+tt+d)<2 for d in (0,.5,1.0,1.5))
                    if not ok: return False
                return True
    return ln.vehicle
def hook(t):
    if t-last[0]<0.033: return
    last[0]=t
    if fakes.starting(g): return
    if g.lives<st['lives']:
        st['deaths']+=1; st['lives']=g.lives; print('death t=%.1f row=%d x=%.0f'%(t,g.trow,g.tx), [round(v) for v in (g.lane_of[g.trow].xs if g.lane_of[g.trow] else [])], g.lane_of[g.trow].w if g.lane_of[g.trow] else 0); shot('death%d_%s'%(st['deaths'],'squash' if g.toad[0]==2 else 'splash'))
    if g.state=='play' and g.lives<2 and st['deaths']>=2:
        g.lives=3; st['lives']=3; g.hud.set_lives(3)
    if g.nfilled>st['bays']: shot('bay%d'%g.nfilled)
    st['bays']=g.nfilled
    if g.level>st['level']: st['level']=g.level; shot('level%d'%g.level)
    if g.state=='clear': shot('clear')
    if g.state=='ready' and t<0.2: shot('ready')
    if g.fly_bay>=0: shot('fly')
    if g.ended and g._ended_t>0.3: shot('over')
    fakes.JOY[0]=fakes.JOY[1]=32768
    tog[0]^=1
    if g.state=='play' and tog[0]:
        reckless = t<(6 if not FAST else 0) 
        row=g.trow
        # scripted deaths: first squash on road, later drown
        if 8<t<14 and not FAST:
            # deliberately hop into the river
            if row>6 and not safe_at(row-1,g.tx,0.2) : pass
        if FAST and g.nfilled<4 and st['deaths']>=2:
            # teleport to bay, then real hop
            if row>1:
                g.trow=1; g.tx=float(G.BAYS[g.nfilled]); g._place()
                # put it on a log: just hop, may drown; make it safe by placing on lane support
        want=None
        if FAST and g.nfilled<4 and st['deaths']>=2 and t>2*(g.nfilled+1)+8:
            g._fill(g.nfilled); return
        nd=st['deaths']
        nxt=row-1
        qs=(0.1,0.25,0.4)
        careless = (nd==0 and nxt>=7) or (nd==1 and nxt==5 and row==6)
        if row==1:
            tgt=[b for k,b in enumerate(G.BAYS) if not g.filled[k]]
            if tgt:
                b=min(tgt,key=lambda b:abs(b-g.tx))
                if abs(b-g.tx)<=5: want='up'
                else:
                    want='left' if b<g.tx else 'right'
                    if not safe_at(1,g.tx+(-10 if want=='left' else 10),0.1): want=None
        elif 1<=row<=5 and (g.tx<25 or g.tx>125) and safe_at(row,g.tx+(10 if g.tx<25 else -10),0.1) and safe_at(row,g.tx+(10 if g.tx<25 else -10),0.3):
            want='right' if g.tx<25 else 'left'
        elif careless or all(safe_at(nxt,g.tx,q) for q in qs):
            want='up'
        else:
            here=all(safe_at(row,g.tx,q) for q in qs[:3]) or row in (6,12)
            if not here:
                # must move: any safe neighbour
                for key,(tr,tx2) in (('left',(row,g.tx-10)),('right',(row,g.tx+10)),('down',(min(row+1,12),g.tx))):
                    if 0<=tx2<=150 and all(safe_at(tr,tx2,q) for q in (0.1,0.25,0.4)):
                        want=key;break
            else:
                for key,(dx) in (('left',-10),('right',10)):
                    nx=g.tx+dx
                    if 0<=nx<=150 and all(safe_at(nxt,nx,q) for q in qs) and safe_at(row,nx,0.1):
                        want=key;break
        if want=='up': fakes.JOY[1]=0
        elif want=='down': fakes.JOY[1]=65535
        elif want=='left': fakes.JOY[0]=0
        elif want=='right': fakes.JOY[0]=65535
    if g.state=='over' or t>(110 if not FAST else 80):
        print('done t=%.1f state=%s score=%d level=%d lives=%d deaths=%d bays=%d'%(t,g.state,g.score,g.level,g.lives,st['deaths'],g.nfilled)); print(sorted(ev)); raise Done
fakes.HOOK[0]=hook
try: g.run()
except Done: pass
fakes.save_png(fakes.render(g.root),SIM + '/shot_toad_end%s.png'%('_fast' if FAST else ''))
