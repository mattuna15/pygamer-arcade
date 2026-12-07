# CANYON RAIDER, part 2 of 4: stages, scrolling terrain.
import random
from games.raider_data import (
    TOP, BOT, CW, COLS, STEP, UNITS, ROWS, T_EMPTY, T_FILL, T_FLOOR, T_CEIL, T_ROOF,
    T_WINDOWS, CITY, MAZE, BASE, STAGE_NAMES, STAGE_COLS, MAX_SUM, STAGE_COLOURS,
    SCROLL_SPEED, EMPTY, FUEL, SILO, GUN, PERSON, MAX_GROUND, BOSS_STOP, rock_tile,)


class Land:
    """Terrain methods of the game (mixed into Game)."""

    # --- terrain ---------------------------------------------------------------
    def _start_stage(self, stage, announce=True):
        self.stage = stage
        self.stage_cols = STAGE_COLS[stage]
        self.since_fuel = 0
        self.since_obj = 0
        self.city_left = 0
        c = STAGE_COLOURS[stage]
        for i in range(3):
            self.rock[i + 1] = c[i]
        self.stage_text.set("%d-%d" % (self.loop + 1, stage + 1))
        if announce:
            self.banner.set("STAGE %d-%d" % (self.loop + 1, stage + 1), STAGE_NAMES[stage], cy=30)
            self.banner_t = 1.6

    def _set_tile(self, k, i, tile):
        if self.rows[k][i] != tile:
            self.rows[k][i] = tile
            self.strips[k][i] = tile

    def _set_column(self, i, fh, fd, ch, cd, city=False):
        self.fh[i], self.fd[i], self.ch[i], self.cd[i] = fh, fd, ch, cd
        fl, fr = fh * STEP, (fh + fd) * STEP
        cl, cr = ch * STEP, (ch + cd) * STEP
        for r in range(ROWS):
            deep = r * CW                    # ceiling: pixels above this cell
            self._set_tile(r, i, rock_tile(cl - deep, cr - deep, T_CEIL))
            low = (ROWS - 1 - r) * CW        # floor: pixels below this cell
            if not city:
                tile = rock_tile(fl - low, fr - low, T_FLOOR)
            elif fl <= low:
                tile = T_EMPTY
            elif fl <= low + CW:
                tile = T_ROOF + (fl - low) // 4 - 1
            else:
                tile = T_WINDOWS + (0 if (i * 7 + r * 5 + fh) % 3 else 1)
            self._set_tile(ROWS + r, i, tile)

    def _sort_strips(self):
        """Decide which strips are hidden, still or moving."""
        for k in range(ROWS * 2):
            row = self.rows[k]
            low, high = min(row), max(row)
            self.strips[k].hidden = high == T_EMPTY
            self.moving[k] = high != T_EMPTY and not (low == T_FILL and high == T_FILL)

    def _next_column(self):
        """Scroll the column data left one place and generate the new column."""
        fh, fd, ch, cd = self.fh, self.fd, self.ch, self.cd
        for i in range(COLS - 1):
            j = i + 1
            fh[i], fd[i], ch[i], cd[i] = fh[j], fd[j], ch[j], cd[j]
        for k in range(ROWS * 2):
            row = self.rows[k]
            tg = self.strips[k]
            for i in range(COLS - 1):
                v = row[i + 1]
                if row[i] != v:
                    row[i] = v
                    tg[i] = v

        if not self.boss_on:
            self.stage_cols -= 1
            if self.stage_cols <= 0:
                if self.stage == BASE:
                    self._spawn_boss()
                else:
                    self._start_stage(self.stage + 1)
        stage = self.stage
        kind = self._choose_object()
        wanted = kind
        last = COLS - 1
        prev_f = fh[last - 1] + fd[last - 1]
        prev_c = ch[last - 1] + cd[last - 1]
        limit = MAX_SUM[stage]

        if stage == CITY:
            if self.city_left <= 0:
                self.city_left = random.randint(2, 4)
                self.city_h = random.randint(2, 10)
            self.city_left -= 1
            nc = max(0, min(2, prev_c + random.choice((-1, 0, 0, 1))))
            if prev_c > 2:
                nc = prev_c - 1
            nf = min(self.city_h, limit - max(prev_c, nc))
            # a person only on a roof the ship can get down to
            if kind == PERSON and (nf > prev_f or not self.city_left):
                kind = EMPTY
            self._set_column(last, nf, 0, prev_c, nc - prev_c, city=True)
        else:
            if self.boss_on or stage == BASE:
                nf = prev_f + _toward(prev_f, 3)
                nc = prev_c + _toward(prev_c, 1)
            elif stage == MAZE:
                self.target_n -= 1
                if self.target_n <= 0:
                    self.target_n = random.randint(5, 10)
                    self.target_f = random.randint(5, 12)
                nf = prev_f + _toward(prev_f, self.target_f)
                nc = prev_c + _toward(prev_c, limit - nf)
            else:
                self.target_n -= 1
                if self.target_n <= 0:
                    self.target_n = random.randint(3, 7)
                    self.target_f = random.randint(2, 8)
                    self.target_c = random.randint(1, 5)
                # jagged: mostly head for the target, sometimes wobble
                nf = prev_f + (_toward(prev_f, self.target_f) or random.choice((-1, 1)))
                nc = prev_c + (_toward(prev_c, self.target_c) or random.choice((-1, 1)))
            nf = max(1, min(UNITS - 1, nf))
            nc = max(0, min(UNITS - 1, nc))
            if kind or self.level_next:
                nf = prev_f          # objects stand on level ground
            # keep the gap open, still moving at most one unit per column
            if nf + nc > limit:
                nc = max(0, prev_c - 1)
            if nf + nc > limit and not kind:
                nf = max(1, prev_f - 1)
            self._set_column(last, prev_f, nf - prev_f, prev_c, nc - prev_c)

        # leave a ledge after a person so there is room to swoop in
        self.level_next = wanted == PERSON and kind == PERSON
        if self.level_next:
            self.since_person = 0
            self.person_gap = random.randint(12, 22)
        if kind:
            self._add_ground(kind, last * CW - self.off, BOT - self.fh[last] * STEP - 8)

    def _choose_object(self):
        """What (if anything) should stand on the column being generated."""
        if self.boss_on or self.stage == BASE:
            return EMPTY
        self.since_fuel += 1
        self.since_obj += 1
        self.since_person += 1
        if self.since_fuel >= 13:
            kind = FUEL
        elif self.since_person >= self.person_gap and self.since_obj >= 2:
            kind = PERSON
        elif self.since_obj < 3 or random.random() > 0.22 + 0.04 * self.loop:
            return EMPTY
        else:
            r = random.random()
            if self.stage == MAZE:
                kind = GUN if r < 0.35 else (FUEL if r < 0.75 else SILO)
            else:
                kind = SILO if r < 0.55 else (GUN if r < 0.8 else FUEL)
        self.since_obj = 0
        if kind == FUEL:
            self.since_fuel = 0
        return kind

    def floor_y(self, x):
        """Screen y of the floor surface under screen pixel x."""
        p = x + self.off
        i = min(COLS - 1, max(0, p // CW))
        return BOT - (self.fh[i] * STEP + (self.fd[i] * (p % CW + 1)) // 2)

    def ceil_y(self, x):
        """Screen y of the first open pixel below the ceiling at screen x."""
        p = x + self.off
        i = min(COLS - 1, max(0, p // CW))
        return TOP + self.ch[i] * STEP + (self.cd[i] * (p % CW + 1)) // 2

    def _scroll(self, dt):
        if self.boss_on and self.boss.x <= BOSS_STOP:
            return 0
        speed = min(SCROLL_SPEED + 7.0 * self.loop, 62.0)
        self.scroll_acc += speed * dt
        step = int(self.scroll_acc)
        if not step:
            return 0
        self.scroll_acc -= step
        if self.boss_on:
            step = min(step, self.boss.x - BOSS_STOP)
            self.boss.x -= step
        for i in range(MAX_GROUND):
            if self.g_kind[i]:
                self.g_x[i] -= step
                if self.g_x[i] <= -8:
                    self._free_ground(i)
                else:
                    self.g_spr[i].x = self.g_x[i]
        self.off += step
        if self.off >= CW:
            while self.off >= CW:
                self.off -= CW
                self._next_column()
            self._sort_strips()
        x = -self.off
        for k in range(ROWS * 2):
            if self.moving[k]:
                self.strips[k].x = x
        return step


def _toward(value, target):
    if value < target:
        return 1
    return -1 if value > target else 0
