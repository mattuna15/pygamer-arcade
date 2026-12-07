# Space Battle art (all original). space.py builds the sheets once and then
# unloads this module. Each frame is one long string with "/" between rows,
# because CircuitPython keeps every short string until the board is reset.
import displayio
from arcade import gfx

SHIP = ".....w...../.....w...../....www..../.b..www..b./.b.wwrww.b./wwwwrrrwwww/wwwwwwwwwww/ww.rwwwr.ww/w..rr.rr..w/......r...."

# 11 x 9. Enemies face down, towards you. Two flap frames each.
BEE_A = "..g.....g../...g...g.../....yyy..../.bb.yry.bb./bbbbyyybbbb/bbb.bbb.bbb/.b..yyy..b./....bbb..../.....y....."
BEE_B = "..g.....g../...g...g.../....yyy..../....yry..../.bbbyyybbb./bbbbbbbbbbb/bb..yyy..bb/b...bbb...b/.....y....."
FLY_A = ".w.......w./..w.....w../rr..www..rr/rrr.wbw.rrr/rrrrwwwrrrr/.rrrrrrrrr./..rr.w.rr../.rr.....rr./..........."
FLY_B = ".w.......w./..w.....w../....www..../....wbw..../.rrrwwwrrr./rrrrrrrrrrr/rrrr.w.rrrr/rr.......rr/r.........r"
BOSS_A = "..y.....y../..yg...gy../.gggggggg../gg.rgggr.gg/gggggggggg./g.ggyyygg.g/g..g.g.g..g/...g...g.../..yy...yy.."
BOSS_B = "..y.....y../..yg...gy../.gggggggg../.g.rgggr.g./ggggggggggg/gg.ggyygg.g/.g.g.g.g.g./..g.....g../.yy.....yy."

# 7 x 7 spare-ship marker for the bottom of the screen
LIFE = "...w.../...w.../..www../b.wrw.b/wwwrwww/ww.r.ww/......."

# 11 x 11 explosion
BOOM_1 = ".........../.........../.........../....y.y..../.....w...../...ywwwy.../.....w...../....y.y..../.........../.........../..........."
BOOM_2 = ".........../..y.....y../...o.y.o.../....o.o..../.....w...../..yo.w.oy../.....w...../....o.o..../...o.y.o.../..y.....y../..........."
BOOM_3 = "o....y....o/.........../..o.....o../.........../.........../y.........y/.........../.........../..o.....o../.........../o....y....o"

# 3 x 5: your laser, then the enemy bomb
SHOT = ".w./.w./.c./.c./.c."
BOMB = ".y./yry/yry/.r./..."

BEAM_W = 33
BEAM_H = 40


def _sheet(frames, colours):
    return gfx.SpriteSheet([f.split("/") for f in frames], colours)


def _beam():
    """A cone of broken stripes, three frames so it seems to pour down."""
    bm = displayio.Bitmap(BEAM_W * 3, BEAM_H, 3)
    pal = displayio.Palette(3)
    pal.make_transparent(0)
    pal[1] = 0x40E0FF
    pal[2] = 0x2050C0
    mid = BEAM_W // 2
    for f in range(3):
        for y in range(BEAM_H):
            half = 4 + y * (mid - 4) // (BEAM_H - 1)
            band = (y - f * 2) % 6
            if band > 2:
                continue
            for x in range(mid - half, mid + half + 1):
                if band == 0 or (x + y) % 3 == 0:
                    bm[f * BEAM_W + x, y] = 1 if band == 0 else 2
    return bm, pal


def sheets():
    """(ship, captive, enemies, boom, shots, beam bitmap, beam palette,
    spare-ship icon)"""
    ship = _sheet((SHIP,), {"w": gfx.WHITE, "r": gfx.RED, "b": gfx.BLUE})
    captive = _sheet((SHIP,), {"w": 0xE04050, "r": 0xFFE020, "b": 0x902030})
    # frames: bee 0-1, butterfly 2-3, boss 4-5, damaged boss 6-7
    foes = displayio.Bitmap(11 * 8, 9, 7)
    pal = displayio.Palette(7)
    pal.make_transparent(0)
    keys = "gyrbwm"
    for i, c in enumerate((0x40E040, gfx.YELLOW, gfx.RED, 0x4080FF, gfx.WHITE,
                           0xB050FF)):
        pal[i + 1] = c
    frames = (BEE_A, BEE_B, FLY_A, FLY_B, BOSS_A, BOSS_B, BOSS_A, BOSS_B)
    for f, art in enumerate(frames):
        for y, row in enumerate(art.split("/")):
            for x, c in enumerate(row):
                if c != ".":
                    if f >= 6 and c == "g":
                        c = "m"          # a boss turns purple after one hit
                    foes[f * 11 + x, y] = keys.index(c) + 1
    boom = _sheet((BOOM_1, BOOM_2, BOOM_3),
                  {"w": gfx.WHITE, "y": gfx.YELLOW, "o": gfx.ORANGE})
    shots = _sheet((SHOT, BOMB),
                   {"w": gfx.WHITE, "c": gfx.CYAN, "y": gfx.YELLOW, "r": gfx.RED})
    beam, beam_pal = _beam()
    life = _sheet((LIFE,), {"w": gfx.WHITE, "r": gfx.RED, "b": gfx.BLUE})
    return ship, captive, (foes, pal), boom, shots, beam, beam_pal, life
