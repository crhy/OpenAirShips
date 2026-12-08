"""Main slab inspector + propulsion duct footprints.
For every (ang step1deg, r 0.5..43 step0.5): cast DOWN from -12.19 (d=0.15) and
UP from -12.30 (d=0.15) around the main slab (top -12.209, bottom -12.229).
Outputs:
- slab object bbox + z-range + verts
- the 7 propulsion duct objects' bbox centers (plan polar r,ang)
- per-cell classification: SLAB/exposed, COVERED(furniture above), HOLE, BELOW
- per-angle missing-r ranges (holes) and exposed-r ranges
"""
import bpy, json, math, collections, mathutils

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

def polar(x, y):
    dx, dy = x - CX, y - CY
    r = math.hypot(dx, dy)
    a = math.degrees(math.atan2(dy, dx)) % 360
    return r, a

# --- slab object ---
slab = bpy.data.objects.get('Main Floor - Marble Deck')
info = None
if slab:
    verts = slab.data.vertices
bb = [slab.matrix_world @ mathutils.Vector(c) for c in slab.bound_box]
xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
vzs = [slab.matrix_world @ v.co for v in verts]
info = {
    'bbox': {'x': [min(xs), max(xs)], 'y': [min(ys), max(ys)], 'z': [min(zs), max(zs)]},
    'vert_z': [min(v.z for v in vzs), max(v.z for v in vzs)],
    'nverts': len(verts),
    'nfaces': len(slab.data.polygons),
}
print('SLAB', json.dumps(info))

# plan extents (vertex level)
pol = [polar(v.x, v.y) for v in vzs]
rmax = max(p[0] for p in pol)
rmin = min(p[0] for p in pol)
print('SLAB plan r: %.2f .. %.2f' % (rmin, rmax))

# --- propulsion duct objects ---
du = [o for o in bpy.data.objects if 'Propulsion Duct' in o.name or 'Duct' in o.name]
for o in sorted(du, key=lambda o: o.name):
    om = o.matrix_world
    obb = [om @ mathutils.Vector(c) for c in o.bound_box]
    cx = sum(v.x for v in obb) / 8; cy = sum(v.y for v in obb) / 8
    cz = sum(v.z for v in obb) / 8
    r, a = polar(cx, cy)
    print('DUCT %s r=%.2f ang=%.1f' % (o.name, r, a))

# --- grid scan ---
def ray(o, d, dist):
    res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, o, d, distance=dist)
    return (loc, ob) if res else None


grid = collections.defaultdict(dict)
DOW = mathutils.Vector((0, 0, -1)); UP = mathutils.Vector((0, 0, 1))
RADII = [0.5 * i for i in range(1, 87)]   # 0.5 .. 43.0
for ang in range(0, 360, 1):
    rad = math.radians(ang)
    for r in RADII:
        x = CX + r * math.cos(rad); y = CY + r * math.sin(rad)
        dn = ray((x, y, -12.19), DOW, 0.15)
        up = ray((x, y, -12.30), UP, 0.15)
        rec = {'down': (round(dn[0].z, 3), dn[1].name) if dn else None,
               'up': (round(up[0].z, 3), up[1].name) if up else None}
        if rec['up'] and -12.249 <= rec['up'][0] <= -12.205:
            cls = 'SLAB'
        elif rec['down'] and rec['down'][0] > -12.195:
            cls = 'COVERED'
        else:
            cls = 'HOLE'
        rec['cls'] = cls
        grid[ang][r] = cls

# summarize
per_angle_slab = collections.defaultdict(list)
for ang, row in grid.items():
    for r, cls in row.items():
        if cls == 'SLAB':
            per_angle_slab[ang].append(r)

print('\nPer-angle SLAB spans (r):')
for ang in sorted(per_angle_slab):
    rs = sorted(set(per_angle_slab[ang]))
    rng = []
    for r in rs:
        if rng and r - rng[-1][1] <= 0.51:
            rng[-1][1] = r
        else:
            rng.append([r, r])
    line = '  '.join('[%.1f-%.1f]' % t for t in rng)
    print('%3d  %s' % (ang, line))

holes = []
for ang, row in grid.items():
    h = [r for r, c in row.items() if c == 'HOLE' and r >= 7.5]
    if h:
        rng = []
        for r in sorted(h):
            if rng and r - rng[-1][1] <= 0.51:
                rng[-1][1] = r
            else:
                rng.append([r, r])
        holes.append((ang, rng))
print('\nHOLDINGS: %d angles have holes at r>=7.5' % len(holes))
# density of holes in annuli
ann = collections.Counter()
for ang, rng in holes:
    for lo2, hi in rng:
        for i in range(int(lo2 * 2), int(hi * 2) + 1):
            ann[i // 2] += 1
for a0 in range(8, 44):
    if ann[a0]:
        print('  r~%d: %d angle-cells hole' % (a0, ann[a0]))

out = {'%d|%.1f' % (a, r): c for a, row in grid.items() for r, c in row.items()}
with open(ROOT + '/recovery_review/slab_scan.json', 'w') as f:
    json.dump(out, f)
print('SLAB SCAN DONE')
