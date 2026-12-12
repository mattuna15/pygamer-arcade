# PINBALL WIZARD, the art. Imported only while the game is being loaded, then
# dropped from memory (see pinball.py). All art is original.
import math
import displayio
from arcade import gfx
from arcade.gfx import SpriteSheet
from games.pin_data import (XL, XR, TOP, AR, ALX, ARX, AY, DIV, DIV_TOP, FLOOR, MX2, FL_X,
                            FL_Y, FL_L, FL_RP, FL_RT, FL_REST, FL_UP, WALLS, LANE_L, LANE_W,
                            LANE_N, POT_X, POT_Y)

TX, TY = 24, 9           # where the table picture sits on the screen
TW, TH = 112, 119

# long strings, rows joined with "/": short literals are kept in memory for good

def _seg(px, py, x1, y1, x2, y2):
    """(distance to the line, how far along it 0..1)."""
    dx = x2 - x1
    dy = y2 - y1
    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    ex = px - x1 - t * dx
    ey = py - y1 - t * dy
    return math.sqrt(ex * ex + ey * ey), t


def _line(bm, x1, y1, x2, y2, r, col, only=None):
    """Draw a thick line in screen coordinates onto the table picture."""
    r1 = int(r) + 1
    for sy in range(int(min(y1, y2)) - r1, int(max(y1, y2)) + r1 + 1):
        for sx in range(int(min(x1, x2)) - r1, int(max(x1, x2)) + r1 + 1):
            px = sx - TX
            py = sy - TY
            if 0 <= px < TW and 0 <= py < TH:
                d, _ = _seg(sx + 0.5, sy + 0.5, x1, y1, x2, y2)
                if d <= r and (only is None or bm[px, py] == only):
                    bm[px, py] = col


def table():
    """The still part of the table: walls, guides, posts and the magic circle."""
    pal = displayio.Palette(7)
    for i, c in enumerate((0x0C0C2E, 0x8070D8, 0x20184C, 0xFFC840, 0x000000, 0xD8D0FF,
                           0x4A3C98)):
        pal[i] = c
    bm = displayio.Bitmap(TW, TH, 7)
    # the faint circle and five-pointed star
    cx, cy = 75.5, 70.0
    for k in range(5):
        a1 = -math.pi / 2 + k * 2 * math.pi / 5
        a2 = -math.pi / 2 + (k + 2) % 5 * 2 * math.pi / 5
        x1 = cx + 27 * math.cos(a1)
        y1 = cy + 27 * math.sin(a1)
        x2 = cx + 27 * math.cos(a2)
        y2 = cy + 27 * math.sin(a2)
        for i in range(61):
            px = int(x1 + (x2 - x1) * i / 60) - TX
            py = int(y1 + (y2 - y1) * i / 60) - TY
            if 0 <= px < TW and 0 <= py < TH:
                bm[px, py] = 2
    for ang in range(0, 360, 2):
        a = ang * math.pi / 180
        for rad in (29, 30, 14):
            px = int(cx + rad * math.cos(a)) - TX
            py = int(cy + rad * math.sin(a)) - TY
            if 0 <= px < TW and 0 <= py < TH:
                bm[px, py] = 2
    # stars in the sky
    s = 11
    for _ in range(26):
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        px = (s >> 8) % (XR - XL - 8) + XL + 4 - TX
        s = (s * 1103515245 + 12345) & 0x7FFFFFFF
        py = (s >> 8) % 70 + 24 - TY
        if bm[px, py] == 0:
            bm[px, py] = 6
    # a crescent moon
    for sy in range(22, 36):
        for sx in range(82, 98):
            if (sx - 89.5) ** 2 + (sy - 28.5) ** 2 <= 36 and (sx - 92.5) ** 2 + (sy - 26.5) ** 2 > 30:
                bm[sx - TX, sy - TY] = 6
    # outside the table, and the walls (only the rows and columns they can reach)
    sides = tuple(range(5)) + tuple(range(XR - TX - 1, TW))
    for py in range(TH):
        sy = py + TY + 0.5
        for px in (range(TW) if sy < AY + 1 else sides):
            sx = px + TX + 0.5
            if sy < AY and sx < ALX:
                d = math.sqrt((sx - ALX) ** 2 + (sy - AY) ** 2) - AR
            elif sy < AY and sx > ARX:
                d = math.sqrt((sx - ARX) ** 2 + (sy - AY) ** 2) - AR
            else:
                d = max(XL - sx, sx - XR, TOP - sy)
            if d > 0:
                bm[px, py] = 5 if d < 1.2 else 1 if d < 3 else 4
    # lane wall, guides and slingshots
    _line(bm, DIV, DIV_TOP, DIV, FLOOR, 1.0, 1)
    _line(bm, DIV, DIV_TOP, DIV, DIV_TOP + 1, 1.3, 5)
    for x1, y1, x2, y2, sr, kick in WALLS[1:]:
        if kick > 0:
            _line(bm, x1, y1, x2, y2, sr + 0.2, 3)
        else:
            _line(bm, x1, y1, x2, y2, 1.2, 1)
    # the plunger lane floor
    for px in range(DIV + 1 - TX, XR - TX):
        for py in range(FLOOR - TY + 3, TH):
            bm[px, py] = 2 if (px + py) % 2 else 4
    return bm, pal


def _shade(c, f):
    r = min(255, int(((c >> 16) & 255) * f))
    g = min(255, int(((c >> 8) & 255) * f))
    b = min(255, int((c & 255) * f))
    return (r << 16) | (g << 8) | b


def bumper(colour):
    """13x13, two frames: resting and lit."""
    frames = []
    for lit in (0, 1):
        rings = ((6.4, "w"), (5.0, "l"), (3.4, "c"), (1.5, "w")) if lit else (
            (6.4, "k"), (5.0, "c"), (3.4, "l"), (1.5, "c"))
        rows = []
        for y in range(13):
            row = ""
            for x in range(13):
                d = math.sqrt((x - 6) ** 2 + (y - 6) ** 2)
                ch = "."
                for lim, c in reversed(rings):
                    if d <= lim:
                        ch = c
                        break
                row += ch
            rows.append(row)
        frames.append(rows)
    return SpriteSheet(frames, {"k": _shade(colour, 0.35), "c": colour, "l": _shade(colour, 1.6),
                                "w": gfx.WHITE})


_STAR = ("...#.../...#.../#######/.#####./..###../.##.##./.#...#.")


def star():
    rows = _STAR.split("/")
    dim = [r.replace("#", "k") for r in rows]
    lit = [r.replace("#", "y") for r in rows]
    lit[3] = lit[3].replace("y", "w", 3)
    return SpriteSheet([dim, lit], {"k": 0x504018, "y": gfx.YELLOW, "w": gfx.WHITE})


# the cauldron, 15x13: bubbles on top, the rim, a round iron body and legs
_POT_BODY = ("..rrrrrrrrrrr../..rLlllllllLr../.iiiiiiiiiiiii./iiHiiiiiiiiiiii/iHiiiiiiiiiiiii/"
             "iiiiiiiiiiiiiii/.iiiiiiiiiiiii./..iiiiiiiiiii../..ii.......ii../..ii.......ii..")
_POT_TOP = (
    "......g....G.../.....G....g....",
    ".....g...G...../......G...g....",
    "......m....M.../.....M....m....",
)


def cauldron():
    frames = []
    for top in _POT_TOP:
        a, b = top.split("/")
        body = _POT_BODY.split("/")
        frames.append(["." * 15, a, b] + body)
    glow = frames[2]
    frames[2] = [r.replace("l", "m").replace("L", "M") for r in glow]
    return SpriteSheet(frames, {"r": 0x8888A0, "i": 0x2C2C40, "H": 0x5C5C78, "l": 0x30D060,
                                "L": 0xA0FFB0, "g": 0x30D060, "G": 0xA0FFB0, "m": 0xD040FF,
                                "M": 0xFF90FF})


def ball():
    return SpriteSheet([".www./wwwws/wwsss/wssss/.sss.".split("/")],
                       {"w": gfx.WHITE, "s": 0x9098B8})


def plunger():
    return SpriteSheet([["ggggggg", "gwwgggg", ".ddddd."]],
                       {"g": 0xA0A0B8, "w": gfx.WHITE, "d": 0x505068})


def letters(word):
    """Spell letters, 9x7 tiles: the dim ones first, then the lit ones."""
    pal = displayio.Palette(3)
    pal.make_transparent(0)
    pal[1] = 0x7A68E0
    pal[2] = gfx.YELLOW
    n = len(word)
    bm = displayio.Bitmap(LANE_W * n * 2, 7, 3)
    for i, ch in enumerate(word):
        g = gfx._ROWS[gfx._ORDER.find(ch)].split("/")
        for lit in (0, 1):
            ox = (i + lit * n) * LANE_W + 2
            for y, row in enumerate(g):
                for x, c in enumerate(row):
                    if c == "#":
                        bm[ox + x, y] = 2 if lit else 1
    return bm, pal


def flippers():
    """The wand: six pictures from lying down to raised, 25x24 each, pivot at (5, 12)."""
    frames = []
    for i in range(6):
        a = (FL_REST + (FL_UP - FL_REST) * i / 5) * math.pi / 180
        tx = 5 + FL_L * math.cos(a)
        ty = 12 + FL_L * math.sin(a)
        rows = []
        for y in range(24):
            row = ""
            for x in range(25):
                d, t = _seg(x + 0.5, y + 0.5, 5, 12, tx, ty)
                r = FL_RP + (FL_RT - FL_RP) * t
                if d > r:
                    row += "."
                elif t > 0.95:
                    row += "w"
                elif t > 0.8:
                    row += "g"
                elif d > r - 0.9:
                    row += "d"
                elif d < 0.7:
                    row += "l"
                else:
                    row += "h"
            rows.append(row)
        frames.append(rows)
    return SpriteSheet(frames, {"h": 0x9A6232, "d": 0x4E2E14, "l": 0xD09850, "g": 0xFFC840,
                                "w": gfx.WHITE})
