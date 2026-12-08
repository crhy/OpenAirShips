"""Per-angle floor runs, both decks, r 1..32 in 0.5 m steps.

Up-cast from z_floor-0.06; floor = hit with 0 <= (z - z_floor) <= 0.40
(zone slabs float up to a few cm above the structural line). Records every
run's start/end/object. ASCII grid at r 1..32 step 2, ang step 5 deg.
"""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

DECKS = {'main': -12.209, 'lower': -15.3734}
RMIN, RSTEP, NR, ANGSTP, ANGSTP_FINE = 1.0, 0.5, 62, 5, 2  # r 1..31.5
report = {}

for tag, z_floor in DECKS.items():
    angs = list(range(0, 360, ANGSTP))
    rows = {}            # ang -> list of (r0, r1, z, obj)
    for ang in angs:
        rad = math.radians(ang)
        runs, cur = [], None
        for i in range(NR):
            r = RMIN + i * RSTEP
            x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(
                dg, (x, y, z_floor - 0.06), (0, 0, 1), distance=0.50)
            hit = res and -0.02 <= (loc.z - z_floor) <= 0.40
            if hit:
                if cur is None:
                    cur = [r, r, loc.z, ob.name]
                else:
                    if abs(loc.z - cur[2]) > 0.25:  # stepped slab
                        runs.append(tuple(cur)); cur = [r, r, loc.z, ob.name]
                    else:
                        cur[1] = r
            else:
                if cur is not None:
                    runs.append(tuple(cur)); cur = None
        if cur is not None:
            runs.append(tuple(cur))
        rows[ang] = runs
    report[tag] = {'z': z_floor, 'runs': {str(a): r for a, r in rows.items()}}

    # ASCII at step-2 radii for readability
    angs_fine = list(range(0, 360, ANGSTP))
    print('\n=== %s floor=%.3f   r: 1 3 5 7 9 .. 29 31   (col %d = r %s)' % (
        tag, z_floor, 0, '1 3 5 7 9 11 13 15 17 19 21 23 25 27 29 31'))
    for ang in angs_fine:
        line = []
        for i in range(NR // 2):
            r = RMIN + (2 * i + 1) * RSTEP
            inrun = any(r0 - 0.01 <= r <= r1 + 0.01 for r0, r1, z, o in rows[ang])
            line.append('#' if inrun else '.')
        print('%3d  %s' % (ang, ''.join(line)))
    # per-angle fully-open central span + fully-open outer span
    print('\nPER-ANGLE FLOOR SPANS  (%s)' % tag)
    for ang in range(0, 360, 15):
        rs = rows[ang]
        if not rs:
            print('  ang %3d: NO FLOOR anywhere' % ang); continue
        r0, r1, z0, o0 = rs[0]; r1n, r1e, z1n, o1n = rs[-1]
        inner_gap = r0 - RMIN
        outer = 31.5 - (r1n if r1n < 30 else None)
        print('  ang %3d: floor r=%.1f..%.1f (%s)  inner-void %.1f  slabs=%d' % (
            ang, r0, rs[-1][1], rs[0][3], inner_gap, len(rs)))

with open(ROOT + '/recovery_review/floor_profile2.json', 'w') as f:
    json.dump(report, f)
print('PROFILE2 DONE')
