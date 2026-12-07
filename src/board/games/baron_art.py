# THE BLUE BARON, the art. Imported only while the game is being built, then
# dropped from memory (see baron.py). All art is original.
import displayio
from arcade.gfx import SpriteSheet

# Planes are symmetrical, so only the left half and the middle are drawn.
def _mirror(rows):
    out = []
    for r in rows:
        s = r
        for i in range(len(r) - 2, -1, -1):
            s += r[i]
        out.append(s)
    return out


_PLAYER = ("......gg", ".......k", "bbbbbbbb", "bbwbbbbb", "bwrwbbbb", "bbwbbbbb",
           ".s....bb", "......bk", "......bk", "......bb", "...bbbbb", "....bbbb",
           ".......b")
_BANK = ("......gg", ".......k", "..bbbbbb", "..bwbbbb", "..wrwbbb", "..bwbbbb",
         "...s..bb", "......bk", "......bk", "......bb", "....bbbb", ".....bbb",
         ".......b")
_KNIFE = (".......g", ".......k", "......bb", "......bb", "......sb", "......bb",
          ".......b", ".......b", ".......b", ".......b", "......bb", "......bb",
          ".......b")

# enemies fly down the screen: tail at the top, nose and propeller at the bottom
_SCOUT = ("......k", "....ggg", "......g", "......g", "ggggggk", "gkwkggk",
          "ggggggg", "..s...g", "ggggggk", ".....kk", "....nnn")
_TRIPE = ("....rrr", "......r", "..rrrrr", "......k", ".rrrrrr", ".....rk",
          "rrrrrrr", "rwkwrrr", "rrrrrrr", ".....kk", "....nnn")
_SEATER = ("...tttt", "......t", ".....tk", "......t", "ttttttt", "tkwkttt",
           "ttttttt", "..s...t", "ttttttt", ".....kk", "....nnn")
_BARON = ("......rrr", "........r", "....rrrrr", "........r", "..rrrrrrr", "..rwkwrrr",
          "........k", "rrrrrrrrr", "rwkwrrrrr", "rrkrrrrrr", "........w", ".......kk",
          ".....nnnn")
_BARON_ROLL = ("........r", "........r", ".......rr", "........r", "......rrr",
               "......rwr", "........k", ".....rrrr", ".....rkrr", ".....rrrr",
               "........w", "........k", ".......nn")
_GOTHA = (
    "..................ddd.", "...................dd.", "...............ddddddd",
    ".....................d", ".....................d", "ddddddddddddddddddddkd",
    "dddwkwddddddddddddddkd", "ddkkkkkdddddddddddddkd", "dddwkwddddddddddddddkd",
    "ddddddddddddddddddddkd", ".....s.....ooo......kd", "...........ooo.....kkd",
    "dddddddddddoooddddddkd", ".ddddddddddoooddddddkd", "...........nnn.......d",
    "..........nnnnn......d", ".....................k", "....................kk",
    ".....................k")

_COL = {"b": 0x2468F0, "w": 0xFFFFFF, "r": 0xE02820, "g": 0xB0B0B8, "k": 0x181818,
        "s": 0x806040, "n": 0xD8D8D8, "y": 0xFFD820, "t": 0xC09860, "d": 0x606878,
        "o": 0x404850}

_GUN = ("....ssssss...", "..ssdddddss..", ".sd...k....s.", ".s....k.....s",
        "ss....k.....s", "s....dkd....s", "s...ddkdd...s", "s..kddkddk..s",
        "s..kdddddk..s", "ss.k.....k..s", ".ss.......ss.", "..sss...sss..",
        "....sssss....")
_TENT = (".............", ".....c.......", "....ccc......", "...ccscc.....",
         "..cccsccc....", ".ccccsccc.c..", "cccccsccccccc", "cccckkkc.ccsc",
         ".......ccccsc", "......cccccsc", ".....ccckkkcc", ".............",
         ".............")
_FUEL = (".............", ".rrr..rrr....", "rwwwrrwwwr...", "rrrrrrrrrr...",
         "rrrrrrrrrr...", "rkkkrrkkkr...", ".rrr..rrr....", "....rrr..rrr.",
         "...rwwwrrwwwr", "...rrrrrrrrrr", "...rkkkrrkkkr", "....rrr..rrr.",
         ".............")
_BALLOON = ("....ccccc....", "..cccccccc...", ".cccccccccc..", ".cckwkcccccc.",
            ".ccwkwcccccc.", ".cckwkccccc..", "..cccccccc...", "....ccccc....",
            ".....k.k.....", ".....k.k.....", "......k......", ".....sss.....",
            ".....sss.....")
_LOCO = ("....kkkkk....", "...kkdddkk...", "...kddkddk...", "...kdkkkdk...",
         "...kddkddk...", "...kddddk....", "...kkdddkk...", "..kkkkkkkkk..",
         "..kdddddddk..", "..kdwdddwdk..", "..kdddddddk..", "..kkkkkkkkk..",
         ".....kkk.....")
_WAGON = (".....kkk.....", "...sssssss...", "...sccccks...", "...sccccks...",
          "...sssssss...", "...sccccks...", "...sccccks...", "...sssssss...",
          "...sccccks...", "...sccccks...", "...sssssss...", "...ddddddd...",
          ".....kkk.....")
_WRECK = (".............", "....k...k....", "..kkkkk.kk...", ".kkssskkkk...",
          ".kssksskkkk..", "kkskkkssokk..", ".kkskoskkk...", "..kssssskk.k.",
          "..kkkssskkk..", "...kkkkkk....", ".k...kk......", ".............",
          ".............")
_GCOL = {"s": 0x8A7048, "d": 0x606468, "k": 0x181410, "c": 0xD0C8A0, "r": 0xC83020,
         "w": 0xF0F0F0, "o": 0xFF8020}

_FX = (
    ("...........", "...........", "....yoy....", "...ywwwy...", "..oywwwyo..",
     "..ywwwwwy..", "..oywwwyo..", "...ywwwy...", "....yoy....", "...........",
     "..........."),
    ("...o...o...", ".o.ooooo...", "..ooyyyoo..", ".ooyywyyoo.", "ooyywwwyyo.",
     ".oyywwwyyoo", "ooyyywyyoo.", "..ooyyyoo.o", ".o.ooooo...", "...o...o...",
     "..........."),
    (".r...o...k.", "...k....o..", "..r.ok.....", "....r...k.r", "o.k...o....",
     ".....k...o.", "..o....r...", "k...o.....k", "...r...ko..", ".o...r.....",
     "....k....o."),
    ("...........", "...........", "...........", "....y.y....", ".....w.....",
     "....w.w....", ".....w.....", "....y.y....", "...........", "...........",
     "..........."),
    ("...........", "....kk.....", "...kddk.k..", "..kdddkkdk.", "..kddddddk.",
     ".kkdddddk..", ".kdddddk...", "..kdddddk..", "...kk.kk...", "...........",
     "..........."),
)
_FCOL = {"y": 0xFFE020, "o": 0xFF8010, "w": 0xFFFFFF, "r": 0xD02010, "k": 0x303030,
         "d": 0x707070}

_SHOTS = (
    ("y.....y", "y.....y", "w.....w", "w.....w", "o.....o", "......."),
    ("...y...", "...y...", "...w...", "...w...", "...o...", "......."),
    (".......", "..kkk..", ".koook.", ".kowok.", ".koook.", "..kkk.."),
)
_SCOL = {"y": 0xFFE020, "w": 0xFFFFFF, "o": 0xFF7010, "k": 0x201008}

# pickups: a white disc with a letter
_BADGE = ("..yyyyy..", ".ywwwwwy.", "ywwwwwwwy", "ywwwwwwwy", "ywwwwwwwy",
          "ywwwwwwwy", "ywwwwwwwy", ".ywwwwwy.", "..yyyyy..")
_LETTERS = (".##/#../#.#/#.#/.##", ".##/#../.#./..#/##.", ".#./##./.#./.#./###",
            "##./#.#/##./#.#/##.", "##./#.#/##./##./#.#")
_PCOL = {"y": 0xFFB000, "w": 0xFFF4D0, "#": 0xC01010}

# landscape colours
LAND_COL = (0x4C7A2C, 0x355C1C, 0x76603E, 0x52402A, 0xC4A646, 0x9A8030, 0x8A5A32,
            0x1C3E16, 0x2C5C8C, 0x5890BC, 0xA8402C, 0xD8C8A0, 0x8C8C84, 0x241C14,
            0xB09C6C, 0x586070)
# 8x8 tiles, one character (a palette index in hex) per pixel, rows split by /
_TILES = (
    "00000000/00000000/00000000/00000000/00000000/00000000/00000000/00000000",  # 0 grass
    "22222222/22222222/22222222/22222222/22222222/22222222/22222222/22222222",  # 1 mud
    "00000000/00100000/01000010/00000100/00000000/00001000/10010000/00000000",  # 2 tuft
    "44444444/45454545/44444444/54545454/44444444/45454545/44444444/54545454",  # 3 wheat
    "66366636/66366636/66366636/66366636/66366636/66366636/66366636/66366636",  # 4 plough
    "00170000/01771000/00771000/00170000/01771000/00771100/00170000/00771000",  # 5 hedge |
    "00000000/00000000/01001000/17717710/77777771/17771777/00100010/00000000",  # 6 hedge -
    "00000000/00777000/07717700/77777770/77177770/07777d00/007dd000/000d0000",  # 7 tree
    "77177717/71777771/17771777/77717771/77771777/71777717/17717771/77777177",  # 8 forest
    "000000d0/000aa0d0/00aaaa00/0aaaaaa0/aaaaaaaa/dddddddd/0bbbbbb0/0bdbbdb0",  # 9 house
    "00000000/0ffffff0/ffffffff/ffffffff/ffffffff/dddddddd/0bbbbbb0/0bbddbb0",  # 10 barn
    "000ff000/000ff000/00ffff00/0ffffff0/0cccccc0/0ccddcc0/0cdccdc0/0ccddcc0",  # 11 church
    "88888888/88888888/88899888/88888888/88888888/89988888/88888888/88888888",  # 12 water
    "000ee888/00ee8888/000e8888/000ee888/0000e888/000ee888/00ee8888/000e8888",  # 13 bank l
    "888ee000/8888ee00/8888e000/888ee000/888e0000/888ee000/8888ee00/8888e000",  # 14 bank r
    "dddddddd/eeeeeeee/ecececec/eeeeeeee/eeeeeeee/ecececec/eeeeeeee/dddddddd",  # 15 bridge
    "00c00c00/0dcddcd0/00c00c00/0dcddcd0/00c00c00/0dcddcd0/00c00c00/0dcddcd0",  # 16 rail
    "00eeee00/0eeeee00/00eeee00/00eeeee0/00eeee00/0eeeee00/00eeee00/00eeee00",  # 17 road
    "22222222/cc2c2cc2/2c222c22/33333333/dddd3ddd/ddddddd3/33dd3333/2233222c",  # 18 trench
    "22222222/2d222d22/d2d2d2d2/22d222d2/ddddddd2/22d222d2/d2d2d2d2/22222222",  # 19 wire
    "22222222/22333222/23ddd322/3ddddd32/3ddddd32/23dd3c22/222cc222/22222222",  # 20 crater
    "22222222/22222222/22233222/223dd322/2223c222/22222222/23222222/22222232",  # 21 small crater
    "2ee22ee2/eeeeeeee/e3ee3ee3/22222222/2ee22ee2/eeeeeeee/e3ee3ee3/22222222",  # 22 sandbags
)


def land_tiles():
    """The tile bitmap (one 8x8 tile after another) and its palette."""
    bm = displayio.Bitmap(8 * len(_TILES), 8, len(LAND_COL))
    for t, art in enumerate(_TILES):
        for y, row in enumerate(art.split("/")):
            for x in range(8):
                v = int(row[x], 16)
                if v:
                    bm[t * 8 + x, y] = v
    pal = displayio.Palette(len(LAND_COL))
    for i in range(len(LAND_COL)):
        pal[i] = LAND_COL[i]
    return bm, pal


def _zeppelin():
    """A 21 x 54 airship seen from above, nose down."""
    rows = []
    for y in range(54):
        if y < 6:                     # tail cone and fins
            half = 2 + y // 2
            fin = 10 - y // 3
        else:
            d = (y - 28) / 26.0
            half = int(10.9 * (max(0.0, 1.0 - d * d)) ** 0.5)
            half = 10 if half > 10 else half
            fin = 10 - (y - 6) if y < 11 else 0
        line = ""
        for x in range(11):           # x = distance from the left edge
            out = 10 - x              # distance from the middle
            if out > half:
                c = "d" if out <= fin else "."
            elif out == half:
                c = "k"
            elif out % 3 == 0:
                c = "d"
            else:
                c = "g"
            if y in (17, 39) and 6 <= out <= half:
                c = "o"               # gun gondolas
            if 24 <= y <= 31 and 2 <= out <= 5:
                c = "k" if y in (24, 31) or out in (2, 5) else ("w" if out != 3 else "k")
            line += c
        rows.append(line)
    return _mirror(rows)


def _under(rows):
    """The underside of the player's plane, seen at the top of a roll."""
    return [r.replace("b", "c").replace("w", "c").replace("r", "k") for r in rows]


def sheets():
    """Build every sprite sheet the game needs."""
    col = dict(_COL)
    col["c"] = 0x90C0F0
    level = _mirror(_PLAYER)
    bank = _mirror(_BANK)
    knife = _mirror(_KNIFE)
    player = SpriteSheet([level, bank, knife, _under(level)], col)
    scout = _mirror(_SCOUT)
    tripe = _mirror(_TRIPE)
    flash = []
    for r in tripe:
        for ch in "rkwsn":
            r = r.replace(ch, "w")
        flash.append(r)
    foes = SpriteSheet([scout, tripe, [r.replace("r", "g") for r in tripe],
                        _mirror(_SEATER), [r.replace("g", "y") for r in scout], flash], _COL)
    baron = SpriteSheet([_mirror(_BARON), _mirror(_BARON_ROLL)], _COL)
    gotha = SpriteSheet([_mirror(_GOTHA)], _COL)
    zep = SpriteSheet([_zeppelin()], _COL)
    ground = SpriteSheet([_GUN, _TENT, _FUEL, _BALLOON, _LOCO, _WAGON, _WRECK], _GCOL)
    fx = SpriteSheet(_FX, _FCOL)
    shots = SpriteSheet(_SHOTS, _SCOL)
    badges = []
    for letter in _LETTERS:
        art = [list(r) for r in _BADGE]
        for y, row in enumerate(letter.split("/")):
            for x, c in enumerate(row):
                if c == "#":
                    art[y + 2][x + 3] = "#"
        badges.append(["".join(r) for r in art])
    pickups = SpriteSheet(badges, _PCOL)
    icon = SpriteSheet([("...b...", "bbbbbbb", "bwbbbwb", "...b...", "...b...",
                         "..bbb..")], _COL)
    return player, foes, baron, gotha, zep, ground, fx, shots, pickups, icon
