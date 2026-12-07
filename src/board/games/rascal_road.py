# ROAD RASCAL, part 2 of 5: the scrolling road.
# The road is a row of one-column TileGrids. They slide down up to 7 px, then
# the rows are shifted by one and a new row is built at the top. Redrawing is
# the slow part on this board, so a column that is all tarmac or all grass
# stays still: only edges, lane paint and scenery cost anything.
import random
from games.rascal_data import (
    TOP, CW, OX, COLS, ROWS, LEFT_MIN, RIGHT_MAX, WIDTH_MIN, WIDTH_MAX,
    GRASS, TUFT, TREE, ROCK, ROAD, DASH_L, DASH_R, T_LEFT, T_RIGHT, EDGES,)

# edge tile for each (top, bottom) pair, indexed (top + 4) + (bottom + 4) // 4
_EDGE = bytearray(16)
for _i in range(8):
    _EDGE[EDGES[_i][0] + 4 + (EDGES[_i][1] + 4) // 4] = _i


class Road:
    """Road methods of the game (mixed into Game)."""

    def _init_road(self, strips):
        self.strips = strips                  # one TileGrid per column
        self.cells = bytearray(COLS * ROWS)   # copy of their tiles, by rows
        self.run = bytearray(COLS)            # plain rows in a row, from the top
        self.moving = bytearray(COLS)
        self.lt = bytearray(ROWS + 1)         # left edge at the top of each row
        self.rt = bytearray(ROWS + 1)         # right edge likewise
        for r in range(ROWS + 1):
            self.lt[r] = 28
            self.rt[r] = 100
        self.road_n = 0
        self.road_wait = 14                   # straight at the start
        self.aim_l = 28
        self.aim_r = 100
        self.off = 0
        self.scroll_acc = 0.0
        self.gy = TOP - CW
        for r in range(ROWS - 1, -1, -1):
            self.road_n += 1
            self._build_row(r)
        for c in range(COLS):
            strips[c].y = self.gy

    def _cell(self, r, c, tile):
        i = r * COLS + c
        if self.cells[i] != tile:
            self.cells[i] = tile
            self.strips[c][r] = tile
        # is this column still plain all the way down?
        if tile != GRASS and tile != ROAD:
            self.run[c] = 0
        elif self.run[c] and self.cells[i + COLS] == tile:
            if self.run[c] < ROWS:
                self.run[c] += 1
        else:
            self.run[c] = 1
        self.moving[c] = self.run[c] < ROWS

    def _build_row(self, r):
        lt, lb = self.lt[r], self.lt[r + 1]
        rt, rb = self.rt[r], self.rt[r + 1]
        centre = (lt + rt) // 2
        dash = centre // CW if self.road_n % 3 else -1
        for c in range(COLS):
            x = c * CW
            t = lt - x               # left edge, relative to this tile
            b = lb - x
            u = x + CW - rt          # right edge, mirrored
            v = x + CW - rb
            if t >= CW and b >= CW or u >= CW and v >= CW:
                # scenery only near the sides, so most grass never moves
                h = (c * 7 + self.road_n * 13) % 29 if c < 1 or c > 14 else 1
                tile = TREE if h == 0 else ROCK if h == 11 else TUFT if h == 5 else GRASS
            elif t > -4 or b > -4:
                tile = T_LEFT + _EDGE[t + 4 + (b + 4) // 4]
            elif u > -4 or v > -4:
                tile = T_RIGHT + _EDGE[u + 4 + (v + 4) // 4]
            elif c == dash:
                tile = DASH_L if centre % CW < 4 else DASH_R
            else:
                tile = ROAD
            self._cell(r, c, tile)

    def _next_row(self):
        """Move every row down one and build the new top row."""
        cells = self.cells
        strips = self.strips
        i = COLS * ROWS - 1
        while i >= COLS:
            v = cells[i - COLS]
            if cells[i] != v:
                cells[i] = v
                strips[i % COLS][i // COLS] = v
            i -= 1
        lt, rt = self.lt, self.rt
        for r in range(ROWS, 0, -1):
            lt[r] = lt[r - 1]
            rt[r] = rt[r - 1]
        self.road_n += 1
        self.road_wait -= 1
        if self.road_wait <= 0:
            self._new_aim()
        left, right = lt[0], rt[0]
        # each edge moves at most 4 px, every other row
        if self.road_n & 1:
            if left < self.aim_l:
                left += 4
            elif left > self.aim_l:
                left -= 4
            if right < self.aim_r:
                right += 4
            elif right > self.aim_r:
                right -= 4
            if right - left < WIDTH_MIN:
                left, right = lt[0], rt[0]
        lt[0] = left
        rt[0] = right
        self._build_row(0)

    def _new_aim(self):
        """A straight, or a gentle bend / pinch. Long straights and small
        changes keep most columns still."""
        self.road_wait = random.randint(14, 30)
        if random.random() < max(0.2, 0.5 - 0.06 * self.level):
            return                                  # carry on straight
        narrow = min(self.level, 5) * 4
        width = self.aim_r - self.aim_l + random.choice((-16, -8, 0, 0, 8, 16))
        width = max(WIDTH_MIN + 4, min(width, WIDTH_MAX - narrow))
        left = self.aim_l + random.choice((-24, -16, -8, 8, 16, 24))
        left = max(LEFT_MIN, min(left, RIGHT_MAX - width))
        self.aim_l = left
        self.aim_r = left + width

    def _scroll(self, dt):
        """Advance the road; returns the pixels moved this frame."""
        self.scroll_acc += self.speed * dt
        step = int(self.scroll_acc)
        if not step:
            return 0
        self.scroll_acc -= step
        self.off += step
        while self.off >= CW:
            self.off -= CW
            self._next_row()
        self.gy = TOP - CW + self.off
        for c in range(COLS):
            if self.moving[c]:
                self.strips[c].y = self.gy
        return step

    def left_at(self, y):
        """Screen x of the first road pixel at screen row y."""
        p = y - self.gy
        p = 0 if p < 0 else (ROWS * CW - 1 if p >= ROWS * CW else p)
        r = p // CW
        a = self.lt[r]
        return OX + a + (self.lt[r + 1] - a) * (p % CW) // CW

    def right_at(self, y):
        """Screen x just past the last road pixel at screen row y."""
        p = y - self.gy
        p = 0 if p < 0 else (ROWS * CW - 1 if p >= ROWS * CW else p)
        r = p // CW
        a = self.rt[r]
        return OX + a + (self.rt[r + 1] - a) * (p % CW) // CW

    def centre_at(self, y):
        return (self.left_at(y) + self.right_at(y)) // 2
