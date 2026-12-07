# THE BLUE BARON - a biplane ace over the front in 1917 (original art).
# Joystick: fly.  A: twin guns (hold).  B: barrel roll to dodge.
# SELECT: drop a bomb.  START: pause.
# Shoot the yellow planes for power-ups.
# The other parts are baron_data, _art, _land, _foes, _war and _boss.
import gc
import sys
import displayio
from arcade import gfx
from arcade.game import Game, Hud
from arcade.inputs import A, B, SELECT
from arcade.gfx import SpriteSheet


def _load_art():
    """Draw every bitmap, then throw the art module away."""
    import games.baron_art as art
    out = art.land_tiles() + art.sheets()
    art = None
    del sys.modules["games.baron_art"]
    try:
        delattr(sys.modules["games"], "baron_art")
    except AttributeError:
        pass
    return out


# Drawn first, while the most memory is free: the art is gone again before the
# rest of the game is compiled. Compiling takes a lot of memory for a moment,
# so tidy up before each part.
gc.collect()
_ART = _load_art()
from games.baron_data import (SW, TOP, BOT, PW, PH, ENERGY, ROLL_TIME, MAX_ROLLS, EXTRA_LIFE,
                              FIRE_GAP, BARON_AT, BOSS_AFTER, STAGES, BARON, X_BOOM,
                              X_SMOKE, MAX_FOES, MAX_SHOTS, MARKED, SCOUT, STRAIGHT, EH)
gc.collect()
from games.baron_land import Land
gc.collect()
from games.baron_foes import Foes
gc.collect()
from games.baron_war import War
gc.collect()
from games.baron_boss import Boss

NOTE_Y = TOP + 9
BANNER_Y = 48
# the barrel roll: (sheet frame, mirrored) for each seventh of it
ROLL = ((1, False), (2, False), (3, False), (3, False), (3, True), (2, True), (1, True))


class Game(Land, Foes, War, Boss, Game):
    ID = "baron"
    TITLE = "BLUE BARON"
    FPS = 20

    def setup(self):
        gc.collect()
        self._build()
        gc.collect()
        self.banner.set("THE BLUE BARON", "A:GUNS  B:ROLL", "SELECT:BOMB", "A: START",
                        cy=BANNER_Y)
        self.sound.play("start")

    def _build(self):
        (tiles, pal, player, foes, baron, gotha, zep, ground, fx, shots, pickups,
         icon) = _ART
        root = self.root
        self.stage = 0
        self._init_land(tiles, pal, STAGES[0][1])
        self._init_ground(ground)
        self._init_boss(baron, gotha, zep)
        self._init_foes(foes, shots)
        self.player = player.sprite(0, 0, 0)
        self.p_group = displayio.Group()
        self.p_group.append(self.player)
        root.append(self.p_group)
        self._init_arms(shots, fx, pickups)

        self.attach_hud(Hud(root, icon, gfx.WHITE, lives_y=121))
        cell = SpriteSheet([("kkk.",) * 6, ("ggg.",) * 6], {"k": 0x403030, "g": gfx.GREEN})
        self.energy_bar = cell.sprite(1, 55, 121, cols=ENERGY)
        root.append(self.energy_bar)
        self.roll_text = gfx.Text(72, 121, 6, gfx.CYAN)
        root.append(self.roll_text.group)
        self.gun_text = gfx.Text(SW - 7 * 6, 121, 7, gfx.ORANGE)
        root.append(self.gun_text.group)
        # the boss's strength: a row of cells under the score, only when needed
        bar = SpriteSheet([("..",) * 3, ("rr",) * 3], {"r": gfx.RED})
        self.boss_bar = bar.sprite(0, 60, TOP + 1, cols=20)
        self.boss_bar.hidden = True
        root.append(self.boss_bar)
        self.boss_cells = 0
        self.note = gfx.Overlay([(15, gfx.YELLOW, 1)], border=gfx.GREY, pad=1)
        root.append(self.note.group)
        self.banner = gfx.Overlay([(15, gfx.YELLOW, 1), (17, gfx.WHITE, 1), (13, gfx.GREY, 1),
                                  (8, gfx.GREY, 1)])
        root.append(self.banner.group)

        self.lives = 3
        self.extra_at = EXTRA_LIFE
        self.hud.set_lives(self.lives)
        self.kills = 0
        self.energy = ENERGY
        self.rolls = 3
        self.bombs = 1
        self.roll_t = 0.0
        self.spread = False
        self.fast = False
        self.invuln = 0.0
        self.cool = 0.0
        self.wave_n = 0
        self.wave_t = 0.0
        self.stage_t = 0.0
        self.phase = 0
        self.phase_t = 0.0
        self.note_t = 0.0
        self.banner_t = 0.0
        self.timer = 0.0
        self.state = "ready"
        self.px = float((SW - PW) // 2)
        self.py = float(BOT - PH - 6)
        self._place_player()
        self._show_status()

    # --- HUD ------------------------------------------------------------------
    def _show_status(self):
        for i in range(ENERGY):
            self.energy_bar[i] = 1 if i < self.energy else 0
        self.roll_text.set("R%d  B%d" % (self.rolls, self.bombs))
        guns = "TRIPLE" if self.spread else "TWIN"
        self.gun_text.set(guns + ">" if self.fast else guns)

    def _draw_boss_bar(self):
        if not self.big:
            self.boss_bar.hidden = True
            return
        n = (max(0, self.big_hp) * 20 + self.big_max - 1) // self.big_max
        if self.boss_bar.hidden or n != self.boss_cells:
            self.boss_cells = n
            for i in range(20):
                self.boss_bar[i] = 1 if i < n else 0
            self.boss_bar.hidden = False

    def _note(self, s):
        self.note.set(s, cy=NOTE_Y + (6 if self.big else 0))
        self.note_t = 1.5

    def on_score(self, n):
        if self.score >= self.extra_at:
            self.extra_at += EXTRA_LIFE
            if self.lives < 5:
                self.lives += 1
                self.hud.set_lives(self.lives)
                self.sound.play("bonus")
                self._note("EXTRA PLANE!")

    def _pool(self, sheet, n):
        out = []
        for _ in range(n):
            s = sheet.sprite(0, 0, 0)
            s.hidden = True
            self.root.append(s)
            out.append(s)
        return out

    # --- the player -------------------------------------------------------------
    def _place_player(self, big=False):
        g = self.p_group
        scale = 2 if big else 1
        if g.scale != scale:
            g.scale = scale
        if big:                                    # looping: closer to the eye
            g.x = int(self.px) - PW // 2
            g.y = int(self.py) - PH // 2
        else:
            g.x = int(self.px)
            g.y = int(self.py)

    def _fly(self, dt):
        inp = self.input
        speed = 76.0 if self.fast else 54.0
        x = self.px + inp.x * speed * dt
        y = self.py + inp.y * speed * dt
        self.px = 0.0 if x < 0 else (SW - PW if x > SW - PW else x)
        low = BOT - PH
        self.py = TOP + 8 if y < TOP + 8 else (low if y > low else y)
        spr = self.player
        big = False
        if inp.pressed[B] and self.roll_t <= 0 and self.rolls > 0:
            self.rolls -= 1
            self.roll_t = ROLL_TIME
            self._show_status()
            self.sound.play("ufo")
        if self.roll_t > 0:
            self.roll_t -= dt
            if self.roll_t > 0:
                k = int((1.0 - self.roll_t / ROLL_TIME) * 7)
                frame, flip = ROLL[min(k, 6)]
                big = 1 < k < 5
            else:
                frame, flip = 0, False
                self.invuln = max(self.invuln, 0.2)
        else:
            frame = 1 if inp.x < -0.4 or inp.x > 0.4 else 0
            flip = inp.x > 0.4
        if spr[0] != frame:
            spr[0] = frame
        if spr.flip_x != flip:
            spr.flip_x = flip
        self._place_player(big)
        if self.invuln > 0:
            self.invuln -= dt
            self.p_group.hidden = self.invuln > 0 and int(self.invuln * 10) & 1 == 1
        # guns (not while upside down)
        self.cool -= dt
        if (inp.held[A] or inp.pressed[A]) and self.cool <= 0 and not big:
            self.cool = FIRE_GAP
            self._shoot()

    def _drop_bomb(self):
        if self.bombs <= 0:
            return
        self.bombs -= 1
        self._show_status()
        self._note("BOMBS AWAY!")
        for k in range(4):
            self._effect(X_BOOM, 20 + k * 36, 34 + (k & 1) * 30)
        self._bomb()
        self.sound.play("boom")

    def _hurt(self):
        """Something has hit you. False if it missed (rolling or just hit)."""
        if self.state != "play" or self.roll_t > 0 or self.invuln > 0:
            return False
        self.energy -= 1
        self._show_status()
        self.lights.flash((255, 40, 20), 0.4)
        if self.energy > 0:
            self.invuln = 1.2
            self.sound.play("hit")
            self._effect(X_SMOKE, int(self.px) + 2, int(self.py) + 3)
        else:
            self._die()
        return True

    def _die(self):
        self.lives -= 1
        self.hud.set_lives(self.lives)
        x = int(self.px)
        y = int(self.py)
        self._effect(X_BOOM, x - 2, y - 1)
        self._effect(X_BOOM, x + 6, y + 3)
        self._effect(X_SMOKE, x + 2, y + 2)
        self.p_group.hidden = True
        self.state = "dying"
        self.timer = 0.0
        self.note.hidden = True
        self.banner.set("SHOT DOWN!", "%d LEFT" % self.lives if self.lives else "",
                        cy=BANNER_Y)
        self.sound.play("die")
        self.lights.flash((255, 30, 30), 0.8)

    def _respawn(self):
        self._clear_air()
        self.energy = ENERGY
        self.spread = False
        self.fast = False
        self.rolls = max(self.rolls, 2)
        self.roll_t = 0.0
        self.invuln = 2.5
        self.px = float((SW - PW) // 2)
        self.py = float(BOT - PH - 6)
        self.player[0] = 0
        self._place_player()
        self.p_group.hidden = False
        self.banner.set("")
        self.banner_t = 0.0
        self.wave_t = 1.5
        self.state = "play"
        self._show_status()

    def _clear_air(self):
        for i in range(MAX_FOES):
            self._free_foe(i)
        for i in range(MAX_SHOTS):
            self._free_shot(i)
        self._clear_bullets()

    # --- stages -------------------------------------------------------------------
    def _start_stage(self):
        name = STAGES[self.stage % len(STAGES)][0]
        self.stage_t = 0.0
        self.wave_t = 2.0
        self.phase = 0
        self.phase_t = 0.0
        self.state = "play"
        self.banner.set("STAGE %d" % (self.stage + 1), name, "1917", cy=BANNER_Y)
        self.banner_t = 2.2

    def _next_stage(self):
        self.stage += 1
        self._clear_air()
        self._clear_pick()
        self._set_sections(STAGES[self.stage % len(STAGES)][1])
        self.rolls = min(MAX_ROLLS, self.rolls + 1)
        self.energy = ENERGY
        self._show_status()
        gc.collect()
        self._start_stage()

    def _director(self, dt):
        """Decides what comes next: waves, the Red Baron, then the boss."""
        self.stage_t += dt
        self.phase_t += dt
        self.wave_t -= dt
        phase = self.phase
        if phase == 0 or phase == 2:
            due = (self.stage_t >= BARON_AT if phase == 0
                   else self.phase_t >= BOSS_AFTER)
            if due:                                  # wait for a clear sky
                if self._free_slots() == MAX_FOES:
                    self.phase = phase + 1
                    self._start_big(BARON if phase == 0
                                    else STAGES[self.stage % len(STAGES)][2])
                    self.wave_t = 9.0
            elif self.wave_t <= 0:
                if self._free_slots() >= 3:
                    self.wave_t = max(1.7, 3.4 - 0.35 * self.stage)
                    self._wave()
                else:
                    self.wave_t = 0.5
        elif self.wave_t <= 0:
            # a lone marked plane keeps the power-ups coming in a long fight
            self.wave_t = 11.0
            self._add_foe(MARKED, STRAIGHT, 20 if self.px > SW // 2 else SW - 33, -EH, 0, 30)

    def _big_done(self, kind):
        if kind == BARON:
            self.phase = 2
            self.phase_t = 0.0
            self.wave_t = 2.0
            self._note("BARON DOWNED!")
        else:
            self.phase = 4          # cleared as soon as you are flying

    def _stage_clear(self):
        self.state = "clear"
        self.timer = 0.0
        self.banner_t = 0.0
        self._clear_bullets()
        self.note.hidden = True
        self.add_score(2000)
        self.banner.set("STAGE CLEAR", "BONUS 2000", cy=BANNER_Y)
        self.sound.play("bonus")

    def _game_over(self):
        self.state = "over"
        self.timer = 0.0
        self.note.hidden = True
        self.finish(self.banner)

    # --- main update ----------------------------------------------------------------
    def _world(self, dt):
        half = self._scroll(dt)
        self._update_ground(dt, half)
        self._update_foes(dt)
        self._update_big(dt)
        self._update_bullets(dt)
        self._update_shots(dt)
        self._update_fx(dt)

    def update(self, dt):
        st = self.state
        inp = self.input
        if st == "play":
            if self.banner_t > 0:
                self.banner_t -= dt
                if self.banner_t <= 0:
                    self.banner.set("")
            if self.note_t > 0:
                self.note_t -= dt
                if self.note_t <= 0:
                    self.note.hidden = True
            self._fly(dt)
            if inp.pressed[SELECT]:
                self._drop_bomb()
            self._world(dt)
            if self.state == "play":
                self._update_pick(dt)
                if self.phase == 4:
                    self._stage_clear()
                else:
                    self._director(dt)
        elif st == "ready":
            if inp.pressed[A]:
                inp.pressed[A] = False
                self._start_stage()
        elif st == "dying":
            self.timer += dt
            self._world(dt)
            if self.timer > 1.6 and self.state == "dying":
                if self.lives <= 0:
                    self._game_over()
                else:
                    self._respawn()
        elif st == "clear":
            self.timer += dt
            self._fly(dt)
            self._world(dt)
            if self.timer > 3.0:
                self._next_stage()
        elif st == "over":
            self.timer += dt
            if self.timer > 0.8 and (inp.pressed[A] or inp.pressed[B] or inp.pressed[SELECT]):
                self.quit()
