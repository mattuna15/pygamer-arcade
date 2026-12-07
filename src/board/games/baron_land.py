# THE BLUE BARON, the scrolling landscape.
# Redrawing is the slow part on this board, so the land is built from
# one-column TileGrids: a column of plain ground stays still, and only columns
# with something in them cost anything. The left and right halves take turns
# to move, so each frame redraws at most half of the busy columns.
import random
import displayio
from games.baron_data import (TOP, CW, HCOLS, ROWS, SCROLL, FIELDS, RIVER, VILLAGE,
                              RAILWAY, FOREST, FRONT)

GRASS, MUD, TUFT, WHEAT, PLOUGH, HEDGE_V, HEDGE_H, TREE = 0, 1, 2, 3, 4, 5, 6, 7
WOOD, HOUSE, BARN, CHURCH, WATER, BANK_L, BANK_R, BRIDGE = 8, 9, 10, 11, 12, 13, 14, 15
RAIL, ROAD, TRENCH, WIRE, CRATER, CRATER2, SAND = 16, 17, 18, 19, 20, 21, 22

# "stamps": patches of scenery
ST_WHEAT, ST_PLOUGH, ST_FARM, ST_TREES, ST_VILLAGE, ST_WOOD, ST_TRENCH, ST_CRATERS = range(8)
SECTION_STAMPS = (
    bytes((ST_WHEAT, ST_PLOUGH, ST_FARM, ST_WHEAT, ST_TREES)),     # fields
    bytes((ST_TREES, ST_WHEAT, ST_FARM)),                          # river
    bytes((ST_VILLAGE, ST_VILLAGE, ST_FARM, ST_PLOUGH)),           # village
    bytes((ST_VILLAGE, ST_TREES, ST_PLOUGH, ST_WHEAT)),            # railway
    bytes((ST_WOOD, ST_WOOD, ST_WOOD, ST_TREES)),                  # forest
    bytes((ST_CRATERS, ST_TRENCH, ST_CRATERS, ST_TRENCH)),         # front
)
SECTION_ROWS = 34
LINE_COL = (5, 4)          # column of the river / road / railway in each half


class Land:
    """Landscape methods of the game (mixed into Game)."""

    def _init_land(self, tiles, pal, sections):
        self.strips = []
        for c in range(HCOLS * 2):
            tg = displayio.TileGrid(tiles, pixel_shader=pal, width=1, height=ROWS,
                                    tile_width=CW, tile_height=CW, x=c * CW, y=TOP - CW)
            self.root.append(tg)
            self.strips.append(tg)
        self.cells = bytearray(HCOLS * 2 * ROWS)   # copy of the tiles, by half and row
        self.run = bytearray(HCOLS * 2)            # equal plain rows from the top
        self.moving = bytearray(HCOLS * 2)
        self.new_row = bytearray(HCOLS)
        self.off = bytearray(2)
        self.row_n = 0
        self.st_kind = bytearray(2)
        self.st_col = bytearray(2)
        self.st_w = bytearray(2)
        self.st_h = bytearray(2)
        self.st_i = bytearray(2)
        self.st_gap = bytearray(2)
        self.turn = 0
        self.scroll_t = 0.0
        self.sections = sections
        self.sec_n = -1
        self._next_section()
        for r in range(ROWS - 1, -1, -1):
            for h in (0, 1):
                self._make_row(h)
                self._put_row(h, r)
            self._count_row()

    def _next_section(self):
        self.sec_n += 1
        self.section = self.sections[self.sec_n % len(self.sections)]
        self.sec_left = SECTION_ROWS
        # the long thin feature, if any, runs down one half
        s = self.section
        self.line = 1 if s == RIVER else 2 if s == VILLAGE else 3 if s == RAILWAY else 0
        self.line_half = random.randint(0, 1)

    def _set_sections(self, sections):
        """A new stage: its first kind of country scrolls in from the top."""
        self.sections = sections
        self.sec_n = -1
        self._next_section()

    def _count_row(self):
        self.row_n += 1
        if self.row_n & 1 == 0:
            self.sec_left -= 1
            if self.sec_left <= 0:
                self._next_section()

    def _new_stamp(self, h):
        kinds = SECTION_STAMPS[self.section]
        k = kinds[random.randrange(len(kinds))]
        w = 3                   # narrow patches: fewer columns to redraw
        height = random.randint(6, 10)
        if k == ST_FARM:
            height = 4
        elif k == ST_TREES:
            w, height = 2, random.randint(3, 7)
        elif k == ST_WOOD:
            height = random.randint(8, 15)
        elif k == ST_TRENCH:
            w, height = random.randint(4, 5), 3
        elif k == ST_CRATERS:
            height = random.randint(4, 7)
        self.st_kind[h] = k
        self.st_w[h] = w
        self.st_h[h] = height
        self.st_i[h] = 0
        self.st_col[h] = 0 if h == 0 else HCOLS - w     # keep to the outer edge
        self.st_gap[h] = random.randint(3, 12)

    def _stamp_tile(self, k, c, w, i, height):
        """Tile at column c, row i of a w x height patch."""
        if k == ST_WHEAT or k == ST_PLOUGH:
            if i == 0 or i == height - 1:
                return HEDGE_H
            if c == 0 or c == w - 1:
                return HEDGE_V
            return WHEAT if k == ST_WHEAT else PLOUGH
        r = (c * 5 + i * 7 + self.row_n // 2) % 11
        if k == ST_FARM:
            if i == 1 and c == 1:
                return BARN
            if i == 2 and c != 1:
                return HOUSE if c == 0 else PLOUGH
            return TREE if r == 3 else GRASS
        if k == ST_TREES:
            return TREE if r < 5 else GRASS
        if k == ST_VILLAGE:
            if i == height // 2:
                return ROAD if c == 1 else CHURCH if c == 2 else HOUSE
            if c == 1:
                return ROAD
            return HOUSE if r < 4 else BARN if r == 4 else TREE if r == 5 else GRASS
        if k == ST_WOOD:
            if i == 0 or i == height - 1 or c == 0 or c == w - 1:
                return TREE if r < 8 else GRASS
            return WOOD
        if k == ST_TRENCH:
            return WIRE if i == 0 else TRENCH if i == 1 else SAND
        return CRATER if r < 3 else CRATER2 if r < 6 else MUD

    def _make_row(self, h):
        """Fill new_row with the next row of half h."""
        row = self.new_row
        section = self.section
        base = MUD if section == FRONT else GRASS
        for c in range(HCOLS):
            row[c] = base
        i = self.st_i[h]
        if i < self.st_h[h]:
            k = self.st_kind[h]
            w = self.st_w[h]
            col = self.st_col[h]
            # a patch left over from the last section keeps its own ground
            for c in range(w):
                row[col + c] = self._stamp_tile(k, c, w, i, self.st_h[h])
            self.st_i[h] = i + 1
        elif self.st_gap[h]:
            self.st_gap[h] -= 1
        else:
            self._new_stamp(h)
        if self.line and h == self.line_half:
            c = LINE_COL[h]
            if self.line == 1:
                if self.sec_left % 17 == 8:
                    row[c] = row[c - 1 if h else c + 1] = BRIDGE
                else:
                    a = c if h == 0 else c - 1
                    row[a] = BANK_L
                    row[a + 1] = BANK_R
            else:
                row[c] = ROAD if self.line == 2 else RAIL
        # a few small things in the open middle
        if random.random() < 0.025:
            c = random.randint(7, 9) if h == 0 else random.randint(0, 2)
            if row[c] == base:
                row[c] = CRATER2 if base == MUD else TUFT if random.random() < 0.6 else TREE

    def _put_row(self, h, r):
        """Write new_row into row r of half h and note which columns are plain."""
        cells = self.cells
        run = self.run
        first = h * HCOLS
        base = h * HCOLS * ROWS + r * HCOLS
        for c in range(HCOLS):
            tile = self.new_row[c]
            i = base + c
            col = first + c
            if cells[i] != tile:
                cells[i] = tile
                self.strips[col][r] = tile
            if tile > MUD:
                run[col] = 0
            elif run[col] and cells[i + HCOLS] == tile:
                if run[col] < ROWS:
                    run[col] += 1
            else:
                run[col] = 1
            self.moving[col] = run[col] < ROWS

    def _shift(self, h):
        """Move every row of half h down one and build a new top row."""
        cells = self.cells
        strips = self.strips
        start = h * HCOLS * ROWS
        first = h * HCOLS
        i = start + HCOLS * ROWS - 1
        stop = start + HCOLS
        while i >= stop:
            v = cells[i - HCOLS]
            if cells[i] != v:
                cells[i] = v
                n = i - start
                strips[first + n % HCOLS][n // HCOLS] = v
            i -= 1
        self._make_row(h)
        self._put_row(h, 0)
        self._count_row()

    def _scroll(self, dt):
        """Move one half down. Returns which half moved, or -1."""
        self.scroll_t += dt
        if self.scroll_t < 0.045:
            return -1
        self.scroll_t = 0.0
        h = self.turn
        self.turn = 1 - h
        off = self.off[h] + SCROLL
        if off >= CW:
            off -= CW
            self._shift(h)
        self.off[h] = off
        y = TOP - CW + off
        for c in range(h * HCOLS, h * HCOLS + HCOLS):
            if self.moving[c]:
                self.strips[c].y = y
        return h
