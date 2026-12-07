# Graphics helpers: screen, tiny 5x7 font, ASCII-art sprite sheets.
# Uses only built-in CircuitPython modules (no /lib needed).
import board
import displayio
import vectorio

BLACK = 0x000000
WHITE = 0xFFFFFF
RED = 0xFF3040
GREEN = 0x40E040
BLUE = 0x3060FF
YELLOW = 0xFFE020
CYAN = 0x40E0FF
MAGENTA = 0xFF60FF
ORANGE = 0xFFA030
GREY = 0x707070
DARK = 0x303030

W = 160
H = 128

_GLYPHS = {
    " ": ".../.../.../.../.../.../...",
}
_RAW = """
0 .###./#...#/#..##/#.#.#/##..#/#...#/.###.
1 ..#../.##../..#../..#../..#../..#../.###.
2 .###./#...#/....#/...#./..#../.#.../#####
3 .###./#...#/....#/..##./....#/#...#/.###.
4 ...#./..##./.#.#./#..#./#####/...#./...#.
5 #####/#..../####./....#/....#/#...#/.###.
6 ..##./.#.../#..../####./#...#/#...#/.###.
7 #####/....#/...#./..#../.#.../.#.../.#...
8 .###./#...#/#...#/.###./#...#/#...#/.###.
9 .###./#...#/#...#/.####/....#/...#./.##..
A .###./#...#/#...#/#####/#...#/#...#/#...#
B ####./#...#/#...#/####./#...#/#...#/####.
C .###./#...#/#..../#..../#..../#...#/.###.
D ####./#...#/#...#/#...#/#...#/#...#/####.
E #####/#..../#..../####./#..../#..../#####
F #####/#..../#..../####./#..../#..../#....
G .###./#...#/#..../#.###/#...#/#...#/.####
H #...#/#...#/#...#/#####/#...#/#...#/#...#
I .###./..#../..#../..#../..#../..#../.###.
J ..###/...#./...#./...#./...#./#..#./.##..
K #...#/#..#./#.#../##.../#.#../#..#./#...#
L #..../#..../#..../#..../#..../#..../#####
M #...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#
N #...#/##..#/#.#.#/#..##/#...#/#...#/#...#
O .###./#...#/#...#/#...#/#...#/#...#/.###.
P ####./#...#/#...#/####./#..../#..../#....
Q .###./#...#/#...#/#...#/#.#.#/#..#./.##.#
R ####./#...#/#...#/####./#.#../#..#./#...#
S .####/#..../#..../.###./....#/....#/####.
T #####/..#../..#../..#../..#../..#../..#..
U #...#/#...#/#...#/#...#/#...#/#...#/.###.
V #...#/#...#/#...#/#...#/#...#/.#.#./..#..
W #...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#
X #...#/#...#/.#.#./..#../.#.#./#...#/#...#
Y #...#/#...#/.#.#./..#../..#../..#../..#..
Z #####/....#/...#./..#../.#.../#..../#####
. ...../...../...../...../...../..##./..##.
, ...../...../...../...../..##./..#../.#...
! ..#../..#../..#../..#../..#../...../..#..
? .###./#...#/....#/...#./..#../...../..#..
: ...../..#../...../...../...../..#../.....
- ...../...../...../#####/...../...../.....
+ ...../..#../..#../#####/..#../..#../.....
/ ....#/....#/...#./..#../.#.../#..../#....
' ..#../..#../.#.../...../...../...../.....
= ...../...../#####/...../#####/...../.....
< ...#./..#../.#.../#..../.#.../..#../...#.
> .#.../..#../...#./....#/...#./..#../.#...
( ...#./..#../.#.../.#.../.#.../..#../...#.
) .#.../..#../...#./...#./...#./..#../.#...
* ...../#.#.#/.###./#####/.###./#.#.#/.....
% ##..#/##..#/...#./..#../.#.../#..##/#..##
_ ...../...../...../...../...../...../#####
# .#.#./.#.#./#####/.#.#./#####/.#.#./.#.#.
"""
_ORDER = " "
_ROWS = [".../.../.../.../.../.../..."]
for _line in _RAW.strip().split("\n"):
    _ch, _g = _line.split(" ", 1)
    _ORDER += _ch
    _ROWS.append(_g)
del _RAW

GLYPH_W = 6  # 5 px glyph + 1 px gap
GLYPH_H = 7
_font_bitmap = None


def _font():
    global _font_bitmap
    if _font_bitmap is None:
        bm = displayio.Bitmap(GLYPH_W * len(_ORDER), GLYPH_H, 2)
        for i, g in enumerate(_ROWS):
            for y, row in enumerate(g.split("/")):
                for x, c in enumerate(row):
                    if c == "#":
                        bm[i * GLYPH_W + x, y] = 1
        _font_bitmap = bm
    return _font_bitmap


class Text:
    """Fixed-width label. `width` is in characters. Add `.group` to a Group."""

    def __init__(self, x, y, width, color=WHITE, scale=1, align="left"):
        pal = displayio.Palette(2)
        pal.make_transparent(0)
        pal[1] = color
        self.palette = pal
        self.width = width
        self.align = align
        self.grid = displayio.TileGrid(_font(), pixel_shader=pal, width=width, height=1,
                                       tile_width=GLYPH_W, tile_height=GLYPH_H)
        self.group = displayio.Group(scale=scale, x=x, y=y)
        self.group.append(self.grid)
        self.text = None

    @staticmethod
    def centred(y, width, color=WHITE, scale=1):
        return Text((W - width * GLYPH_W * scale) // 2, y, width, color, scale, "centre")

    def color(self, c):
        self.palette[1] = c

    @property
    def hidden(self):
        return self.group.hidden

    @hidden.setter
    def hidden(self, v):
        self.group.hidden = v

    def move(self, x, y):
        self.group.x = x
        self.group.y = y

    def set(self, s):
        s = str(s).upper()[:self.width]
        if s == self.text:
            return
        self.text = s
        pad = self.width - len(s)
        if self.align == "centre":
            left = pad // 2
        elif self.align == "right":
            left = pad
        else:
            left = 0
        s = " " * left + s + " " * (pad - left)
        for i in range(self.width):
            idx = _ORDER.find(s[i])
            self.grid[i] = idx if idx > 0 else 0


class Overlay:
    """Centred message panel: solid black fill, 1px border, padding, 1-3 lines.
    `spec` is a list of (max_chars, colour, scale). Call set("A", "B", cy=64):
    the panel is sized from the real glyph width (6 px per char, minus the
    trailing 1 px gap) and centred on the screen. Empty lines are dropped;
    all empty hides the panel."""

    GAP = 3

    def __init__(self, spec, border=WHITE, pad=3):
        self.pad = pad
        self.group = displayio.Group()
        bp = displayio.Palette(1)
        bp[0] = border
        fp = displayio.Palette(1)
        fp[0] = BLACK
        self.border = vectorio.Rectangle(pixel_shader=bp, width=4, height=4, x=0, y=0)
        self.fill = vectorio.Rectangle(pixel_shader=fp, width=2, height=2, x=1, y=1)
        self.group.append(self.border)
        self.group.append(self.fill)
        self.lines = []
        self.scales = []
        for n, col, sc in spec:
            t = Text(0, 0, n, col, sc, "left")
            t.hidden = True
            self.group.append(t.group)
            self.lines.append(t)
            self.scales.append(sc)
        self.group.hidden = True

    @property
    def hidden(self):
        return self.group.hidden

    @hidden.setter
    def hidden(self, v):
        self.group.hidden = v

    def color(self, i, c):
        self.lines[i].color(c)

    def set(self, *strs, cy=64):
        vis = []
        for i, t in enumerate(self.lines):
            s = str(strs[i]).upper()[:t.width] if i < len(strs) else ""
            if s:
                vis.append((t, s, self.scales[i]))
            else:
                t.hidden = True
        if not vis:
            self.group.hidden = True
            return
        maxw = 0
        th = 0
        for t, s, sc in vis:
            maxw = max(maxw, (len(s) * GLYPH_W - 1) * sc)
            th += GLYPH_H * sc
        th += self.GAP * (len(vis) - 1)
        m = self.pad + 1
        pw = maxw + 2 * m
        ph = th + 2 * m
        px = (W - pw) // 2
        py = min(max(cy - ph // 2, 0), H - ph)
        self.border.x = px
        self.border.y = py
        self.border.width = pw
        self.border.height = ph
        self.fill.x = px + 1
        self.fill.y = py + 1
        self.fill.width = pw - 2
        self.fill.height = ph - 2
        y = py + m
        for t, s, sc in vis:
            t.set(s)
            t.move((W - (len(s) * GLYPH_W - 1) * sc) // 2, y)
            t.hidden = False
            y += GLYPH_H * sc + self.GAP
        self.group.hidden = False


class SpriteSheet:
    """Build sprites from ASCII art. '.' is transparent; other characters are
    looked up in `colours` ({'#': 0xRRGGBB, ...}). `frames` is a list of art
    frames, each a list of equal-length strings, all the same size."""

    def __init__(self, frames, colours):
        self.w = len(frames[0][0])
        self.h = len(frames[0])
        self.count = len(frames)
        keys = list(colours.keys())
        self.palette = displayio.Palette(len(keys) + 1)
        self.palette.make_transparent(0)
        for i, k in enumerate(keys):
            self.palette[i + 1] = colours[k]
        self.bitmap = displayio.Bitmap(self.w * self.count, self.h, len(keys) + 1)
        for f, art in enumerate(frames):
            for y, row in enumerate(art):
                for x, c in enumerate(row):
                    if c != ".":
                        self.bitmap[f * self.w + x, y] = keys.index(c) + 1

    def sprite(self, frame=0, x=0, y=0, cols=1, rows=1):
        """A TileGrid. Set tg[0] = frame to animate; tg.x / tg.y to move."""
        tg = displayio.TileGrid(self.bitmap, pixel_shader=self.palette, width=cols,
                                height=rows, tile_width=self.w, tile_height=self.h,
                                default_tile=frame, x=x, y=y)
        return tg


def pad_art(art, cw, ch, ox, oy):
    """Place art inside a larger blank cell (used for formation tiles)."""
    out = []
    blank = "." * cw
    for _ in range(oy):
        out.append(blank)
    for row in art:
        out.append("." * ox + row + "." * (cw - ox - len(row)))
    while len(out) < ch:
        out.append(blank)
    return out


def background(color=BLACK):
    pal = displayio.Palette(1)
    pal[0] = color
    return vectorio.Rectangle(pixel_shader=pal, width=W, height=H, x=0, y=0)


def starfield(count=40, seed=7, colour=0x606080):
    """A 1-bit bitmap of fixed stars covering the screen."""
    bm = displayio.Bitmap(W, H, 2)
    pal = displayio.Palette(2)
    pal.make_transparent(0)
    pal[1] = colour
    s = seed
    for _ in range(count):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        x = (s >> 8) % W
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        y = (s >> 8) % H
        bm[x, y] = 1
    return displayio.TileGrid(bm, pixel_shader=pal)


class Screen:
    def __init__(self):
        self.display = board.DISPLAY
        self.width = W
        self.height = H
        self._manual = False

    def show(self, group):
        d = self.display
        d.root_group = group
        try:
            d.auto_refresh = False
            self._manual = True
        except Exception:
            self._manual = False

    def refresh(self):
        if self._manual:
            try:
                self.display.refresh()
            except Exception:
                self._manual = False
                self.display.auto_refresh = True
