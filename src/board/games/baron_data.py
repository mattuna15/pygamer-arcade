# THE BLUE BARON, constants shared by the other parts.
# The game is split into small files because the board cannot compile one
# large one in the memory left over by the menu.

SW = 160
TOP, BOT = 9, 119          # playfield between the black HUD strips
CW = 8                     # landscape tile size
HCOLS = 10                 # the land is two halves of this many columns
ROWS = 15                  # one spare row for smooth scrolling
SCROLL = 2                 # pixels a half moves; the halves take turns

PW, PH = 15, 13            # player
EW, EH = 13, 11            # enemy planes

# enemy kinds (0 = free slot); the sheet frame is kind - 1
SCOUT, FOKKER, GREY3, TWOSEAT, MARKED = 1, 2, 3, 4, 5
F_FLASH = 5
FOE_HP = (0, 1, 2, 2, 3, 2)
FOE_PTS = (0, 100, 200, 200, 300, 150)

# how an enemy flies
STRAIGHT, DIVE, LOOP, STRAFE, REAR = 0, 1, 2, 3, 4

# ground targets (sheet frames)
G_GUN, G_TENT, G_FUEL, G_BALLOON, G_LOCO, G_WAGON, G_WRECK = 0, 1, 2, 3, 4, 5, 6
G_HP = (3, 1, 2, 3, 5, 0, 0)
G_PTS = (300, 150, 400, 350, 500, 0, 0)

# effects (sheet frames)
X_BOOM, X_SPARK, X_SMOKE = 0, 3, 4

# shot frames
S_TWIN, S_ONE, S_EDOT = 0, 1, 2

# pickups (frames), 0 = none; the sheet frame is kind - 1
P_GUNS, P_SPEED, P_LIFE, P_BOMB, P_ROLL = 1, 2, 3, 4, 5
P_NAMES = ("", "TRIPLE GUNS!", "FASTER ENGINE!", "EXTRA LIFE!", "GOT A BOMB!", "MORE ROLLS!")

# the big ones
BIG_NONE, BARON, GOTHA, ZEPPELIN = 0, 1, 2, 3

MAX_FOES = 6
MAX_SHOTS = 9
MAX_EBULLETS = 9
MAX_FX = 7
MAX_GROUND = 4

ENERGY = 3
ROLL_TIME = 0.9
MAX_ROLLS = 5
MAX_BOMBS = 3
EXTRA_LIFE = 20000
FIRE_GAP = 0.17
BARON_AT = 32.0            # seconds into a stage
BOSS_AFTER = 24.0          # seconds after the Red Baron is dealt with

# landscape sections
FIELDS, RIVER, VILLAGE, RAILWAY, FOREST, FRONT = 0, 1, 2, 3, 4, 5

STAGES = (
    ("WESTERN FRONT", (FIELDS, RIVER, VILLAGE, FRONT), GOTHA),
    ("THE SOMME", (FRONT, FRONT, FOREST, RAILWAY), ZEPPELIN),
    ("FLANDERS SKIES", (RAILWAY, VILLAGE, FOREST, RIVER), GOTHA),
    ("OVER THE RHINE", (RIVER, FIELDS, RAILWAY, VILLAGE), ZEPPELIN),
)
