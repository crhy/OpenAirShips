import bpy, json, math
from mathutils import Vector, Matrix, kdtree
from collections import defaultdict

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
CX, CY = 0.923723, 0.925320
hull = bpy.data.objects['Airship - Complete Exterior']
me = hull.data
world = [hull.matrix_world @ v.co for v in me.vertices]
kd = kdtree.KDTree(len(world))
for i, p in enumerate(world):
    kd.insert(p, i)
kd.balance()

rot = Matrix.Rotation(math.radians(45.0), 4, 'Z')
piv = Vector((CX, CY, 0.0))

# which vertices sit on the outer envelope? compare radius to the spheroid fit
# (oblate: r_max ~ 37.9 at z ~ 0 ; we flag a vert as "skin" if nothing lies
#  further out along its own bearing at its own height, tested by ray-free
#  bucket maxima)
buck = defaultdict(float)
for p in world:
    r = math.hypot(p.x - CX, p.y - CY)
    key = (round(p.z, 1), round(math.degrees(math.atan2(p.y - CY, p.x - CX)) % 360 / 2))
    if r > buck[key]:
        buck[key] = r

bad = []
zr = defaultdict(lambda: [0, 0, 0.0])      # (z bucket) -> [count, bad count, max dev]
worst = []
step = 7
for i in range(0, len(world), step):
    p = world[i]
    q = rot @ (p - piv) + piv
    _, _, d = kd.find(q)
    r = math.hypot(p.x - CX, p.y - CY)
    zb = round(p.z)
    e = zr[zb]
    e[0] += 1
    if d > 0.001:
        e[1] += 1
        e[2] = max(e[2], d)
        key = (round(p.z, 1), round(math.degrees(math.atan2(p.y - CY, p.x - CX)) % 360 / 2))
        skin = r >= buck[key] - 0.05
        bad.append((d, round(p.z, 2), round(r, 2),
                    round(math.degrees(math.atan2(p.y - CY, p.x - CX)) % 360, 1), skin))

bad.sort(reverse=True)
skin_bad = sum(1 for b in bad if b[4])
OUT = {
    'sampled': len(world) // step,
    'deviating_over_1mm': len(bad),
    'of_which_on_outer_skin': skin_bad,
    'worst_20': [{'dev_mm': round(b[0] * 1000, 1), 'z': b[1], 'r': b[2], 'deg': b[3], 'skin': b[4]}
                 for b in bad[:20]],
    'by_height': {str(k): {'sampled': v[0], 'deviating': v[1], 'max_mm': round(v[2] * 1000, 1)}
                  for k, v in sorted(zr.items()) if v[1]},
}

# smoothness of the outer skin only: sharp edges between two outward faces
sharp_skin = []
mw = hull.matrix_world
for p in me.polygons:
    pass
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
cnt = 0
for e in bm.edges:
    if len(e.link_faces) != 2:
        continue
    a = e.link_faces[0].normal.angle(e.link_faces[1].normal)
    if a <= math.radians(15.0):
        continue
    mid = mw @ ((e.verts[0].co + e.verts[1].co) / 2)
    r = math.hypot(mid.x - CX, mid.y - CY)
    key = (round(mid.z, 1), round(math.degrees(math.atan2(mid.y - CY, mid.x - CX)) % 360 / 2))
    if r >= buck[key] - 0.05:
        cnt += 1
        if len(sharp_skin) < 15:
            sharp_skin.append({'deg': round(math.degrees(a), 1), 'z': round(mid.z, 2), 'r': round(r, 2)})
bm.free()
OUT['sharp_skin_edges_over_15deg'] = cnt
OUT['sharp_skin_samples'] = sharp_skin

with open(ROOT + 'recovery_review/hull_asym_where.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print('WHERE OK')
