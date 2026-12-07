# ROAD RASCAL, part 2 of 5: the scrolling road.
# The road is one small TileGrid. It slides down up to 7 px, then the rows
# are shifted by one and a new row is built at the top.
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

    def _init_road(self, grid):
        self.grid = grid
        self.cells = bytearray(COLS * ROWS)   # copy of the grid's tiles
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
        grid.y = self.gy

    def _cell(self, i, tile):
        if self.cells[i] != tile:
            self.cells[i] = tile
            self.grid[i] = tile

    def _build_row(self, r):
        lt, lb = self.lt[r], self.lt[r + 1]
        rt, rb = self.rt[r], self.rt[r + 1]
        base = r * COLS
        centre = (lt + rt) // 2
        dash = centre // CW if self.road_n % 3 else -1
        for c in range(COLS):
            x = c * CW
            t = lt - x               # left edge, relative to this tile
            b = lb - x
            u = x + CW - rt          # right edge, mirrored
            v = x + CW - rb
            if t >= CW and b >= CW or u >= CW and v >= CW:
                h = (c * 7 + self.road_n * 13) % 31
                tile = TREE if h == 0 else ROCK if h == 11 else TUFT if h % 5 == 2 else GRASS
            elif t > -4 or b > -4:
                tile = T_LEFT + _EDGE[t + 4 + (b + 4) // 4]
            elif u > -4 or v > -4:
                tile = T_RIGHT + _EDGE[u + 4 + (v + 4) // 4]
            elif c == dash:
                tile = DASH_L if centre % CW < 4 else DASH_R
            else:
                tile = ROAD
            self._cell(base + c, tile)

    def _next_row(self):
        """Move every row down one and build the new top row."""
        cells = self.cells
        grid = self.grid
        i = COLS * ROWS - 1
        while i >= COLS:
            v = cells[i - COLS]
            if cells[i] != v:
                cells[i] = v
                grid[i] = v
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
        # each edge moves at most 4 px per row; gently (every other row) at first
        if self.road_n & 1 or self.level > 2:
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
        self.road_wait = random.randint(6, 16)
        narrow = min(self.level, 5) * 4
        width = random.randrange(WIDTH_MIN + 4, WIDTH_MAX + 1 - narrow, 4)
        left = random.randrange(LEFT_MIN, RIGHT_MAX - width + 1, 4)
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
        self.grid.y = self.gy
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
