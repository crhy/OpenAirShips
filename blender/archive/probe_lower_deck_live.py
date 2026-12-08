import bpy, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
CX, CY = 0.923723, 0.925320
OUT = {}

def polar(p):
    return math.hypot(p.x - CX, p.y - CY), math.degrees(math.atan2(p.y - CY, p.x - CX)) % 360.0

# --- 1. every object with geometry inside the lower deck band -----------------
band = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.vertices:
        continue
    zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
    if min(zs) > -12.2 or max(zs) < -15.6:
        continue
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    rs = [polar(p)[0] for p in pts]
    band.append({'name': o.name, 'verts': len(pts),
                 'z': [round(min(p.z for p in pts), 3), round(max(p.z for p in pts), 3)],
                 'r': [round(min(rs), 3), round(max(rs), 3)],
                 'mats': [m.name for m in o.data.materials if m]})
OUT['objects_in_band'] = sorted(band, key=lambda d: d['name'])

# --- 2. hull inner radius profile, sampled at bay centre and partition line ---
hull = bpy.data.objects['Airship - Complete Exterior']
coords = [hull.matrix_world @ v.co for v in hull.data.vertices]
bvh = BVHTree.FromPolygons(coords, [list(p.vertices) for p in hull.data.polygons])
prof = {}
for label, bearing in [('bay_centre_157.37', 157.3742), ('partition_179.87', 179.8742)]:
    a = math.radians(bearing)
    d = Vector((math.cos(a), math.sin(a), 0.0))
    rows = []
    for j in range(31):
        z = -15.39 + (3.05 * j / 30)
        hit = bvh.ray_cast(Vector((CX, CY, z)) + d * 12.0, d, 30.0)
        rows.append([round(z, 3), None if hit[0] is None else round(12.0 + hit[3], 3)])
    prof[label] = rows
OUT['hull_inner_profile'] = prof

# --- 3. the circular wall and one window, in detail ---------------------------
w = bpy.data.objects['Lower Deck - Circular Interior Wall']
OUT['wall'] = {k: w.get(k) for k in w.keys() if not k.startswith('_')}
OUT['wall']['z'] = [round(min(v.co.z for v in w.data.vertices), 4),
                    round(max(v.co.z for v in w.data.vertices), 4)]

wins = {}
for k in range(1, 9):
    o = bpy.data.objects[f'Lower Deck Glass Window {k:02d}']
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    pol = [polar(p) for p in pts]
    ref = pol[0][1]
    unw = [ref + math.degrees(math.atan2(math.sin(math.radians(b - ref)),
                                         math.cos(math.radians(b - ref)))) for _, b in pol]
    wins[o.name] = {'z': [round(min(p.z for p in pts), 3), round(max(p.z for p in pts), 3)],
                    'r': [round(min(r for r, _ in pol), 3), round(max(r for r, _ in pol), 3)],
                    'deg': [round(min(unw) % 360, 2), round(max(unw) % 360, 2)],
                    'span_deg': round(max(unw) - min(unw), 2),
                    'mats': [m.name for m in o.data.materials if m]}
OUT['windows'] = wins

# --- 4. what the lower deck floor actually is --------------------------------
floors = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.vertices:
        continue
    mw = o.matrix_world
    for p in o.data.polygons:
        pts = [mw @ o.data.vertices[i].co for i in p.vertices]
        z = sum(v.z for v in pts) / len(pts)
        if -15.6 < z < -15.2 and max(v.z for v in pts) - min(v.z for v in pts) < 1e-4:
            key = (o.name, round(z, 4))
            e = floors.setdefault(key, [0, 0.0, 1e9, 0.0, p.normal.z > 0])
            e[0] += 1
            e[1] += p.area
            rs = [polar(v)[0] for v in pts]
            e[2] = min(e[2], min(rs)); e[3] = max(e[3], max(rs))
OUT['floor_slabs'] = [{'obj': k[0], 'z': k[1], 'faces': v[0], 'area': round(v[1], 1),
                       'r': [round(v[2], 2), round(v[3], 2)], 'up': v[4]}
                      for k, v in sorted(floors.items(), key=lambda kv: -kv[1][1])[:12]]

with open(ROOT + 'recovery_review/lower_deck_probe.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print('PROBE OK')
