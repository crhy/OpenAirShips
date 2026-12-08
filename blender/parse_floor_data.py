"""Parse floor_map.json (main) + lower_deck_map.json (lower) into precise
per-angle slab extents and hole lists. Main deck band = [-12.5,-12.15],
lower deck slab = first hit in [-15.55,-15.28]; also record everything below
the main slab per cell (pipe tops, cavity hits)."""
import json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'

CX, CY = 0.923723, 0.925320
Z_MAIN = -12.209
Z_LOWER = -15.3734

# ---- main deck: floor_map.json ----
with open(ROOT + '/recovery_review/floor_map.json') as f:
    fm = json.load(f)
main = fm['main']
grid = main['grid']          # list of 72 angle-strings? check layout
print('main keys:', [k for k in main.keys()])
print('n grid rows:', len(grid), 'row0 len:', len(grid[0]))

# grid[ang][r]? figure out from how it was written: 72 angles, radii step1 r1..30
# assume grid[a][idx] char for r=1+idx, chars: '.' void? 'f' floor? 'o' above? inspect distinct chars
chars = {}
for row in grid:
    for c in row:
        chars[c] = chars.get(c, 0) + 1
print('main grid char counts:', chars)

# ---- lower deck ----
with open(ROOT + '/recovery_review/lower_deck_map.json') as f:
    ld = json.load(f)
# keys "ang|r_idx", values r(100.0), ceil/slab/hull [z,obj]
import collections
slab_present = collections.defaultdict(list)   # ang -> [r's]
slab_z = collections.defaultdict(collections.Counter)
pipe = []       # (ang, r, z, obj) first hit below main slab that is < -12.9 and > -15.2
deep = []       # hits below -15.55 (hull) with slab absent
for key, v in ld.items():
    a, i = key.split('|')
    a = int(a)
    r = v['r']
    if v['slab']:
        slab_present[a].append(r)
        slab_z[a][round(v['slab'][0], 3)] += 1
    if v['ceil']:
        cz, co = v['ceil']
        if -14.8 < cz < -12.9:
            pipe.append((a, r, cz, co))

print('\nLOWER DECK SLAB PRESENCE PER ANGLE (r ranges):')
for a in sorted(slab_present):
    rs = sorted(set(slab_present[a]))
    # compress to ranges
    rng = []
    for r in rs:
        if rng and r - rng[-1][1] <= 0.51:
            rng[-1][1] = r
        else:
            rng.append([r, r])
    line = '  '.join('[%.1f-%.1f]' % t for t in rng)
    print('%3d  %s' % (a, line))

# holes: angles with slab missing in 8.5..24 range
print('\nLOWER DECK HOLES (no slab, r 8.5..24.5), by angle:')
import itertools
for a in sorted(set(int(k) for k in ld)):
    missing = [v['r'] for k, v in ld.items() if int(k.split('|')[0]) == a and not v['slab'] and 8.5 <= v['r'] <= 24.5]
    if missing:
        rng = []
        for r in sorted(missing):
            if rng and r - rng[-1][1] <= 0.51:
                rng[-1][1] = r
            else:
                rng.append([r, r])
        print('%3d  %s' % (a, '  '.join('[%.1f-%.1f]' % t for t in rng)))

# slab z histogram (unique values)
zs = collections.Counter()
for m in slab_z.values():
    for z, c in m.items():
        zs[z] += c
print('\nLOWER SLAB TOP z values (count of angle-cells):')
for z, c in sorted(zs.items()):
    print('  %.3f  %d' % (z, c))
