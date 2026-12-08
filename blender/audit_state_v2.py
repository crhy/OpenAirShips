"""Floor-coverage audit v2.

Cast UPWARD from just below the finished floor, so objects sitting ON the floor
cannot mask it. A hit at |z - floor| < 0.03 = covered. A miss = real void
(sees the deck below / nothing). Also scans inward radii to locate the
thrust-pipe openings in the main deck.
"""
import bpy, json, math

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

FLOOR_MAIN = -12.209    # finished main floor
FLOOR_LOWER = -15.3734  # finished lower deck floor

report = {'floors': {}}

def scan(tag, z_floor, r_min, r_max, r_step=0.5, step_deg=0.75, hits_above=0.5):
    hits = misses = 0
    misses_pts = []      # (ang_deg, r, detail)
    above_pts = []       # hits above floor plane (not voids)
    a = 0.0
    void_regions = []    # contiguous-angle void runs per radius band
    while a <= 360.001:
        rad = math.radians(a)
        for r in [r_min + i * r_step for i in range(int(round((r_max - r_min) / r_step)) + 1)]:
            x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
            res, loc, nrm, idx, ob, mat = scn.ray_cast(
                dg, (x, y, z_floor - 0.12), (0, 0, 1), distance=0.18)
            if res and abs(loc.z - z_floor) < 0.03:
                hits += 1
            else:
                misses += 1
                if res and loc.z > z_floor and loc.z - z_floor < hits_above:
                    above_pts.append((round(a, 2), round(r, 2), ob.name, round(loc.z, 3)))
                else:
                    misses_pts.append((round(a, 2), round(r, 2)))
                    if len(misses_pts) < 5000:
                        pass
        a += step_deg
    return hits, misses, above_pts, misses_pts

for tag, z_floor, r_min, r_max in (
    ('main', FLOOR_MAIN, 1.0, 29.5),
    ('lower', FLOOR_LOWER, 1.0, 17.0),
):
    hits, misses, above, pts = scan(tag, z_floor, r_min, r_max)
    pct = 100.0 * misses / max(1, hits + misses)
    report['floors'][tag] = {
        'hits': hits, 'misses': misses, 'pct': round(pct, 2),
        'above_floor': len(above),
        'miss_sample': pts[:60],
        'above_sample': above[:20],
    }
    print('FLOOR %s hits=%d misses=%d (%.1f%%) above-floor-hits=%d' % (tag, hits, misses, pct, len(above)))
    for p in pts[:30]:
        print('   void  ang=%s r=%s' % (p[0], p[1]))

# thrust-pit map: main deck only, fine grid r 1..8.09, every ray cast downward
# from just above the floor; hit within 0.03 of floor = closed.
pit_void = []   # (ang, r) where ray from above sees NO floor (open holes)
a = 0.0
scn2 = None
Z_UP = FLOOR_MAIN + 0.25  # origin above floor for downward cast
while a <= 360.001:
    rad = math.radians(a)
    for r in [1.0 + i * 0.4 for i in range(int(round((8.09 - 1.0) / 0.4)) + 1)]:
        x, y = CX + r * math.cos(rad), CY + r * math.sin(rad)
        res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, (x, y, Z_UP), (0, 0, -1), distance=0.4)
        if res and abs(loc.z - FLOOR_MAIN) < 0.03:
            continue
        if not res:
            pit_void.append((round(a, 2), round(r, 2), 'no-hit'))
        else:
            # hit something else (pipe wall top etc.)
            if loc.z > FLOOR_MAIN + 0.06:
                pit_void.append((round(a, 2), round(r, 2), ob.name))
    a += 1.0

# cluster pit voids into angular runs at each radius
pit_map = {}
for ang, r, what in pit_void:
    pit_map.setdefault(round(r, 1), []).append((ang, what))
for r in sorted(pit_map):
    angs = sorted(x[0] for x in pit_map[r])
    # find runs
    runs = []
    start = prev = angs[0]
    for v in angs[1:]:
        if v - prev > 5:
            runs.append((start, prev))
            start = v
        prev = v
    runs.append((start, prev))
    report['pits'] = report.get('pits', []) + {'r': r, 'runs': runs, 'n': len(angs)}
    print('PIT r=%.1f  %d void samples  runs=%s' % (r, len(angs), runs))

with open(ROOT + '/recovery_review/scene_audit_v2.json', 'w') as f:
    json.dump(report, f, indent=1)
print('AUDIT V2 DONE')
