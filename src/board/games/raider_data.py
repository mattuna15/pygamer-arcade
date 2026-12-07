# CANYON RAIDER, part 1 of 4: sizes, tables, art and tile builders.
# The game is split into small files because the board cannot compile one
# large one in the memory left over by the menu.
import displayio
from arcade import gfx

SW = 160
TOP, BOT = 9, 119          # playfield between the black HUD strips
CW = 8                     # terrain column width (and tile size)
COLS = SW // CW + 1        # one spare column for smooth scrolling
STEP = 4                   # terrain height unit in pixels
UNITS = 16                 # tallest floor / ceiling, in units
ROWS = UNITS * STEP // CW  # tile rows in the floor and in the ceiling
TH = ROWS * CW

# Terrain tiles (8x8). A surface tile is described by how far the solid part
# reaches into the cell at its left and right edges. (8, 12) and (12, 8) are
# full cells that carry the bottom of the edge line from the slope above.
SURFACES = ((4, 4), (8, 8), (0, 4), (4, 8), (4, 0), (8, 4), (8, 12), (12, 8))
T_EMPTY, T_FILL = 0, 1
T_FLOOR = 2                         # floor surfaces
T_CEIL = T_FLOOR + len(SURFACES)    # ceiling surfaces
T_ROOF = T_CEIL + len(SURFACES)     # city roof: 4 px high, then 8 px high
T_WINDOWS = T_ROOF + 2              # city wall: lit, then dark
TILES = T_WINDOWS + 2

CAVERN, CITY, MAZE, BASE = 0, 1, 2, 3
STAGE_NAMES = ("THE CAVERNS", "NEON CITY", "TUNNEL MAZE", "THE BASE")
STAGE_COLS = (90, 90, 90, 24)           # columns before the next stage
MAX_SUM = (13, 14, 17, 6)               # floor + ceiling units (sets the gap)
# rock fill, surface edge (also the lit windows), speckle
STAGE_COLOURS = (
    (0x6A3818, 0xE09040, 0x48220C),
    (0x283878, 0xFFE070, 0x182450),
    (0x1C5830, 0x60E080, 0x0C3418),
    (0x582060, 0xE060F0, 0x381040),
)

SHIP_W, SHIP_H = 12, 7
SHIP_SPEED = 72.0
SCROLL_SPEED = 34.0
LASER_SPEED = 220.0
FUEL_MAX = 100.0
FUEL_BURN = 2.8            # units per second
FUEL_TANK = 18.0
EXTRA_LIFE = 10000
FUEL_BAR_W = 46

# ground object kinds (EMPTY slots are free)
EMPTY, FUEL, SILO, GUN, FLYING, PERSON = 0, 1, 2, 3, 4, 5
POINTS = (0, 150, 100, 200, 150, 250)
WAVING = 6                 # second animation frame of a person
RESCUE_GROUP = 5           # every this many rescued pays a bonus
RESCUE_BONUS = 1000        # times the number of groups, up to RESCUE_MAX
RESCUE_MAX = 5000
SPLAT, PUDDLE = 7, 8       # a person who was shot: burst, then what is left
SPLAT_PENALTY = 500
SPLAT_TIME = 1.2

MAX_GROUND = 8
MAX_LASERS = 3
MAX_BOMBS = 2
MAX_SAUCERS = 3
MAX_ESHOTS = 4
MAX_BOOMS = 4

BOSS_W, BOSS_H = 28, 44
BOSS_STOP = 126            # scrolling stops when the base reaches this x
BOSS_CORE_Y = 14           # core offset and size inside the base art
BOSS_CORE_H = 12

SHIP_ART = (
    (
        "rr..........",
        ".ww.........",
        ".wwwwccc....",
        "owwwwwwwwwr.",
        ".wwwwwwwwwww",
        "..ggggggg...",
        "...g...g....",
    ),
)
SHIP_COL = {"w": 0xE8E8F0, "c": gfx.CYAN, "r": gfx.RED, "g": 0x8080A0, "o": gfx.ORANGE}

# frames: 0 blank, 1 fuel tank, 2 missile on its pad, 3 gun, 4 missile in flight,
# 5 and 6 a person to rescue, 7 and 8 the splat
GROUND_ART = (
    ("........",) * 8,
    (".yyyyyy.", "yyyyyyyy", "ykkkyyyy", "ykyyyyyy", "ykkyyyyy", "ykyyyyyy", "ykyyyyyy",
     "yyyyyyyy"),
    ("...ww...", "...rr...", "...ww...", "...ww...", "..rwwr..", "..r..r..", ".gggggg.",
     "gggggggg"),
    ("m.......", ".mm.....", "..mm....", "...mmm..", "..gmmmg.", ".gggggg.", "gggggggg",
     "gggggggg"),
    ("...ww...", "...rr...", "...ww...", "...ww...", "..rwwr..", "..r..r..", "...oo...",
     "...yy..."),
    ("...ss...", "...ss...", "..cccc..", ".c.cc.c.", ".s.cc.s.", "...bb...", "..b..b..",
     "..b..b.."),
    ("s..ss..s", ".c.ss.c.", "..cccc..", "...cc...", "...cc...", "...bb...", "..b..b..",
     "..b..b.."),
    ("r..rr..r", ".r.rr.r.", "..rddr..", "rrdrrdrr", "..rddr..", ".rrrrrr.", "r.r..r.r",
     "..r..r.."),
    ("........", "........", "........", "........", "...r....", ".r....r.", ".rrdrrr.",
     "rrddrddr"),
)
GROUND_COL = {"y": gfx.YELLOW, "k": 0x201000, "w": gfx.WHITE, "r": gfx.RED, "g": 0xA0A0B0,
              "m": gfx.MAGENTA, "o": gfx.ORANGE,
              "s": 0xFFC8A0, "c": gfx.CYAN, "b": 0x4080FF,
              "d": 0xA00818}

SAUCER_ART = (
    ("...cccc...", "..cwccwc..", ".mmmmmmmm.", "mymmymmymm", ".mmmmmmmm.", "..g....g.."),
    ("...cccc...", "..cwccwc..", ".mmmmmmmm.", "mmymmymmym", ".mmmmmmmm.", "..g....g.."),
)
SAUCER_COL = {"c": gfx.CYAN, "w": gfx.WHITE, "m": gfx.MAGENTA, "y": gfx.YELLOW, "g": 0x8080A0}

BOOM_ART = (
    (".........", ".........", "...y.y...", "..yoooy..", "...owo...", "..yoooy..", "...y.y...",
     ".........", "........."),
    ("y...o...y", ".o.....o.", "..y.o.y..", "...y.y...", "o.o...o.o", "...y.y...",
     "..y.o.y..", ".o.....o.", "y...o...y"),
    ("o.......o", ".........", "..r...r..", ".........", "r.......r", ".........",
     "..r...r..", ".........", "o.......o"),
)
BOOM_COL = {"y": gfx.YELLOW, "o": gfx.ORANGE, "w": gfx.WHITE, "r": gfx.RED}


def terrain_bitmap():
    """The terrain tiles side by side. Colours: 1 fill, 2 edge, 3 speckle.
    Kept tiny on purpose: one big bitmap does not fit in the board's memory."""
    bm = displayio.Bitmap(CW * TILES, CW, 4)
    speckle = ((1, 2), (5, 6), (6, 1))
    for x in range(CW):
        for y in range(CW):
            bm[T_FILL * CW + x, y] = 3 if (x, y) in speckle else 1
    for k, (left, right) in enumerate(SURFACES):
        d = (right - left) // 4
        for x in range(CW):
            tall = left + (d * (x + 1)) // 2
            for n in range(max(0, tall - CW), tall):   # n = depth in the rock
                c = 2 if n < 2 else (3 if (x, n) in speckle else 1)
                bm[(T_FLOOR + k) * CW + x, CW - tall + n] = c
                bm[(T_CEIL + k) * CW + x, tall - 1 - n] = c
    for x in range(CW):
        for y in range(CW):
            wall = 3 if x == 0 else 1          # dark joint between blocks
            win = x in (2, 5) and 2 <= y <= 4
            for k in range(2):
                bm[(T_WINDOWS + k) * CW + x, y] = (2 if k == 0 else 3) if win else wall
                tall = 4 if k == 0 else 8
                n = y - (CW - tall)
                if n >= 0:
                    bm[(T_ROOF + k) * CW + x, y] = 2 if n == 0 else wall
    return bm


def rock_tile(left, right, surface_base):
    """Tile for a cell the rock reaches `left` / `right` pixels into."""
    top = max(left, right)
    if top <= 0:
        return T_EMPTY
    if top > CW and (left, right) not in SURFACES:
        return T_FILL
    return surface_base + SURFACES.index((left, right))


def boss_art():
    """The enemy base: an armoured tower with a core on its left face."""
    rows = []
    for y in range(BOSS_H):
        row = []
        inset = max(0, 10 - y) if y < 10 else 0
        for x in range(BOSS_W):
            c = "."
            if inset <= x < BOSS_W - inset:
                c = "g"
                if y % 11 == 10 or x in (inset, BOSS_W - 1 - inset):
                    c = "d"
                elif x > 14 and x % 5 == 2 and y % 6 == 3:
                    c = "y"
            if BOSS_CORE_Y <= y < BOSS_CORE_Y + BOSS_CORE_H and x < 11:
                edge = y in (BOSS_CORE_Y, BOSS_CORE_Y + BOSS_CORE_H - 1) or x >= 9
                c = "d" if edge else "r"
                if not edge and 2 <= x < 7 and BOSS_CORE_Y + 4 <= y < BOSS_CORE_Y + 8:
                    c = "w"
            row.append(c)
        rows.append("".join(row))
    return rows


BOSS_COL = {"g": 0x9090A8, "d": 0x404058, "y": gfx.YELLOW, "r": gfx.RED, "w": gfx.WHITE}
