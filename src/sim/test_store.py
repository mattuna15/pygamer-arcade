"""Strict test of arcade/store.py SD-card saving with fake sdcardio/storage."""
import sys, os, types, builtins, tempfile, json, shutil
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '..', 'board'))
import fakes
fakes.install()

tmp = tempfile.mkdtemp()
flash = os.path.join(tmp, 'flash'); sd = os.path.join(tmp, 'sd')
os.makedirs(flash); os.makedirs(sd)
state = {'sd_dir': True, 'flash_ro': True, 'card': True, 'fat': True, 'spi_calls': 0}
real_open, real_listdir = builtins.open, os.listdir

def remap(p):
    if p.startswith('/sd'): return sd + p[3:]
    if p.startswith('/'): return flash + p
    return p
def fopen(p, mode='r', *a, **k):
    if isinstance(p, str) and p.startswith('/'):
        if p.startswith('/sd'):
            if not state['mounted']: raise OSError(2)
        elif 'w' in mode and state['flash_ro']: raise OSError(30, 'read-only')
        p = remap(p)
    return real_open(p, mode, *a, **k)
def flistdir(p='.'):
    if p == '/sd':
        if not state['mounted']:
            if state['sd_dir']: return []      # empty mount-point folder on flash
            raise OSError(2)
        return real_listdir(sd)
    return real_listdir(p)
def fmkdir(p, *a):
    assert p == '/sd'
    if state['flash_ro']: raise OSError(30, 'read-only')
    state['sd_dir'] = True
os.mkdir = fmkdir
builtins.open = fopen; os.listdir = flistdir

class SDCard:
    def __init__(s, spi, cs):
        assert spi is not None and cs is not None
        if not state['card']: raise OSError('no SD card')
class Vfs:
    def __init__(s, dev):
        if not state['fat']: raise OSError(19)
board = sys.modules['board']
board.SD_CS = 'SDCS'; board.SCK = 's'; board.MOSI = 'o'; board.MISO = 'i'
board.SPI = lambda: object()
sys.modules['sdcardio'] = types.SimpleNamespace(SDCard=SDCard)
def mount(vfs, path):
    assert path == '/sd'
    if not state['sd_dir']: raise RuntimeError('Mount point directory missing')
    state['mounted'] = True
def getmount(path):
    if not state['mounted']: raise OSError(22, 'no mount')
    return object()
sys.modules['storage'] = types.SimpleNamespace(VfsFat=Vfs, mount=mount, getmount=getmount)

from arcade import store as S

def fresh(**kw):
    state.update(mounted=False, flash_ro=True, card=True, fat=True, sd_dir=True); S.LAST_ERR = ''; state.update(kw)
    for d in (sd, flash):
        for f in os.listdir(d): os.remove(os.path.join(d, f))
    return S.Store()

# 1. card present, flash read-only: saves to SD, no warning, survives reboot
s = fresh(); assert s.persistent and s.on_sd
assert s.submit('rocks', 120); assert s.persistent
state['mounted'] = False                 # simulate reboot
s2 = S.Store(); assert s2.on_sd and s2.get_hi('rocks') == 120
assert json.load(real_open(sd + '/arcade_save.json'))['hi']['rocks'] == 120
# 2. no card, flash read-only: warning shows
s = fresh(card=False); assert not s.on_sd and not s.persistent
# 3. no card, flash writable: flash fallback, no warning
s = fresh(card=False, flash_ro=False); assert s.persistent
s.submit('invaders', 50); assert os.path.exists(flash + '/arcade_save.json')
# 4. card not FAT -> quiet fallback
s = fresh(fat=False); assert not s.on_sd and not s.persistent
# 5. no SD_CS on this build -> quiet fallback to flash
del board.SD_CS
s = fresh(flash_ro=False); assert not s.on_sd and s.persistent
board.SD_CS = 'SDCS'
# 6. SD write fails mid-run but flash ok -> still persistent
s = fresh(flash_ro=False)
real_sd_open = fopen
def bad(p, mode='r', *a, **k):
    if isinstance(p, str) and p.startswith('/sd') and 'w' in mode: raise OSError(5)
    return real_sd_open(p, mode, *a, **k)
builtins.open = bad
s.submit('rocks', 9); assert s.persistent
builtins.open = real_sd_open
# 7. card wakes up late (fails first 2 mount attempts) -> still on SD, no warning
n=[0]; orig=SDCard.__init__
def slow(self, spi, cs):
    n[0]+=1
    if n[0]<=2: raise OSError('not ready')
    orig(self, spi, cs)
SDCard.__init__=slow
builtins.open = real_sd_open
s = fresh(); assert s.on_sd and s.persistent, (s.on_sd, s.persistent)
SDCard.__init__=orig
# 8. no /sd folder + flash read-only (USB): clear reason shown, nothing crashes
s = fresh(sd_dir=False); assert not s.on_sd and S.LAST_ERR.startswith('MOUNT:RuntimeError'), S.LAST_ERR
assert s.status().startswith('NO SD: MOUNT:RuntimeError')
# 9. no /sd folder but flash writable: the folder is created, card works
s = fresh(sd_dir=False, flash_ro=False); assert s.on_sd and s.persistent and state['sd_dir']
# 10. second Store in the same boot (card already mounted) still works
s2 = S.Store(); assert s2.on_sd
print('store tests OK')
builtins.open = real_open; shutil.rmtree(tmp)
