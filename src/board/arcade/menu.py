# Launcher: picks a game, runs it, returns here. Errors are shown, not fatal.
import gc
import os
import sys
import time
import displayio
from . import gfx
from .game import FrameClock
from .inputs import Input, A, SELECT, START
from .sound import Sound
from .lights import Lights
from .store import Store

# (module, id, title, tagline) - titles are original, no trademarks.
GAMES = (
    ("invaders", "invaders", "SQUID SQUADRON", "Repel the gloopy fleet"),
    ("rocks", "rocks", "ROCK RANGER", "Blast the tumbling rocks"),
    ("grub", "grub", "GRUB GARDEN", "Zap the wriggling grub"),
    ("chomp", "chomp", "CHOMP MAZE", "Gobble dots, dodge ghouls"),
    ("toad", "toad", "TOAD CROSSING", "Hop the road and river"),
    ("bonk", "bonk", "BRICK BONK", "Bat the ball, smash walls"),
    ("hopper", "hopper", "MOON HOPPER", "Land softly on the pads"),
    ("raider", "raider", "CANYON RAIDER", "Fly caves, wreck the base"),
    ("rascal", "rascal", "ROAD RASCAL", "Drive, shoot, dock, repeat"),
    ("baron", "baron", "BLUE BARON", "Biplane ace over 1917"),
    ("busybar", "busybar", "BUSY BAR", "Pour pints, catch glasses"),
    ("space", "space", "SPACE BATTLE", "Swooping alien squadrons"),
    ("pinball", "pinball", "PINBALL WIZARD", "Flippers, bumpers, magic"),
)

VISIBLE = 5   # rows that fit between the title and the tagline; the list scrolls

UP_ART = (
    "...#...",
    "..###..",
    ".#####.",
    "#######",
)
DOWN_ART = (
    "#######",
    ".#####.",
    "..###..",
    "...#...",
)


SD_ART = (
    "bbbbbb.",
    "bbbbbbb",
    "bgbgbgb",
    "bgbgbgb",
    "bbbbbbb",
    "bbbbbbb",
    "bbbbbbb",
    "bbbbbbb",
    "bbbbbbb",
)


class Arcade:
    """Shared context handed to every game."""

    def __init__(self):
        self.screen = gfx.Screen()
        self.input = Input()
        self.store = Store()
        self.sound = Sound(self.store.sound)
        self.lights = Lights(self.store.lights)


def _available():
    try:
        files = os.listdir("/games")
    except OSError:
        files = []
    return [(m + ".py") in files or (m + ".mpy") in files for m, _, _, _ in GAMES]


def _error_screen(arcade, title, err):
    g = displayio.Group()
    g.append(gfx.background(0x300000))
    t = gfx.Text.centred(8, 12, gfx.YELLOW, 2)
    t.set("OOPS!")
    g.append(t.group)
    lines = ["%s" % title, type(err).__name__, str(err)]
    y = 34
    for ln in lines:
        for i in list(range(0, len(ln), 26))[:3]:
            tx = gfx.Text(2, y, 26, gfx.WHITE)
            tx.set(ln[i:i + 26])
            g.append(tx.group)
            y += 9
    tx = gfx.Text.centred(116, 20, gfx.GREY)
    tx.set("PRESS A OR START")
    g.append(tx.group)
    arcade.screen.show(g)
    arcade.screen.refresh()
    inp = arcade.input
    while True:
        inp.update()
        if inp.pressed[A] or inp.pressed[START]:
            return
        time.sleep(0.03)


def _unload():
    """Forget every game module. Dropping it from sys.modules is not enough:
    the `games` package also holds a reference, which keeps it in memory."""
    package = sys.modules.get("games")
    for k in [k for k in sys.modules if k.startswith("games.")]:
        del sys.modules[k]
        try:
            delattr(package, k[len("games."):])
        except AttributeError:
            pass


def _launch(arcade, mod, title):
    gc.collect()
    m = game = None
    try:
        m = __import__("games." + mod)
        m = getattr(m, mod)
        game = m.Game(arcade)
        game.run()
    except KeyboardInterrupt:
        raise
    except Exception as e:  # keep the arcade alive whatever a game does
        arcade.lights.off()
        print("Game error:", repr(e))
        _error_screen(arcade, title, e)
    finally:
        m = game = None
        _unload()
        arcade.sound.release()
        gc.collect()


def main():
    arcade = Arcade()
    store = arcade.store
    avail = _available()
    sel = 0
    for i, a in enumerate(avail):  # first playable game (next() takes no default here)
        if a:
            sel = i
            break

    root = displayio.Group()
    root.append(gfx.background(0x000018))
    root.append(gfx.starfield(50, 3))
    title = gfx.Text.centred(4, 12, gfx.YELLOW, 2)
    title.set("PIXEL ARCADE")
    root.append(title.group)
    # little SD card icon, top-left, shown only when a card is mounted
    sdicon = gfx.SpriteSheet([SD_ART], {"b": 0x3070FF, "g": gfx.YELLOW}).sprite(0, 0, 3)
    sdicon.hidden = not store.on_sd
    root.append(sdicon)
    rows = []
    for i in range(min(VISIBLE, len(GAMES))):
        t = gfx.Text(4, 26 + i * 12, 23, gfx.WHITE)
        root.append(t.group)
        rows.append(t)
    # scroll arrows, shown only when there are more games above / below
    arrows = []
    for art, y in ((UP_ART, 27), (DOWN_ART, 26 + (len(rows) - 1) * 12 + 2)):
        a = gfx.SpriteSheet([art], {"#": gfx.CYAN}).sprite(0, 149, y)
        root.append(a)
        arrows.append(a)
    top = 0
    tag = gfx.Text.centred(88, 26, gfx.CYAN)
    root.append(tag.group)
    foot1 = gfx.Text.centred(102, 26, gfx.GREY)
    foot2 = gfx.Text.centred(112, 26, gfx.GREY)
    foot3 = gfx.Text.centred(120, 26, gfx.ORANGE)
    for t in (foot1, foot2, foot3):
        root.append(t.group)
    foot1.set("A/START:PLAY  UP/DOWN:PICK")

    def redraw():
        nonlocal top
        sdicon.hidden = not store.on_sd
        # move the window just enough to keep the cursor visible
        if sel < top:
            top = sel
        elif sel >= top + len(rows):
            top = sel - len(rows) + 1
        arrows[0].hidden = top == 0
        arrows[1].hidden = top + len(rows) >= len(GAMES)
        for n, row in enumerate(rows):
            i = top + n
            m, gid, name, line = GAMES[i]
            mark = ">" if i == sel else " "
            if avail[i]:
                row.set("%s %-14s %05d" % (mark, name, store.get_hi(gid)))
                row.color(gfx.YELLOW if i == sel else gfx.WHITE)
            else:
                row.set("%s %-14s SOON " % (mark, name))
                row.color(gfx.YELLOW if i == sel else gfx.DARK)
        tag.set(GAMES[sel][3])
        foot2.set("SELECT: SOUND %s  LED %s" % ("ON" if store.sound else "OFF",
                                                 "ON" if store.lights else "OFF"))
        foot3.set("")

    arcade.screen.show(root)
    clock = FrameClock(20)
    redraw()
    inp = arcade.input
    led = 0
    while True:
        dt = clock.tick()
        inp.update(dt)
        dp = inp.dir_pressed
        if dp[2]:
            sel = (sel - 1) % len(GAMES)
            redraw()
        if dp[3]:
            sel = (sel + 1) % len(GAMES)
            redraw()
        if inp.pressed[SELECT]:
            # cycle: sound off/lights on -> sound on -> lights off -> ...
            if not store.sound:
                store.sound = True
            elif store.lights:
                store.lights = False
            else:
                store.sound = False
                store.lights = True
            arcade.sound.enabled = store.sound
            arcade.lights.enabled = store.lights
            store.save()
            arcade.sound.play("blip")
            redraw()
        if (inp.pressed[A] or inp.pressed[START]) and avail[sel]:
            arcade.sound.play("start")
            _launch(arcade, GAMES[sel][0], GAMES[sel][2])
            avail = _available()
            arcade.screen.show(root)
            clock = FrameClock(20)
            redraw()
        led = (led + 1) % 20
        title.color(gfx.YELLOW if led < 10 else gfx.ORANGE)
        arcade.sound.update(dt)
        arcade.screen.refresh()
