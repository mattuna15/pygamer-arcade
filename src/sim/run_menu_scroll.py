"""Scrolling menu: walk down and up the list, check the cursor stays visible,
the arrows are right and it wraps; save screenshots of both ends."""
import sys
import os, tempfile
SIM = os.path.dirname(os.path.abspath(__file__)); TMP = tempfile.mkdtemp()
sys.path.insert(0, SIM); sys.path.insert(0, os.path.join(SIM, '..', 'board'))
from arcade import config; config.SAVE_FILE = os.path.join(TMP, 'arcade_save.json')
import fakes
disp = fakes.install()
import os as _os
_ld = _os.listdir
_os.listdir = lambda p='.': _ld(os.path.join(SIM, '..', 'board', 'games')) if p == '/games' else _ld(p)
import arcade.gfx as gfx
from arcade import menu

class Done(Exception): pass
N = len(menu.GAMES)
# joystick moves: 5 down (to the last game), 1 down (wrap), 1 up (wrap back), 2 up
moves = ['down'] * (N - 1) + ['down', 'up', 'up', 'up']
st = {'n': 0, 'i': 0, 'sel': 0}

def rows_and_arrows():
    root = disp.root_group
    texts, arrows = [], []
    for node in root:
        if isinstance(node, fakes.Group) and len(node) == 1 and node.y >= 26 and node.y < 86 and node.x == 4:
            grid = node[0]
            texts.append(''.join(gfx._ORDER[t] for t in grid.tiles).rstrip())
        if isinstance(node, fakes.TileGrid) and node.x == 149:
            arrows.append(not node.hidden)
    return texts, arrows

def verify(tag):
    texts, (up, down) = rows_and_arrows()
    assert len(texts) == menu.VISIBLE, texts
    cur = [t for t in texts if t.startswith('>')]
    assert len(cur) == 1 and menu.GAMES[st['sel']][2] in cur[0], (st['sel'], texts)
    top = [g[2] for g in menu.GAMES].index(texts[0][2:16].strip())
    assert up == (top > 0) and down == (top + menu.VISIBLE < N), (top, up, down)
    print('%-6s sel=%d top=%d up=%d down=%d' % (tag, st['sel'], top, up, down))

def shot(name):
    fakes.save_png(fakes.render(disp.root_group), SIM + '/shot_menu_%s.png' % name)

def hook(t):
    if disp.root_group is None:      # still mounting the (absent) SD card
        return
    st['n'] += 1
    phase = st['n'] % 4
    if phase == 1:
        fakes.JOY[1] = 32768
    elif phase == 2:
        if st['i'] == 0 and st['n'] == 2:
            verify('start'); shot('top')
        if st['i'] >= len(moves):
            raise Done
        m = moves[st['i']]; st['i'] += 1
        fakes.JOY[1] = 65535 if m == 'down' else 0
        st['sel'] = (st['sel'] + (1 if m == 'down' else -1)) % N
        st['move'] = m
    elif phase == 0 and st['i']:
        verify(st['move'])
        if st['i'] == N - 1:
            shot('bottom')

fakes.HOOK[0] = hook
try: menu.main()
except Done: pass
print('menu scroll OK, %d games' % N)
