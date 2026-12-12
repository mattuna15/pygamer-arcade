# PINBALL WIZARD - a magic pinball table (original art).
# B or joystick left / A or joystick right: the two wand flippers.
# Pull the joystick down and let go (or press SELECT): plunge the ball.
# Joystick up: nudge the table.  START: pause (then SELECT quits).
# Spell W-I-Z-A-R-D in the lanes for a bigger bonus multiplier, catch balls in the
# cauldron: the third one starts multiball.
# The other parts are pin_data (the table), pin_art, pin_phys and pin_rules.
import gc
import sys
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B


def _load_art():
    """Draw every bitmap, then throw the art module away."""
    import games.pin_art as art
    out = (art.table(), art.flippers(), art.ball(), art.plunger(), art.cauldron(), art.star(),
           [art.bumper(c) for c in (0xFF4040, 0x40C8FF, 0xFFE040)], art.letters("WIZARD"),
           art.TX, art.TY)
    art = None
    del sys.modules["games.pin_art"]
    try:
        delattr(sys.modules["games"], "pin_art")
    except AttributeError:
        pass
    return out


# drawn first, while the most memory is free; the art is gone before the rest is compiled
gc.collect()
_ART = _load_art()
from games.pin_data import (BUMPERS, STARS, POT_X, POT_Y, FL_X, FL_Y, MX2, FLOOR, LANE_L, TOP,
                            LANE_N)
from games.pin_phys import Ball, Physics, OFF, LANE, PLAY
gc.collect()
from games.pin_rules import Rules


class Game(Rules, Game):
    ID = "pinball"
    TITLE = "PINBALL WIZARD"
    FPS = 20
    PROMPT_Y = 92

    def setup(self):
        gc.collect()
        self._build()
        gc.collect()

    def _build(self):
        (table, wand, ball, plunger, pot, star, bumps, letters, tx, ty) = _ART
        root = self.root
        root.append(gfx.background(0x000000))
        root.append(displayio.TileGrid(table[0], pixel_shader=table[1], x=tx, y=ty))
        self.letters = displayio.TileGrid(letters[0], pixel_shader=letters[1], width=LANE_N,
                                          height=1, tile_width=9, tile_height=7, x=LANE_L,
                                          y=TOP + 1)
        for i in range(LANE_N):
            self.letters[i] = i
        root.append(self.letters)
        self.pot = pot.sprite(0, POT_X - 7, POT_Y - 4)
        root.append(self.pot)
        self.bump = []
        for (x, y, r), sheet in zip(BUMPERS, bumps):
            s = sheet.sprite(0, x - 6, y - 6)
            root.append(s)
            self.bump.append(s)
        self.stars_spr = []
        for x, y, r in STARS:
            s = star.sprite(0, x - 3, y - 3)
            root.append(s)
            self.stars_spr.append(s)
        self.head = plunger.sprite(0, 124, FLOOR)
        root.append(self.head)
        self.left_spr = wand.sprite(0, FL_X - 5, FL_Y - 12)
        self.right_spr = wand.sprite(0, MX2 - FL_X - 20, FL_Y - 12)
        self.right_spr.flip_x = True
        root.append(self.left_spr)
        root.append(self.right_spr)
        self.balls = []
        for i in range(3):
            s = ball.sprite(0, 0, 0)
            s.hidden = True
            root.append(s)
            self.balls.append(Ball(s))
        self.phys = Physics()
        self.attach_hud(Hud(root, None, gfx.WHITE, lives_y=129))
        # the two side panels
        self.t_ball = gfx.Text(6, 24, 1, gfx.YELLOW, 2)
        self.t_mult = gfx.Text(0, 58, 2, gfx.CYAN, 2)
        self.t_pot = gfx.Text(137, 24, 3, gfx.GREEN)
        self.t_star = gfx.Text(137, 50, 3, gfx.YELLOW)
        for x, y, w, s in ((1, 14, 4, "BALL"), (1, 48, 4, "MULT"), (137, 14, 3, "POT"),
                           (136, 40, 4, "STAR")):
            t = gfx.Text(x, y, w, gfx.GREY)
            t.set(s)
            root.append(t.group)
        self.hint = []
        for i, s in enumerate(("PULL", "DOWN", "OR", "SEL")):
            t = gfx.Text(136, 84 + i * 9, 4, gfx.ORANGE)
            t.set(s)
            root.append(t.group)
            self.hint.append(t)
        for t in (self.t_ball, self.t_mult, self.t_pot, self.t_star):
            root.append(t.group)
        self.note = gfx.Overlay([(15, gfx.YELLOW, 1)], border=gfx.GREY, pad=1)
        root.append(self.note.group)
        self.banner = gfx.Overlay([(17, gfx.YELLOW, 1), (17, gfx.WHITE, 1), (17, gfx.GREY, 1)])
        root.append(self.banner.group)
        self.banner.set("PINBALL WIZARD", "B/A: FLIPPERS", "PULL DOWN: PLUNGE", cy=40)
        self.banner_t = 0.0
        self._init_rules()
        self.anim = 0.0
        self.shown = [-1, -1]
        self.shown_b = [0, 0, 0]
        self.shown_l = -1
        self._serve()
        self._draw(0.0)

    def on_start(self):
        self.banner_t = 2.5
        self.sound.play("start")

    def wait_update(self, dt):
        self._draw(dt)

    # --- a frame -------------------------------------------------------------
    def update(self, dt):
        if self.state == "over":
            return
        inp = self.input
        left = inp.held[B] or inp.left
        right = inp.held[A] or inp.right
        self.phys.flippers(left, right)
        if self.nudge_t > 0:
            self.nudge_t -= dt
        if self.state == "ready":
            self._plunger(dt)
        elif self.state == "play":
            self._nudge()
        if self.banner_t > 0:
            self.banner_t -= dt
            if self.banner_t <= 0:
                self.banner.hidden = True
        self.phys.step(dt, self.balls)
        self._events(self.phys.events)
        if self.state == "drain":
            self._next_ball(dt)
        else:
            self._keep(dt)
        self._draw(dt)

    def _game_over(self):
        self.state = "over"
        for b in self.balls:
            b.mode = OFF
            b.spr.hidden = True
        self.note.hidden = True
        self.banner.hidden = False
        self.finish(self.banner, cy=56)

    def _draw(self, dt):
        self.anim += dt
        ph = self.phys
        for b in self.balls:
            s = b.spr
            if b.mode == LANE or b.mode == PLAY:
                s.hidden = False
                s.x = int(b.x - 2.0)
                s.y = int(b.y - 2.0)
            else:
                s.hidden = True
        self.head.y = FLOOR + int(self.charge * 4)
        for k, f in enumerate((ph.left, ph.right)):
            if self.shown[k] != f.frame:
                self.shown[k] = f.frame
                (self.left_spr if k == 0 else self.right_spr)[0] = f.frame
        fl = self.flash
        for i in range(len(BUMPERS)):
            lit = 0
            if fl[i] > 0:
                fl[i] -= dt
                lit = 1
            if self.shown_b[i] != lit:
                self.shown_b[i] = lit
                self.bump[i][0] = lit
        for i in range(len(STARS)):
            self.stars_spr[i][0] = self.stars >> i & 1
        if self.shown_l != self.lanes:
            self.shown_l = self.lanes
            for i in range(LANE_N):
                self.letters[i] = i + (LANE_N if self.lanes >> i & 1 else 0)
        glow = self.jackpot or (not self.multi and self.pot_n % 3 == 2)
        self.pot[0] = 2 if glow else int(self.anim * 3) % 2
        if self.note_t > 0:
            self.note_t -= dt
            if self.note_t <= 0:
                self.note.hidden = True
        self.t_ball.set(self.ball_no)
        self.t_mult.set("X%d" % self.mult)
        self.t_pot.set("MB" if self.multi else "%d/3" % (self.pot_n % 3))
        self.t_star.set("%d/3" % ((self.stars & 1) + (self.stars >> 1 & 1) + (self.stars >> 2 & 1)))
        show = self.state == "ready"
        for t in self.hint:
            t.hidden = not show
