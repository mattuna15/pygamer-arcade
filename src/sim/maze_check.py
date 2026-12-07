import sys
sys.path.insert(0, sys.argv[1])
HALVES = __import__(sys.argv[2]).MAZES
def full(h):
    return [r + r[-2::-1] for r in h]
for n, h in enumerate(HALVES):
    rows = full(h)
    print("maze", n, len(rows), set(len(r) for r in rows))
    for r in rows: print(r.replace(' ', '_'))
    R, C = len(rows), len(rows[0])
    start = [(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == 'P']
    print("start", start)
    free = lambda c, r: 0 <= r < R and rows[r][c % C] not in '#-'
    seen = {start[0]}; q = [start[0]]
    while q:
        c, r = q.pop()
        for dx, dy in ((0,-1),(-1,0),(0,1),(1,0)):
            nc, nr = (c+dx) % C, r+dy
            if free(nc, nr) and (nc, nr) not in seen:
                seen.add((nc, nr)); q.append((nc, nr))
    bad = [(x,y) for y,r in enumerate(rows) for x,ch in enumerate(r) if ch in '.oPG ' and (x,y) not in seen and ch != 'G']
    print("unreachable", bad)
    dead = []
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in '.oP' :
                n_ = sum(free((x+dx)%C, y+dy) for dx,dy in ((0,-1),(-1,0),(0,1),(1,0)))
                if n_ < 2: dead.append((x,y))
    print("deadends", dead)
    print("dots", sum(r.count('.') for r in rows), "pellets", sum(r.count('o') for r in rows))
