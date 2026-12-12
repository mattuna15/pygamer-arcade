# PINBALL WIZARD - the table: sizes, positions and numbers shared by the other parts.
# Screen pixels throughout (160 x 128), y down.

# the playfield: side walls, ceiling and two rounded top corners
XL, XR = 28, 132          # inside faces of the side walls
TOP = 11                  # inside face of the ceiling
AR = 24                   # radius of the corners
ALX, ARX = XL + AR, XR - AR
AY = TOP + AR
DIV = 123                 # the wall between the table and the plunger lane
DIV_TOP = 52
FLOOR = 122               # top of the plunger when it is at rest
LANE_X = 127.5            # a ball in the plunger lane
R = 2.5                   # the ball's radius
DRAIN = 131               # a ball centre below this is gone
MX2 = XL + DIV            # x -> MX2 - x mirrors the table (left <-> right)

# physics
G = 300.0                 # gravity, px per second per second
VMAX = 330.0
E_WALL = 0.38
E_FLIP = 0.45
STEP = 1.8                # the furthest a ball may move in one sub-step

# flippers: pivots, length, thickness at the pivot and at the tip, angles in degrees
FL_Y = 109
FL_X = 53
FL_L = 19.0
FL_RP, FL_RT = 3.0, 1.8
FL_REST, FL_UP = 28.0, -28.0
FL_SPEED_UP = 12.0        # radians per second, swinging up
FL_SPEED_DN = 7.0         # and falling back

# pop bumpers: x, y, radius, colour index
BUMPERS = ((60, 41, 6), (91, 41, 6), (75, 57, 6))
BUMP_KICK = 95.0
BUMP_E = 0.6
# small star targets on the right: x, y, radius
STARS = ((108, 49, 3), (110, 60, 3), (108, 71, 3))
STAR_KICK = 40.0
# the cauldron
POT_X, POT_Y = 41, 66
POT_CATCH = 4.5
POT_HOLD = 0.9            # seconds a caught ball waits
# the six spell lanes along the ceiling
LANE_L = 53               # left edge of the first lane
LANE_W = 9
LANE_N = 6
LANE_Y = 20               # a ball above this has gone through the lane

# lines the ball bounces off: (x1, y1, x2, y2, half thickness, kick); kick -1 = one-way
WALLS = (
    (DIV, DIV_TOP, DIV, FLOOR, 0.5, 0),                        # plunger lane wall
    (XL, 88, FL_X - 1, 106, 1.0, 0),                           # left guide
    (DIV, 88, MX2 - FL_X + 1, 106, 1.0, 0),                    # right guide
    (38, 80, 48, 94, 1.5, 150.0),                              # left slingshot
    (MX2 - 38, 80, MX2 - 48, 94, 1.5, 150.0),                  # right slingshot
    (DIV + 10, 41, DIV, 48, 0.8, -1),                          # one-way gate: lets a ball up the lane, not back down
)

# scoring
PTS_BUMP = 20
PTS_SLING = 5
PTS_STAR = 50
PTS_STARS = 1000
PTS_LANE = 75
PTS_SPELL = 1500
PTS_POT = 400
PTS_JACKPOT = 2500
MAX_MULT = 5
BALLS = 3
SAVE_TIME = 6.0           # seconds of ball save after a launch
EXTRA_AT = 30000          # score for the first extra ball
EXTRA_EVERY = 40000
