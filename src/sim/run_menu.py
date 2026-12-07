import sys, types
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
import fakes
fakes.install()
mode = sys.argv[1] if len(sys.argv) > 1 else 'flash'
if mode == 'sd':   # pretend the card mounts
    b = sys.modules['board']; b.SD_CS='D4'; b.SPI=lambda: object()
    sys.modules['sdcardio'] = types.SimpleNamespace(SDCard=lambda s,c: types.SimpleNamespace(deinit=lambda: None))
    m = {}
    def mount(v,p): m['x']=1
    def gm(p):
        if 'x' not in m: raise OSError
    sys.modules['storage'] = types.SimpleNamespace(VfsFat=lambda c: c, mount=mount, getmount=gm)
import builtins, os
ro = builtins.open
def fo(p, mode='r', *a, **k):
    if isinstance(p, str) and p.startswith('/sd'): p = TMP + '/' + p.replace('/', '_')
    elif isinstance(p, str) and p.startswith('/') and 'w' in mode and not p.endswith('.png'): p = TMP + '/flash_save.json'
    return ro(p, mode, *a, **k)
builtins.open = fo
class Done(Exception): pass
def hook(t):
    if t > 0.5:
        fakes.save_png(fakes.render(sys.modules['displayio'].__dict__.get('ROOT') or ROOT[0]), SIM + '/shot_menu_%s.png' % mode); print('hook fired', ROOT[0]); raise Done
ROOT = [None]
import arcade.gfx as gfx
orig = gfx.Screen.show
def show(self, g): ROOT[0] = g; orig(self, g)
gfx.Screen.show = show
fakes.HOOK[0] = hook
from arcade import menu
try: menu.main()
except Done: pass
