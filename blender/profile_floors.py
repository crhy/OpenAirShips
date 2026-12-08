"""Radial floor profile for both decks.

For each sample (ang, r) cast UP from below the finished floor. A surface in
[z_floor, z_floor + 0.30] counts as floor. Record its z and object so we can
map exact extents, bore openings and stairs.
"""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

DECKS = {
    'main': (-12.209, 1.0, 30.0),
    'lower': (-15.3734, 1.0, 30.0),
}
report = {}
for tag, (z_floor, rmin, rmax) in DECKS.items():
    rows = []
    for ang in range(0, 360, 5):
        rad = math.radians(ang)
        run = []          # (r_start, r_end, z, obj) floor runs
        cur = None
        r = rmin
        while r <= rmax + 1e-6:
            x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, (x, y, z_floor - 0.06), (0, 0, 1), distance=0.36)
            hit = res and (loc.z - z_floor) <= 0.30 and (loc.z - z_floor) >= -0.02
            if hit:
                if cur is None:
                    cur = [r, r, loc.z, ob.name]
                else:
                    cur[1] = r
                    if abs(loc.z - cur[2]) > 0.05:      # stepped surface -> new run
                        run.append(tuple(cur)); cur = [r, r, loc.z, ob.name]
            else:
                if cur is not None:
                    run.append(tuple(cur)); cur = None
            r += 0.5
        if cur is not None:
            run.append(tuple(cur))
        rows.append({'ang': ang, 'runs': run})
    report[tag] = rows
    # summarize: for each radius band, how many angles are covered
    from collections import Counter
    cov = Counter()
    for row in rows:
        for r in [rmin + i * 0.5 for i in range(int(round((rmax - rmin) / 0.5)) + 1)]:
            in_run = any(a <= r <= b for a, b, z, o in row['runs'])
            if in_run:
                cov[round(r, 1)] += 1
    total_ang = len(rows)
    print('%s  (coverage per r-band: angles/72)' % tag)
    for rb in sorted(cov):
        print('   r=%5.1f  %2d/72' % (rb, cov[rb]))

with open(ROOT + '/recovery_review/floor_profile.json', 'w') as f:
    json.dump(report, f)
print('PROFILE DONE')
