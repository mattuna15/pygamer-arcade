import sys
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
fakes.install()
from arcade.menu import Arcade
from arcade.inputs import START
import games.rocks as R, games.invaders as I
class Done(Exception): pass
for name,mod in (('rocks',R),('inv',I)):
    a=Arcade(); g=mod.Game(a); st={'p':False}; t0=[None]
    def hook(t):
        if t0[0] is None: t0[0]=t
        t-=t0[0]
        if t>0.5 and 'r' not in st:
            st['r']=1; fakes.save_png(fakes.render(g.root),SIM + '/ov_%s_ready.png'%name)
            fakes.KEYQ.clear(); fakes.starting(g)      # begin
        if t>1.0 and not st['p']:
            st['p']=True; fakes.press(START)            # pause
        if t>1.2 and 'q' not in st:
            st['q']=1; fakes.save_png(fakes.render(g.root),SIM + '/ov_%s_pause.png'%name); raise Done
        if t>1.3: raise Done
    fakes.HOOK[0]=hook
    try: g.run()
    except Done: pass
    fakes.HOOK[0]=None

for name,mod in (('rocks',R),('inv',I)):
    a=Arcade(); g=mod.Game(a); g.setup(); g._game_over(); g.state='over'
    fakes.save_png(fakes.render(g.root),SIM + '/ov_%s_over.png'%name)
