# SPACE BATTLE - swooping alien squadrons and a talkative enemy (original art).
# Joystick left/right: move.  Hold A or B: fire.  START: pause.
# The fleet is in space_foes.py, the tractor beam in space_beam.py, the art in
# space_art.py. Spoken lines are WAV files in /voice, heard when sound is on;
# the words are always shown on screen too.
import gc
import random
import sys
import vectorio
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B


def _load_art():
    """Draw every bitmap, then throw the art module away."""
    import games.space_art as art
    out = art.sheets()
    art = None
    del sys.modules["games.space_art"]
    try:
        delattr(sys.modules["games"], "space_art")
    except AttributeError:
        pass
    return out


gc.collect()
_ART = _load_art()
gc.collect()

from games import space_foes as F
from games import space_beam

SHIP_Y = 108
SHIP_SPEED = 80.0
SHOT_SPEED = 170.0
FIRE_GAP = 0.17
START_LIVES = 3
MAX_LIVES = 5
FIRST_EXTRA = 10000
EXTRA_EVERY = 30000
RESCUE_BONUS = 1000
SHOTS = 4                # two on screen alone, four as a pair
BOMBS = 10
BOOMS = 4
STARS = 8
VOICE_DIR = "/voice/"

# file name: the words on screen (one or two lines)
LINES = {
    "title": ("SPACE BATTLE!",),
    "fight": ("PREPARE TO FIGHT,", "EARTHLING."),
    "challenge": ("CHALLENGE STAGE!",),
    "captured": ("YOUR FIGHTER IS MINE!",),
    "rescued": ("FIGHTER RESCUED!",),
    "taunt": ("HA HA HA!", "GOT YOU, EARTHLING."),
    "over": ("GAME OVER,", "SPACE CADET."),
}


def is_challenge(stage):
    """Stages 3, 7, 11 and so on."""
    return stage % 4 == 3


class Bolt:
    def __init__(self, parent, sheet, frame):
        self.tg = sheet.sprite(frame, 0, 0)
        self.tg.hidden = True
        parent.append(self.tg)
        self.on = False
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0

    def start(self, x, y, vx, vy):
        self.on = True
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.tg.x = int(x)
        self.tg.y = int(y)
        self.tg.hidden = False

    def move(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y < 4 or self.y > 118 or self.x < -2 or self.x > 160:
            self.stop()
        else:
            self.tg.x = int(self.x)
            self.tg.y = int(self.y)

    def stop(self):
        self.on = False
        self.tg.hidden = True


class Game(Game):
    ID = "space"
    TITLE = "SPACE BATTLE"
    FPS = 30
    PROMPT_Y = 86

    def setup(self):
        ship, captive, foes, boom, shots, beam, beam_pal, life = _ART
        root = self.root
        root.append(gfx.background(0x000008))
        root.append(gfx.starfield(28, 11, 0x404060))
        # a few drifting stars, cheap to redraw
        dot = displayio.Bitmap(1, 1, 1)
        pal = displayio.Palette(1)
        pal[0] = 0x9090B0
        self.stars = []
        for i in range(STARS):
            tg = displayio.TileGrid(dot, pixel_shader=pal, x=random.randrange(160),
                                    y=10 + i * 13)
            root.append(tg)
            self.stars.append([tg, float(tg.y), 8.0 + (i % 3) * 7])
        self.fleet = F.Fleet(root, foes)
        self.beam = space_beam.Capture(root, beam, beam_pal, captive)
        self.ship = ship.sprite(0, 0, SHIP_Y)
        self.wing = ship.sprite(0, 0, SHIP_Y)      # the second of a pair
        self.wing.hidden = True
        root.append(self.ship)
        root.append(self.wing)
        self.shots = [Bolt(root, shots, 0) for _ in range(SHOTS)]
        self.bombs = [Bolt(root, shots, 1) for _ in range(BOMBS)]
        self.booms = []
        for _ in range(BOOMS):
            tg = boom.sprite(0, 0, 0)
            tg.hidden = True
            root.append(tg)
            self.booms.append([tg, 0.0])
        self.boom_i = 0
        self.attach_hud(Hud(root, life, max_lives=MAX_LIVES))
        self.stage_text = gfx.Text(122, 120, 6, gfx.GREY)
        root.append(self.stage_text.group)
        self.logo = gfx.Overlay([(6, gfx.CYAN, 3), (6, gfx.MAGENTA, 3)])
        self.logo.set("SPACE", "BATTLE", cy=38)
        root.append(self.logo.group)
        self.caption = gfx.Overlay([(22, gfx.CYAN, 1), (22, gfx.CYAN, 1)],
                                   border=0x2050C0, pad=2)
        root.append(self.caption.group)
        self.caption_t = 0.0
        self.banner = gfx.Overlay([(16, gfx.YELLOW, 1), (16, gfx.WHITE, 1)])
        root.append(self.banner.group)

        self.lives = START_LIVES
        self.next_extra = FIRST_EXTRA
        self.stage = 0
        self.ship_x = 80.0
        self.ship_y = SHIP_Y
        self.dual = False
        self.alive = True
        self.held = False            # in the tractor beam
        self.safe_t = 0.0
        self.down_t = 0.0
        self.fire_t = 0.0
        self.state = "ready"
        self.state_t = 0.0
        self.hits = 0
        self.title_said = False
        self.hud.set_lives(self.lives)
        self._place_ship()

    def teardown(self):
        self.sound.hush()

    # --- speech and messages ---
    def say(self, key, seconds=2.4):
        words = LINES[key]
        self.caption.set(words[0], words[1] if len(words) > 1 else "", cy=92)
        self.caption_t = seconds
        self.sound.say(VOICE_DIR + key + ".wav")

    def wait_update(self, dt):
        if not self.title_said:
            self.title_said = True
            self.sound.say(VOICE_DIR + "title.wav")    # the logo is its caption
        self._drift(dt)

    def on_start(self):
        self.logo.hidden = True
        self.say("fight")
        self._next_stage()

    # --- stages ---
    def _next_stage(self):
        self.stage += 1
        self.stage_text.set("ST %d" % self.stage)
        self.state = "intro"
        self.state_t = 2.2
        self.hits = 0
        if is_challenge(self.stage):
            self.banner.set("STAGE %d" % self.stage, "NO SHOOTING BACK", cy=62)
            self.say("challenge")
        else:
            self.banner.set("STAGE %d" % self.stage, "", cy=62)

    def _begin_stage(self):
        self.banner.set("")
        self.state = "play"
        if is_challenge(self.stage):
            self.fleet.new_challenge(self.stage)
        else:
            self.fleet.new_wave(self.stage)

    def _stage_cleared(self):
        self.state = "clear"
        self.state_t = 2.0
        if is_challenge(self.stage):
            total = len(self.fleet.all)
            if self.hits == total:
                bonus = 5000
                self.banner.set("PERFECT!", "BONUS %d" % bonus, cy=62)
            else:
                bonus = self.hits * 100
                self.banner.set("HITS %d OF %d" % (self.hits, total),
                                "BONUS %d" % bonus, cy=62)
            self.add_score(bonus)
            self.sound.play("bonus")
        else:
            self.banner.set("WAVE CLEARED", "", cy=62)

    def on_score(self, n):
        if self.score >= self.next_extra:
            self.next_extra += EXTRA_EVERY
            if self.lives < MAX_LIVES:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")

    # --- your ship ---
    def _place_ship(self):
        x = int(self.ship_x)
        left = x - 11 if self.dual else x - 5
        if self.ship.x != left:
            self.ship.x = left
        if self.wing.x != x and self.dual:
            self.wing.x = x
        show = self.alive and not self.held
        blink = self.safe_t > 0 and int(self.safe_t * 10) & 1
        self.ship.hidden = not show or bool(blink)
        self.wing.hidden = not (show and self.dual) or bool(blink)

    def attack_ok(self):
        return (self.state == "play" and self.alive and not self.held
                and not self.beam.busy())

    def can_be_caught(self):
        return self.alive and not self.held and self.safe_t <= 0

    def ship_caught(self):
        self.held = True
        for s in self.shots:
            s.stop()
        self.sound.play("ufo")
        self.lights.flash((0, 120, 255), 0.8)

    def release_ship(self):
        """The boss was shot before it got you all the way up."""
        self.held = False
        self.safe_t = 1.0

    def ship_taken(self):
        self.say("captured")
        self.held = False
        self._lose_ship()

    def rescued(self):
        self.dual = True
        self.ship_x = min(max(self.ship_x, 13.0), 147.0)
        self.wing.x = int(self.ship_x)
        self.add_score(RESCUE_BONUS)
        self.say("rescued")
        self.lights.flash((0, 255, 80), 0.6)

    def captive_lost(self, x, y):
        self._explode(x, y)
        self.caption.set("FIGHTER LOST", "", cy=92)
        self.caption_t = 1.5

    def _lose_ship(self):
        self.alive = False
        self.down_t = 2.2
        self.lives -= 1
        self.hud.set_lives(self.lives)
        for b in self.bombs:
            b.stop()

    def _hit_ship(self, x):
        """Something struck the ship at screen column x."""
        self.sound.play("die")
        self.lights.flash((255, 0, 0), 0.6)
        if self.dual:                     # one of the pair is lost, no life
            self._explode(self.ship_x - 11 if x < self.ship_x else self.ship_x, SHIP_Y)
            self.dual = False
            self.wing.hidden = True
            self.ship_x += 5 if x < self.ship_x else -5
            self.safe_t = 1.2
            return
        self._explode(self.ship_x - 5, SHIP_Y)
        self._lose_ship()
        if self.lives > 0:
            self.say("taunt", 2.6)

    def _game_over(self):
        self.state = "over"
        self.alive = False
        self._place_ship()
        self.logo.hidden = True
        self.finish(self.banner, cy=50)
        self.say("over", 5.0)
        self.caption.set(LINES["over"][0], LINES["over"][1], cy=100)

    def _move_ship(self, dt):
        if not self.alive:
            if self.state != "over":
                self.down_t -= dt
                if self.down_t <= 0:
                    if self.lives <= 0:
                        self._game_over()
                    else:
                        self.alive = True
                        self.safe_t = 2.0
                        self.ship_x = 80.0
            return
        if self.safe_t > 0:
            self.safe_t -= dt
        if self.held:
            return
        inp = self.input
        half = 11 if self.dual else 5
        x = self.ship_x + inp.x * SHIP_SPEED * dt
        self.ship_x = min(max(x, half + 1.0), 159.0 - half)
        self.fire_t -= dt
        if (inp.held[A] or inp.held[B] or inp.pressed[A] or inp.pressed[B]) and self.fire_t <= 0:
            self._fire()

    def _fire(self):
        free = [s for s in self.shots if not s.on]
        busy = len(self.shots) - len(free)
        if self.dual:
            if len(free) < 2:
                return
            free[0].start(self.ship_x - 7, SHIP_Y - 4, 0.0, -SHOT_SPEED)
            free[1].start(self.ship_x + 4, SHIP_Y - 4, 0.0, -SHOT_SPEED)
        else:
            if busy >= 2:
                return
            free[0].start(self.ship_x - 1, SHIP_Y - 4, 0.0, -SHOT_SPEED)
        self.fire_t = FIRE_GAP
        self.sound.play("shoot")

    # --- everything else ---
    def drop_bomb(self, x, y, speed):
        if not self.attack_ok() or y > SHIP_Y - 20:
            return
        for b in self.bombs:
            if not b.on:
                aim = (self.ship_x - x) * speed / max(SHIP_Y - y, 20)
                b.start(x, y, min(max(aim, -45.0), 45.0), float(speed))
                return

    def _explode(self, x, y):
        boom = self.booms[self.boom_i]
        self.boom_i = (self.boom_i + 1) % len(self.booms)
        boom[0].x = int(x)
        boom[0].y = int(y) - 1
        boom[0][0] = 0
        boom[0].hidden = False
        boom[1] = 0.36

    def _drift(self, dt):
        for s in self.stars:
            y = s[1] + s[2] * dt
            if y >= 118:
                y = 10.0
                s[0].x = random.randrange(160)
            s[1] = y
            if s[0].y != int(y):
                s[0].y = int(y)

    def _shots_hit(self, dt):
        fleet = self.fleet
        for s in self.shots:
            if not s.on:
                continue
            before = s.y
            s.move(dt)
            if not s.on:
                continue
            x = s.x + 1
            top = s.y
            low = before + 5                 # sweep, so nothing is skipped
            if self.beam.hit_by(x, top):
                s.stop()
                self._explode(self.beam.x, self.beam.y)
                self.sound.play("boom")
                continue
            for e in fleet.all:
                if (e.state > F.WAIT and e.x - 1 <= x <= e.x + F.FW
                        and top < e.y + F.FH and low > e.y):
                    s.stop()
                    self._strike(e)
                    break

    def _strike(self, e):
        attacking = e.state in F.ATTACKING
        carrying = e is self.beam.holder and self.beam.state == space_beam.HELD
        points = self.fleet.hurt(e)
        if not points:
            self.sound.play("hit")
            return
        if carrying and attacking:
            points *= 2
        self.hits += 1
        self._explode(e.x, e.y)
        self.sound.play("boom" if e.kind == F.BOSS else "hit")
        self.beam.destroyed(e, attacking, self)
        self.add_score(points)

    def _dangers(self, dt):
        reach = 11 if self.dual else 5
        mortal = self.alive and not self.held and self.safe_t <= 0 and self.state != "over"
        for b in self.bombs:
            if not b.on:
                continue
            b.move(dt)
            if (b.on and mortal and SHIP_Y - 2 <= b.y <= SHIP_Y + 7
                    and abs(b.x + 1 - self.ship_x) < reach):
                b.stop()
                self._hit_ship(b.x)
                mortal = False
        if not mortal or self.fleet.challenge:    # no ramming in a challenge
            return
        for e in self.fleet.all:
            if (e.state > F.WAIT and e.y + F.FH > SHIP_Y + 2 and e.y < SHIP_Y + 8
                    and abs(e.x + F.FW / 2 - self.ship_x) < reach + 3):
                x = e.x
                e.hp = 1
                self._strike(e)             # ramming takes the enemy with you
                self._hit_ship(x + F.FW / 2)
                return

    def update(self, dt):
        self._drift(dt)
        if self.caption_t > 0:
            self.caption_t -= dt
            if self.caption_t <= 0:
                self.caption.hidden = True
        for boom in self.booms:
            if boom[1] > 0:
                boom[1] -= dt
                if boom[1] <= 0:
                    boom[0].hidden = True
                else:
                    boom[0][0] = min(int((0.36 - boom[1]) / 0.12), 2)
        self._move_ship(dt)
        self.fleet.update(dt, self)
        if self.state != "over":
            self.beam.update(dt, self)
        self._shots_hit(dt)
        self._dangers(dt)
        self._place_ship()
        if self.state == "intro":
            self.state_t -= dt
            if self.state_t <= 0:
                self._begin_stage()
        elif self.state == "play":
            if (self.fleet.alive() == 0 and not self.beam.busy() and self.alive):
                self._stage_cleared()
        elif self.state == "clear":
            self.state_t -= dt
            if self.state_t <= 0:
                self._next_stage()
