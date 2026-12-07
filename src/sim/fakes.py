"""Minimal desktop stand-ins for CircuitPython modules, with a PNG renderer."""
import sys, types, time, zlib, struct

W, H = 160, 128
VT = [0]  # virtual nanoseconds
HOOK = [None]

def _install_time():
    time.monotonic_ns = lambda: VT[0]
    def sleep(s):
        VT[0] += int(s * 1e9)
        if HOOK[0]:
            HOOK[0](VT[0] / 1e9)
    time.sleep = sleep

class Palette:
    def __init__(self, n): self.c = [0]*n; self.t = set()
    def __setitem__(self, i, v): self.c[i] = v
    def __getitem__(self, i): return self.c[i]
    def __len__(self): return len(self.c)
    def make_transparent(self, i): self.t.add(i)

class Bitmap:
    def __init__(self, w, h, n): self.width=w; self.height=h; self.d=[0]*(w*h)
    def __setitem__(self, k, v):
        x, y = k; assert 0 <= x < self.width and 0 <= y < self.height, (k, self.width, self.height); self.d[y*self.width+x] = v
    def __getitem__(self, k):
        x, y = k; assert 0 <= x < self.width and 0 <= y < self.height, k; return self.d[y*self.width+x]
    def fill(self, v): self.d = [v]*len(self.d)


class _IntXY:
    def _chk(self, n, v):
        if not isinstance(v, int) or isinstance(v, bool):
            raise TypeError("can't convert %s to int" % type(v).__name__)
        object.__setattr__(self, n, v)
    def __setattr__(self, n, v):
        if n in ("x", "y"):
            self._chk(n, v)
        else:
            object.__setattr__(self, n, v)

class Group(_IntXY, list):
    def __init__(self, scale=1, x=0, y=0):
        super().__init__(); self.scale=scale; self.x=x; self.y=y; self.hidden=False

class TileGrid(_IntXY):
    def __init__(self, bitmap, pixel_shader=None, width=1, height=1, tile_width=None, tile_height=None, default_tile=0, x=0, y=0):
        self.bitmap=bitmap; self.shader=pixel_shader; self.pixel_shader=pixel_shader; self.gw=width; self.gh=height
        self.tw=tile_width or bitmap.width; self.th=tile_height or bitmap.height
        self.tiles=[default_tile]*(width*height); self.x=x; self.y=y; self.hidden=False; self.flip_x=False; self.flip_y=False
        self.per_row = bitmap.width // self.tw
    def __setitem__(self, k, v):
        if isinstance(k, tuple): k = k[1]*self.gw + k[0]
        assert 0 <= k < len(self.tiles); self.tiles[k] = v
    def __getitem__(self, k):
        if isinstance(k, tuple): k = k[1]*self.gw + k[0]
        return self.tiles[k]

class Rectangle(_IntXY):
    def __init__(self, pixel_shader, width, height, x, y, color_index=0):
        self.shader=pixel_shader; self.w=width; self.h=height; self.x=x; self.y=y; self.ci=color_index; self.hidden=False
    @property
    def width(self): return self.w
    @width.setter
    def width(self, v):
        assert isinstance(v, int) and v > 0; self.w = v
    @property
    def height(self): return self.h
    @height.setter
    def height(self, v):
        assert isinstance(v, int) and v > 0; self.h = v

def render(root):
    img = [[(0,0,0)]*W for _ in range(H)]
    def put(x, y, col):
        if 0 <= x < W and 0 <= y < H: img[y][x] = ((col>>16)&255, (col>>8)&255, col&255)
    def walk(node, ox, oy, sc):
        if getattr(node, 'hidden', False): return
        if isinstance(node, Group):
            for ch in node: walk(ch, ox + node.x*sc, oy + node.y*sc, sc*node.scale)
        elif isinstance(node, Rectangle):
            for yy in range(node.h):
                for xx in range(node.w):
                    for a in range(sc):
                        for b in range(sc): put(ox+(node.x+xx)*sc+a, oy+(node.y+yy)*sc+b, node.shader[node.ci])
        elif isinstance(node, TileGrid):
            bx0 = ox + int(node.x)*sc; by0 = oy + int(node.y)*sc
            for gi, t in enumerate(node.tiles):
                gx, gy = gi % node.gw, gi // node.gw
                tx = (t % node.per_row) * node.tw; ty = (t // node.per_row) * node.th
                for yy in range(node.th):
                    for xx in range(node.tw):
                        v = node.bitmap[tx+xx, ty+yy]
                        if v in node.shader.t: continue
                        # flip_x / flip_y mirror the whole grid, as displayio does
                        px_, py_ = gx*node.tw+xx, gy*node.th+yy
                        if node.flip_x: px_ = node.gw*node.tw - 1 - px_
                        if node.flip_y: py_ = node.gh*node.th - 1 - py_
                        for a in range(sc):
                            for b in range(sc):
                                put(bx0+px_*sc+a, by0+py_*sc+b, node.shader[v])
    walk(root, 0, 0, 1)
    return img

def save_png(img, path, zoom=4):
    h = len(img); w = len(img[0])
    raw = b''
    for row in img:
        line = b''.join(bytes(p)*zoom for p in row)
        raw += (b'\x00' + line) * zoom
    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t+d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w*zoom, h*zoom, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)

class Display:
    width=W; height=H; auto_refresh=True
    root_group=None
    def refresh(self): return True

KEYQ = []
class _Ev:
    def __init__(s, k, p): s.key_number=k; s.pressed=p
class _Events:
    def get(self): return KEYQ.pop(0) if KEYQ else None
class ShiftRegisterKeys:
    def __init__(self, **kw): self.events=_Events()
JOY = [32768, 32768]
class AnalogIn:
    def __init__(self, pin): self.pin=pin
    @property
    def value(self): return JOY[0] if self.pin=='X' else JOY[1]

def press(k): KEYQ.append(_Ev(k, True))
def release(k): KEYQ.append(_Ev(k, False))

def starting(g):
    """Bots: press START (key 2) while a game waits on its start screen."""
    if not g.at_start:
        return False
    press(2); release(2)
    return True

def install():
    _install_time()
    def mod(name, **attrs):
        m = types.ModuleType(name); m.__dict__.update(attrs); sys.modules[name] = m; return m
    disp = Display()
    mod('board', DISPLAY=disp, BUTTON_CLOCK=1, BUTTON_OUT=2, BUTTON_LATCH=3, JOYSTICK_X='X', JOYSTICK_Y='Y', NEOPIXEL=4, SPEAKER=5, SPEAKER_ENABLE=6, A1=7)
    mod('displayio', Palette=Palette, Bitmap=Bitmap, Group=Group, TileGrid=TileGrid)
    mod('vectorio', Rectangle=Rectangle)
    mod('keypad', ShiftRegisterKeys=ShiftRegisterKeys)
    mod('analogio', AnalogIn=AnalogIn)
    class Pin:
        def __init__(s, p): s.value=False; s.direction=None
    mod('digitalio', DigitalInOut=Pin, Direction=types.SimpleNamespace(OUTPUT=1))
    mod('neopixel_write', neopixel_write=lambda pin, buf: None)
    class AO:
        def __init__(s, p, right_channel=None): s.playing = False
        def play(s, smp, loop=False): s.playing = True
        def stop(s): s.playing = False
    mod('audioio', AudioOut=AO)
    def wave_file(f, buf=None):
        import wave
        w = wave.open(f)
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (2, 1, 8000)
        return f
    mod('audiocore', RawSample=lambda a, sample_rate=0: a, WaveFile=wave_file)
    return disp
