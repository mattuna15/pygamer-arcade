# Space Battle: the tractor beam, the captured fighter and its rescue.
import displayio
from games import space_foes as F

IDLE, BEAMING, CATCHING, HELD, FREE = range(5)

BEAM_TIME = 3.2          # how long a boss holds its beam open
BEAM_GROW = 0.5          # it cannot catch you until this much has passed
CATCH_TIME = 1.6         # your ship's tumble up into the boss
REACH = 13               # how close to the beam's centre gets you caught
FALL_SPEED = 45.0


class Capture:
    def __init__(self, parent, bitmap, palette, captive_sheet):
        self.beam = displayio.TileGrid(bitmap, pixel_shader=palette, tile_width=33,
                                       tile_height=bitmap.height)
        self.beam.hidden = True
        parent.append(self.beam)
        self.ship = captive_sheet.sprite(0, 0, 0)
        self.ship.hidden = True
        parent.append(self.ship)
        self.state = IDLE
        self.holder = None       # the boss that is beaming or holding
        self.t = 0.0
        self.x = 0.0
        self.y = 0.0

    def reset(self):
        self.state = IDLE
        self.holder = None
        self.beam.hidden = True
        self.ship.hidden = True
        self.ship.flip_x = self.ship.flip_y = False

    def available(self, game):
        """May a boss try for your ship? Only with a spare ship in reserve."""
        return (self.state == IDLE and not game.dual and game.lives > 1
                and game.stage > 1 and not any(
                    e.state in (F.BEAMGO, F.BEAM) for e in game.fleet.all))

    def busy(self):
        return self.state in (CATCHING, FREE)

    def open(self, boss):
        if self.state != IDLE:
            boss.state = F.RETURN
            return
        self.state = BEAMING
        self.holder = boss
        self.t = 0.0
        self.beam.x = int(boss.x) + F.FW // 2 - 16
        self.beam.y = int(boss.y) + F.FH
        self.beam[0] = 0
        self.beam.hidden = False

    def _move_ship(self):
        x = int(self.x)
        y = int(self.y)
        if self.ship.x != x:
            self.ship.x = x
        if self.ship.y != y:
            self.ship.y = y

    def destroyed(self, boss, was_attacking, game):
        """A boss has just been shot."""
        if boss is not self.holder:
            return
        self.holder = None
        self.beam.hidden = True
        if self.state == CATCHING:          # caught in time: you drop back
            self.state = IDLE
            self.ship.hidden = True
            self.ship.flip_x = self.ship.flip_y = False
            game.release_ship()
        elif self.state == HELD:
            if was_attacking:               # shot while swooping: rescue!
                self.state = FREE
            else:
                self.state = IDLE
                self.ship.hidden = True
                game.captive_lost(self.x, self.y)
        else:
            self.state = IDLE

    def hit_by(self, x, y):
        """Did your own shot at (x, y) hit the captured fighter?"""
        if self.state != HELD:
            return False
        if self.x - 2 <= x <= self.x + 10 and self.y <= y <= self.y + 9:
            self.state = IDLE
            self.holder = None
            self.ship.hidden = True
            return True
        return False

    def update(self, dt, game):
        s = self.state
        if s == IDLE:
            return
        boss = self.holder
        if s == BEAMING:
            self.t += dt
            self.beam[0] = int(self.t * 12) % 3
            if (self.t > BEAM_GROW and game.can_be_caught() and game.lives > 1
                    and abs(game.ship_x - (boss.x + F.FW / 2)) < REACH):
                self.state = CATCHING
                self.t = 0.0
                self.x = float(game.ship_x - 5)
                self.y = float(game.ship_y)
                self._move_ship()
                self.ship.hidden = False
                game.ship_caught()
            elif self.t > BEAM_TIME:
                self.state = IDLE
                self.holder = None
                self.beam.hidden = True
                game.fleet.go_home(boss)
        elif s == CATCHING:
            self.t += dt
            self.beam[0] = int(self.t * 12) % 3
            k = min(self.t / CATCH_TIME, 1.0)
            self.x += (boss.x - self.x) * min(dt * 3, 1.0)
            self.y = game.ship_y + (boss.y + F.FH - game.ship_y) * k
            spin = int(self.t * 10) & 3     # tumble as it rises
            self.ship.flip_x = spin in (1, 2)
            self.ship.flip_y = spin >= 2
            self._move_ship()
            if k >= 1.0:
                self.state = HELD
                self.ship.flip_x = False
                self.ship.flip_y = True
                self.beam.hidden = True
                game.fleet.go_home(boss)
                game.ship_taken()
        elif s == HELD:
            self.x = boss.x
            self.y = boss.y - 10
            self._move_ship()
        elif s == FREE:
            tx = game.ship_x + 1.0
            self.ship.flip_y = False
            step = FALL_SPEED * dt
            self.x += min(max(tx - self.x, -step * 2), step * 2)
            self.y = min(self.y + step, float(game.ship_y))
            self._move_ship()
            if (self.y >= game.ship_y and abs(self.x - tx) < 3
                    and game.can_be_caught()):
                self.state = IDLE
                self.ship.hidden = True
                game.rescued()
