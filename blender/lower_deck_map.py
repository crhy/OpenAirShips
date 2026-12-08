"""Precise lower-deck map: for each (ang step 2deg, r 8..30 step 0.5) cast down
from z=-12.28 (just under the main-floor slab) to z=-16.5 and record every hit.
Derive per cell: ceiling (first hit), floor_slab (hit in [-15.50,-15.30]),
hull_bottom (last hit). Writes JSON + compact ASCII."""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

ANGLES = list(range(0, 360, 2))
RADII = [8.0 + 0.5 * i for i in range(45)]   # 8.0 .. 30.0
Z_TOP = -12.28
Z_BOT = -16.5

grid = {}            # (ang, idx) -> dict
ASCII_COLS = 45
ascii_rows = []
for ang in ANGLES:
    rad = math.radians(ang)
    row = []
    for ri, r in enumerate(RADII):
        x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
        hits = []
        origin = (x, y, Z_TOP)
        guard = 0
        while guard < 8:
            guard += 1
            res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, origin, (0, 0, -1), distance=3.5)
            if not res or loc.z < Z_BOT:
                break
            hits.append((loc.z, ob.name))
            origin = (loc.x, loc.y, loc.z - 0.004)
        ceil = hits[0] if hits else None
        slab = next((h for h in hits if -15.50 <= h[0] <= -15.30), None)
        hullb = hits[-1] if hits else None
        grid[(ang, ri)] = {
            'r': r,
            'ceil': [ceil[0], ceil[1]] if ceil else None,
            'slab': [slab[0], slab[1]] if slab else None,
            'hull': [hullb[0], hullb[1]] if hullb else None,
        }
        # ascii: '#' slab present, 'c' ceiling< -13.0 (pipe rise), '.' no slab & no pipe rise, 'x' no hit
        if slab:
            row.append('#')
        elif ceil and ceil[0] < -13.0:
            row.append('c')
        elif ceil:
            row.append('.')
        else:
            row.append('x')
    ascii_rows.append(''.join(row))

print('r:', ' '.join('%4.1f' % r for r in RADII))
for i, ang in enumerate(ANGLES):
    print('%3d  %s' % (ang, ascii_rows[i]))

# coverage stats
slab_cells = sum(1 for v in grid.values() if v['slab'])
pipe_cells = sum(1 for v in grid.values() if not v['slab'] and v['ceil'] and v['ceil'][0] < -13.0)
total = len(grid)
print('\nlower-deck floor slab present: %d/%d (%.1f%%)' % (slab_cells, total, 100.0 * slab_cells / total))
print('pipe-rise (no slab, ceiling<-13.0): %d (%.1f%%)' % (pipe_cells, 100.0 * pipe_cells / total))

with open(ROOT + '/recovery_review/lower_deck_map.json', 'w') as f:
    json.dump({'%d|%d' % k: v for k, v in grid.items()}, f)
print('LOWER DECK MAP DONE')
