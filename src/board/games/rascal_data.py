# ROAD RASCAL, part 1 of 5: sizes, tables, art and the road tile builder.
# The game is split into small files because the board cannot compile one
# large one in the memory left over by the menu.
import displayio
from arcade import gfx

SW = 160
TOP, BOT = 9, 119          # playfield between the black HUD strips
CW = 8                     # road tile size
OX = 16                    # screen x of the road grid; outside it is plain grass
COLS = 16                  # the grid is 128 px wide, so less is redrawn
ROWS = 15                  # one spare row for smooth scrolling

# road edges, in grid pixels (always multiples of 4)
LEFT_MIN, RIGHT_MAX = 4, 124
WIDTH_MIN, WIDTH_MAX = 52, 92

GRASS, TUFT, TREE, ROCK, ROAD, DASH_L, DASH_R = 0, 1, 2, 3, 4, 5, 6
T_LEFT = 7                 # 8 left edge tiles, then 8 right edge tiles
T_RIGHT = T_LEFT + 8
TILES = T_RIGHT + 8
# (top, bottom) position of a left edge inside a tile
EDGES = ((-4, 0), (0, -4), (0, 0), (0, 4), (4, 0), (4, 4), (4, 8), (8, 4))
GRASS_RGB = 0x1E6B28

CAR_W, CAR_H = 10, 14
PY_MIN, PY_MAX, PY_MID = 66, 100, 84     # player's screen y: fast .. braking

# car kinds (0 = free slot)
NONE, CIVIL, HOG, SLASHER, ARMOUR, WRECK = 0, 1, 2, 3, 4, 5
CAR_HP = (0, 1, 1, 2, 8, 0)     # shots to kill: black takes 2, armoured 8
CAR_POINTS = (0, 0, 150, 200, 500, 0)
CIVIL_PENALTY = 500
SIDE_PUSH = (0, 24.0, 74.0, 44.0, 86.0, 20.0)   # how hard each kind shoves you
BARGE = (0, 84.0, 86.0, 80.0, 44.0, 0)          # how far you can send each kind
ALONGSIDE = 18             # enemies this close up or down start their attack
WINDUP = (0, 0, 0.8, 0.9, 1.2, 0)               # seconds alongside before it
RAM_TIME = 0.45            # how long a barge lasts
SPIKE_TIME = 1.2           # how long the black car's blades stay out
F_PLAYER, F_CIVIL, F_HOG, F_SLASHER, F_ARMOUR, F_WRECK, F_SHIELD = 0, 1, 3, 4, 5, 6, 7
F_SPIKES = 8

# item kinds on the road (frames of the item sheet)
I_NONE, I_OIL, I_BARREL, I_FUEL, I_MYOIL, I_SMOKE = 0, 1, 2, 3, 4, 5
F_BOOM1, F_BOOM2, F_MISSILE, F_SPARK = 6, 7, 8, 9

# special weapons, in the order the van hands them out
W_NONE, W_OIL, W_SMOKE, W_MISSILE, W_ARMOUR = 0, 1, 2, 3, 4
W_SHORT = ("---", "OIL", "SMK", "MSL", "ARM")
W_LONG = ("", "OIL SLICK", "SMOKE SCREEN", "MISSILES", "ARMOUR PLATE")
W_AMMO = (0, 5, 4, 6, 2)
ARMOUR_TIME = 8.0

VAN_W, VAN_H = 18, 32
VAN_Y = 36                 # where the van waits (its back is VAN_Y + VAN_H)
V_NONE, V_ARRIVE, V_WAIT, V_DOCKED, V_LEAVE = 0, 1, 2, 3, 4

MAX_CARS = 5
MAX_ITEMS = 6
MAX_BULLETS = 4
MAX_MISSILES = 2
MAX_BOOMS = 3

# gears, as (low, high); SELECT swaps them. Speeds are in pixels a second.
CRUISE = (56.0, 100.0)      # speed with the stick centred, at level 0
CRUISE_MAX = (72.0, 116.0)  # ... after rising 4 per level
BOOST = (18.0, 24.0)        # extra with the stick up
BRAKE = (26.0, 28.0)        # less with the stick down
STEER = (56.0, 78.0)        # sideways speed
GRIP = (9999.0, 300.0)      # how fast steering responds: high gear slides
DIST_POINTS = (10, 25)      # points for each DIST_STEP driven
GEAR_RGB = (gfx.GREEN, gfx.ORANGE)
PACE_SPEED = 72.0           # above this, traffic and hazards come sooner
PACE_MAX = 1.8

FREE_TIME = 20.0           # opening free play: crashes cost nothing
FUEL_MAX = 100.0
FUEL_BURN = 2.2            # units per second
FUEL_CAN = 30.0
FUEL_BAR_W = 44
EXTRA_LIFE = 10000
DIST_STEP = 80             # pixels driven per 10 points
LEVEL_PX = 2400            # pixels driven per difficulty level

_P = (
    "...oooo...",
    "..bbbbbb..",
    "kkbbbbbbkk",
    "kkbwwwwbkk",
    "..bccccb..",
    "..bccccb..",
    "..bbwwbb..",
    "..bbwwbb..",
    "..bccccb..",
    "kkbbbbbbkk",
    "kkbbwwbbkk",
    "kkbbwwbbkk",
    "..bbbbbb..",
    "..r....r..",
)


def _car(body, glass):
    """A plain saloon in one colour."""
    return (
        "..........",
        "..yyBByy..".replace("B", body),
        ".kBBBBBBk.".replace("B", body),
        "kkBBBBBBkk".replace("B", body),
        "kkBggggBkk".replace("B", body).replace("g", glass),
        ".BBggggBB.".replace("B", body).replace("g", glass),
        ".BBBBBBBB.".replace("B", body),
        ".BBBBBBBB.".replace("B", body),
        ".BBBBBBBB.".replace("B", body),
        "kkBggggBkk".replace("B", body).replace("g", glass),
        "kkBBBBBBkk".replace("B", body),
        ".kBBBBBBk.".replace("B", body),
        "..rBBBBr..".replace("B", body),
        "..........",
    )


# the black car: its wheel spikes are a second frame that pops out
_SLASHER = (
    "..........",
    "...kkkk...",
    "..kkkkkk..",
    ".gkkkkkkg.",
    ".gkwwwwkg.",
    "..kwwwwk..",
    "..kkkkkk..",
    "..kkrrkk..",
    "..kkkkkk..",
    "..kwwwwk..",
    ".gkkkkkkg.",
    ".gkkkkkkg.",
    "..rkkkkr..",
    "..........",
)
# rows of the wheels, where the blades come out
_SPIKED = (3, 4, 10, 11)
_BLADES = tuple(("yo" if i in (3, 10) else "ww") + _SLASHER[i][2:8] +
                ("oy" if i in (3, 10) else "ww") if i in _SPIKED else _SLASHER[i]
                for i in range(len(_SLASHER)))


CAR_ART = (
    _P,
    _car("c", "k"),                    # civilian, light blue
    _car("w", "k"),                    # civilian, white
    _car("r", "k"),                    # road hog
    _SLASHER,                          # black car, spikes in
    (                                  # armoured car
        "..dddddd..",
        ".dddddddd.",
        "kkddddddkk",
        "kkdkkkkdkk",
        "kkddddddkk",
        ".ddgggddd.",
        ".dggggggd.",
        ".dggkkggd.",
        ".dggggggd.",
        "kkddddddkk",
        "kkddddddkk",
        "kkddddddkk",
        ".dddddddd.",
        "..y....y..",
    ),
    (                                  # wreck
        "..........",
        "..k..o....",
        ".kkk.kk...",
        "..kkkkkok.",
        ".okkyykkk.",
        "..kyooykk.",
        ".kkyookk..",
        "kk.kyykkk.",
        ".kkkkkkok.",
        "..okkkk.k.",
        ".kk.kk....",
        "..k....kk.",
        "..........",
        "..........",
    ),
    # player with armour plate on
    tuple(row.replace("b", "y") for row in _P),
    _BLADES,                           # black car, spikes out
)
CAR_COL = {"b": 0x2848C8, "k": 0x101010, "w": 0xF0F0F0, "c": 0x50C0F0, "r": gfx.RED,
           "p": 0xB040D0, "d": 0x606830, "g": 0x909850, "y": gfx.YELLOW, "o": gfx.ORANGE}

ITEM_ART = (
    ("........",) * 8,
    (   # oil slick
        "..kkk...",
        ".kkkkkk.",
        "kkkgkkkk",
        "kkkkkkkk",
        ".kkkkkgk",
        "..kkkkkk",
        ".kkkkkk.",
        "...kk...",
    ),
    (   # barrel
        "..oooo..",
        ".oooooo.",
        ".wwwwww.",
        ".oooooo.",
        ".oooooo.",
        ".wwwwww.",
        ".oooooo.",
        "..oooo..",
    ),
    (   # fuel can
        ".ww..yy.",
        ".wyyyyyy",
        "yyyyyyyy",
        "yy.yy.yy",
        "yyy..yyy",
        "yyy..yyy",
        "yy.yy.yy",
        "yyyyyyyy",
    ),
    (   # our oil
        "...kk...",
        ".kkkkkk.",
        "kkkkkbkk",
        "kkbkkkkk",
        "kkkkkkkk",
        "kkkkkkk.",
        ".kkbkk..",
        "...kk...",
    ),
    (   # smoke
        "..ggg...",
        ".gwwgg..",
        "ggwggggg",
        "gggggwwg",
        ".ggggwgg",
        "gwwggggg",
        ".ggggg..",
        "...gg...",
    ),
    (   # explosion, small
        "........",
        "..o..o..",
        "...yy...",
        "..ywwy..",
        "..ywwy..",
        "...yy...",
        "..o..o..",
        "........",
    ),
    (   # explosion, large
        "o..oo..o",
        ".o.yy.o.",
        "..yyyy..",
        "oyywwyyo",
        "oyywwyyo",
        "..yyyy..",
        ".o.yy.o.",
        "o..oo..o",
    ),
    (   # missile
        "...ww...",
        "...ww...",
        "...rr...",
        "...ww...",
        "...ww...",
        "..rwwr..",
        "..r..r..",
        "...oo...",
    ),
    (   # spark: a shot glancing off armour
        "........",
        "........",
        "...w....",
        "..wyw...",
        "...w.y..",
        "..y.....",
        "........",
        "........",
    ),
)
ITEM_COL = {"k": 0x080810, "g": 0xA0A0A8, "w": gfx.WHITE, "o": gfx.ORANGE,
            "y": gfx.YELLOW, "r": gfx.RED, "b": 0x4060A0}

ICON_ART = (".ooo.", "kbbbk", ".bwb.", ".bcb.", ".bbb.", "kbwbk", ".r.r.")


def van_art():
    """The weapons van seen from above, ramp down at the back."""
    rows = ["....rrrrrrrrrr....", "...rccccccccccr...", "...rccccccccccr...",
            "kk.rrrrrrrrrrrr.kk", "kk.rrrrrrrrrrrr.kk", "....kkkkkkkkkk...."]
    for i in range(20):
        # yellow chevrons on the trailer roof point the way in
        j = (i + 3) % 7
        mid = ["d"] * 10
        if i > 1 and j < 4:
            mid[4 - j] = mid[5 + j] = "y"
            if j < 3:
                mid[3 - j] = mid[6 + j] = "y"
        side = "kk." if i > 13 else "..."
        rows.append(side + "r" + "".join(mid) + "r" + side)
    rows.append("...rkkkkkkkkkkr...")
    for i in range(5):
        rows.append("...ygkkkkkkkkgy...")
    return rows


VAN_COL = {"d": 0x701018, "r": gfx.RED, "k": 0x101010, "c": gfx.CYAN, "g": 0x9090A0,
           "y": gfx.YELLOW}

# grass dark, grass light, tarmac, kerb red, kerb white, lane paint, trunk, leaves
ROAD_COL = (GRASS_RGB, 0x38983C, 0x505058, 0xD03030, 0xE0E0E0, 0xF0D840, 0x80502C, 0x0C3C14)
_TUFT = ("........", ".1......", "1.1.....", "........",
         "........", ".....1..", "....1.1.", "........")
_TREE = ("..777...", ".77777..", "7771777.", "7777777.",
         ".77777..", "...6....", "...6....", "........")
_ROCK = ("........", "........", "...444..", "..44422.",
         ".444222.", ".222222.", "........", "........")


def road_bitmap():
    """The 23 road tiles, 8 px each, side by side."""
    bm = displayio.Bitmap(TILES * CW, CW, len(ROAD_COL))
    for tile, art in ((TUFT, _TUFT), (TREE, _TREE), (ROCK, _ROCK)):
        for y in range(CW):
            for x in range(CW):
                c = art[y][x]
                if c != ".":
                    bm[tile * CW + x, y] = int(c)
    for tile, dash in ((ROAD, -9), (DASH_L, 0), (DASH_R, 4)):
        for y in range(CW):
            for x in range(CW):
                paint = y < 6 and dash <= x - 1 < dash + 2
                bm[tile * CW + x, y] = 5 if paint else 2
    for i in range(8):
        top, bottom = EDGES[i]
        for y in range(CW):
            e = top + (bottom - top) * y // CW
            for x in range(CW):
                if x < e:
                    c = 0
                elif x < e + 2:
                    c = 3 if y < 4 else 4
                else:
                    c = 2
                bm[(T_LEFT + i) * CW + x, y] = c
                bm[(T_RIGHT + i) * CW + CW - 1 - x, y] = c
    return bm
