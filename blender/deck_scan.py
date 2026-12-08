"""Deck scan pass: dump slab meshes + hull/ceiling ray data. CPU-side only.
Outputs:
- recovery_review/main_slab_mesh.json   (verts world)
- recovery_review/<lower_slab>_mesh.json (verts world)
- recovery_review/deck_scan.json  (hull scans, ceiling scan, duct sizes, inventory)
"""
import bpy, json, math, mathutils, collections

ROOT = '/media/rhy/data/OpenAirShipsBlender'
RR = ROOT + '/recovery_review'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

def polar(x, y):
    dx, dy = x - CX, y - CY
    return math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360

def dump_verts(obj, path):
    vs = [list(map(float, (obj.matrix_world @ v.co))) for v in obj.data.vertices]
    with open(path, 'w') as f:
        json.dump(vs, f)
    return len(vs)

# --- main slab mesh dump ---
slab = bpy.data.objects['Main Floor - Marble Deck']
n1 = dump_verts(slab, RR + '/main_slab_mesh.json')
print('MAIN SLAB verts dumped:', n1)

# --- lower slab: find object name from lower_deck_map.json ---
with open(RR + '/lower_deck_map.json') as f:
    ld = json.load(f)
names = collections.Counter()
for v in ld.values():
    if v.get('slab'):
        names[v['slab'][1]] += 1
print('LOWER SLAB object names:', names.most_common())
low_objs = [n for n, _ in names.items() if not n.startswith('Airship -')]
for n in sorted(low_objs):
    o = bpy.data.objects.get(n)
    if not o:
        continue
    safe = n.replace(' ', '_').replace('-', '_')
    n2 = dump_verts(o, '%s/%s_mesh.json' % (RR, safe))
    print('LOWER SLAB verts dumped:', n2, n)

# --- helpers ---
V = mathutils.Vector
def ray(o, d, dist):
    res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, o, V(d), distance=dist)
    return (loc, ob) if res else None

# --- duct bboxes (full extent) ---
ducts = {}
for o in bpy.data.objects:
    if 'Propulsion Duct' in o.name:
        bb = [o.matrix_world @ V(c) for c in o.bound_box]
        mn = [min(v[i] for v in bb) for i in range(3)]
        mx = [max(v[i] for v in bb) for i in range(3)]
        cx = (mn[0] + mx[0]) / 2; cy = (mn[1] + mx[1]) / 2
        r, a = polar(cx, cy)
        ducts[o.name] = {'bbox': [mn, mx], 'plan_r': round(r, 3), 'plan_ang': round(a, 3),
                         'size': [round(mx[i] - mn[i], 3) for i in range(3)]}
        print('DUCT', o.name, 'size', ducts[o.name]['size'], 'r=%.2f ang=%.1f' % (r, a))

# --- hull scan: z = main floor level & lower floor level ---
def hull_scan(z_top, n_hits=7):
    out = {}
    for ang in range(0, 360, 1):
        rad = math.radians(ang)
        dx, dy = math.cos(rad), math.sin(rad)
        ox, oy = CX + 0.005 * dx, CY + 0.005 * dy
        hits = []
        for _ in range(n_hits):
            h = ray((ox, oy, z_top + 0.02), (dx, dy, 0), 65.0)
            if not h:
                break
            loc, ob = h
            r = polar(loc.x, loc.y)[0]
            hits.append([round(r, 3), round(loc.z, 3), ob.name])
            ox, oy = loc.x + 0.03 * dx, loc.y + 0.03 * dy
            if r > 60:
                break
        out[str(ang)] = hits
    return out

hull_main = hull_scan(-12.209)
print('HULL MAIN scan cells:', len(hull_main))
hull_low = hull_scan(-15.3734)
print('HULL LOW scan cells:', len(hull_low))

# --- ceiling above outer annulus: cast down at r 28..50, z from -8.0 ---
ceil = {}
for ang in range(0, 360, 3):
    rad = math.radians(ang)
    dx, dy = math.cos(rad), math.sin(rad)
    for ri in range(280, 501, 5):      # r = 28.0 .. 50.0 step 0.5
        r = ri / 2
        x, y = CX + r * dx, CY + r * dy
        h = ray((x, y, -8.0), (0, 0, -1), 4.5)   # down to -12.5
        if h:
            loc, ob = h
            ceil['%d|%d' % (ang, ri)] = [round(loc.z, 3), ob.name]
        else:
            ceil['%d|%d' % (ang, ri)] = None
print('CEILING scan cells:', len(ceil))

# --- object inventory at the two floor levels ---
def plan_r_size(bb):
    vs = [bb.matrix_world @ V(c) for c in bb.bound_box]
    rs = [polar(v.x, v.y)[0] for v in vs]
    return min(rs), max(rs)

inv_main, inv_low = [], []
for o in bpy.data.objects:
    if o.type not in ('MESH', 'CURVE', 'LIGHT'):
        continue
    try:
        bb = o.bound_box
    except Exception:
        continue
    vs = [o.matrix_world @ V(c) for c in bb]
    zmin = min(v.z for v in vs); zmax = max(v.z for v in vs)
    rmin, rmax = plan_r_size(o)
    if -12.6 <= zmin < zmax and -12.4 <= zmax <= -11.9:
        cx = sum(v.x for v in vs) / 8; cy = sum(v.y for v in vs) / 8
        r, a = polar(cx, cy)
        inv_main.append([o.name, round(rmin, 2), round(rmax, 2), round(zmin, 3), round(zmax, 3), round(a, 1)])
    if -15.7 <= zmin < zmax and -15.55 <= zmax <= -15.1:
        cx = sum(v.x for v in vs) / 8; cy = sum(v.y for v in vs) / 8
        r, a = polar(cx, cy)
        inv_low.append([o.name, round(rmin, 2), round(rmax, 2), round(zmin, 3), round(zmax, 3), round(a, 1)])
print('INVENTORY main level:', len(inv_main), 'lower level:', len(inv_low))

out = {'hull_main': hull_main, 'hull_low': hull_low, 'ceiling': ceil,
       'ducts': ducts, 'inv_main': inv_main, 'inv_low': inv_low}
with open(RR + '/deck_scan.json', 'w') as f:
    json.dump(out, f)
print('DECK SCAN DONE')
for row in inv_main:
    print('  M', row)
for row in inv_low:
    print('  L', row)
