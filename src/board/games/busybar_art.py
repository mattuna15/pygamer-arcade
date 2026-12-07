# BUSY BAR, the art. Imported only while the game is being loaded, then
# dropped from memory (see busybar.py). All art is original.
from arcade import gfx
from arcade.gfx import SpriteSheet

# Each picture is one long string, rows split by "/": CircuitPython keeps every
# literal of 10 characters or fewer until reset, so short row strings cost RAM.

# customers face right, towards the taps: head, body, then two sets of legs
_HEADS = (
    "..hhhh..../.hhhhhh.../.hsssks.../..sssss.../..ssmm....",   # short hair
    "..cccc..../.cccccc.../.ccccccccc/..sssks.../..ssss....",   # flat cap
    ".hhhhh..../hhhhhhh.../hhsssks.../hhssssm.../hh.ssss...",   # long hair
)
_BODIES = ("c", "g", "p")                      # shirt colour of each customer
_BODY = ".@@@@@..../@@@@@@@.../@@@@@@@ss./@@@@@@@.../.@@@@@...."
_LEGS = ("..nn.nn.../..nn..nn../.nn....nn./.kk....kk.",
         "...nnn..../...nnn..../...nn...../...kkk....")
_DRINK = (3, "..sssssyyw/..ssss.yy.")        # head rows from 3: mug to the lips

# the barman faces left, down the bar
_BARMAN = ("....kkkk..../...kkkkkk.../...skssskk../...ssssss.../..kkkkss..../....sss...../"
           "..wwrrrww.../.wwwwrwwww../sswwwwwwww../ss.wwwwww.../...aaaaaa.../...aaaaaa...")
_BARLEGS = ("...nn..nn.../..kk....kk..", "....nnnn..../....kkkk....")

# mug on the counter: empty, a third, two thirds, full with a head
_MUGS = (
    "......./.ggggg./.g...g./.g...gg/.g...g./.g...gg/.ggggg.",
    "......./.ggggg./.g...g./.g...gg/.g...g./.gyyygg/.ggggg.",
    "......./.ggggg./.g...g./.gyyygg/.gyyyg./.gyyygg/.ggggg.",
    ".www.../wwwwww./.gwwwg./.gyyygg/.gyyyg./.gyyygg/.ggggg.",
)
_SMASH = "g...w...g/..g...g../....g..../.wg.g.gw./..g.w.g../yyyyyyyyy"
_COIN = "..yyy../.yywyy./.yywyy./..yyy.."

_COLOURS = {"h": 0x7A4520, "s": 0xF0B890, "k": 0x181008, "m": 0xB04040, "c": 0x3078E0,
            "g": 0x30A860, "p": 0xB050C8, "n": 0x404868, "y": 0xFFC020, "w": gfx.WHITE,
            "r": gfx.RED, "a": 0xD8D0B8}


def _sheet(frames):
    return SpriteSheet(frames, _COLOURS)


def sheets():
    """(customers, barman, mugs, smash, coin). Customer frames are three per
    kind: two steps, then drinking."""
    people = []
    for head, shirt in zip(_HEADS, _BODIES):
        top = head.split("/")
        body = _BODY.replace("@", shirt).split("/")
        for legs in _LEGS:
            people.append(top + body + legs.split("/"))
        drink = list(top)
        at, rows = _DRINK
        drink[at:] = rows.split("/")
        people.append(drink + body + _LEGS[1].split("/"))
    barman = [_BARMAN.split("/") + legs.split("/") for legs in _BARLEGS]
    mugs = SpriteSheet([m.split("/") for m in _MUGS],
                       {"g": 0xC8E8F0, "y": 0xFFB010, "w": gfx.WHITE})
    return (_sheet(people), _sheet(barman), mugs, _sheet([_SMASH.split("/")]),
            _sheet([_COIN.split("/")]))
