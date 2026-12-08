"""Exact floor-coverage map per angle, both decks. ASCII grid + JSON."""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

DECKS = {
    'main': -12.209,
    'lower': -15.3734,
}
RMIN, RMAX, RSTEPS = 1.0, 30.0, 30   # r = 1.0 .. 30.0 step 1.0
ANGS = list(range(0, 360, 5))
COLS = ['%.0f' % (RMIN + i) for i in range(RSTEPS)]

report = {}
for tag, z_floor in DECKS.items():
    grid = []
    cells = {}   # (ang, r) -> dict
    for ang in ANGS:
        rad = math.radians(ang)
        row = []
        for i, r in enumerate([RMIN + i for i in range(RSTEPS)]):
            x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(
                dg, (x, y, z_floor - 0.06), (0, 0, 1), distance=0.40)
            if res and (loc.z - z_floor) <= 0.10 and (loc.z - z_floor) >= -0.02:
                row.append('#')
                cells[(ang, r)] = {'z': round(loc.z, 3), 'obj': ob.name}
            else:
                row.append('.')
                if res:
                    cells[(ang, r)] = {'z': round(loc.z, 3), 'obj': ob.name, 'note': 'higher-object'}
                else:
                    cells[(ang, r)] = {'z': None, 'obj': None, 'note': 'void'}
        grid.append(''.join(row))
    report[tag] = {'z_floor': z_floor, 'grid': grid, 'cells': {
        '%d|%g' % (k[0], k[1]): v for k, v in cells.items()}}
    covered = sum(row.count('#') for row in grid)
    total = len(ANGS) * RSTEPS
    print('\n=== %s  floor=%.3f  coverage %.1f%%  (r 1..30, cols left=inner)' % (tag, z_floor, 100.0 * covered / total))
    print('   r: 1 2 3 4 5 6 7 8 9 . . . . . . . . . 2 2 2 2 2 2 2 2 2 2 3 3')
    print('        4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9   6 7 8 9 0 1 2 3 4 5 0')
    for i, ang in enumerate(ANGS):
        print('%3d  %s' % (ang, grid[i]))

with open(ROOT + '/recovery_review/floor_map.json', 'w') as f:
    json.dump(report, f)
print('FLOOR MAP DONE')
