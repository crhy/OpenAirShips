import bpy, bmesh, json, math, time
from mathutils import Vector, Matrix, kdtree

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
OUT = {}
t0 = time.time()

# --- what is PieSlice224 and every other big stray object? --------------------
strays = []
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    n = len(o.data.vertices)
    if n < 1000:
        continue
    strays.append({
        'name': o.name, 'verts': n, 'polys': len(o.data.polygons),
        'visible': o.visible_get(), 'hide_viewport': o.hide_viewport,
        'hide_render': o.hide_render,
        'collections': [c.name for c in o.users_collection],
        'parent': o.parent.name if o.parent else None,
        'loc': [round(v, 3) for v in o.location],
        'scale': [round(v, 4) for v in o.scale],
        'modifiers': [(m.type, getattr(getattr(m, 'object', None), 'name', None)) for m in o.modifiers],
        'mats': [m.name for m in o.data.materials if m],
    })
OUT['big_objects'] = sorted(strays, key=lambda d: -d['verts'])[:20]

# --- topology health of the hull ---------------------------------------------
hull = bpy.data.objects['Airship - Complete Exterior']
me = hull.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()

nonman_e = sum(1 for e in bm.edges if not e.is_manifold)
boundary_e = sum(1 for e in bm.edges if e.is_boundary)
wire_e = sum(1 for e in bm.edges if len(e.link_faces) == 0)
loose_v = sum(1 for v in bm.verts if len(v.link_edges) == 0)
tiny_f = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
tris = sum(1 for f in bm.faces if len(f.verts) == 3)

# doubles, at 1 mm in world terms (object scale applied)
sc = max(abs(v) for v in hull.scale)
tol = 0.001 / sc
kd = kdtree.KDTree(len(bm.verts))
for v in bm.verts:
    kd.insert(v.co, v.index)
kd.balance()
dup = 0
seen = set()
for v in bm.verts:
    if v.index in seen:
        continue
    grp = [i for _, i, d in kd.find_range(v.co, tol)]
    if len(grp) > 1:
        dup += len(grp) - 1
        seen.update(grp)

# shading discontinuity: sharp angles between neighbouring faces on smooth edges
sharp = 0
creases = []
for e in bm.edges:
    if len(e.link_faces) == 2:
        a = e.link_faces[0].normal.angle(e.link_faces[1].normal)
        if a > math.radians(20.0):
            sharp += 1
            if len(creases) < 12:
                mid = (e.verts[0].co + e.verts[1].co) / 2
                w = hull.matrix_world @ mid
                creases.append({'deg': round(math.degrees(a), 1),
                                'z': round(w.z, 2),
                                'r': round(math.hypot(w.x - 0.923723, w.y - 0.925320), 2)})

OUT['hull_topology'] = {
    'verts': len(bm.verts), 'edges': len(bm.edges), 'faces': len(bm.faces),
    'tris': tris, 'ngons': ngons,
    'non_manifold_edges': nonman_e, 'boundary_edges': boundary_e,
    'wire_edges': wire_e, 'loose_verts': loose_v, 'degenerate_faces': tiny_f,
    'duplicate_verts_within_1mm': dup,
    'sharp_edges_over_20deg': sharp, 'sample_creases': creases,
    'object_scale': [round(v, 4) for v in hull.scale],
    'object_loc': [round(v, 4) for v in hull.location],
    'auto_smooth_modifier': [m.name for m in hull.modifiers],
    'shade_smooth_faces': sum(1 for f in me.polygons if f.use_smooth),
}
OUT['timing_topology_s'] = round(time.time() - t0, 1)

# --- eight-fold symmetry -----------------------------------------------------
t1 = time.time()
CX, CY = 0.923723, 0.925320
world = [hull.matrix_world @ v.co for v in me.vertices]
kdw = kdtree.KDTree(len(world))
for i, p in enumerate(world):
    kdw.insert(p, i)
kdw.balance()

sym = {}
step = max(1, len(world) // 40000)           # sample for speed
sample = world[::step]
for k in range(1, 8):
    rot = Matrix.Rotation(math.radians(45.0 * k), 4, 'Z')
    pivot = Vector((CX, CY, 0.0))
    devs = []
    for p in sample:
        q = rot @ (p - pivot) + pivot
        _, _, d = kdw.find(q)
        devs.append(d)
    devs.sort()
    sym[f'{45 * k}deg'] = {
        'samples': len(devs),
        'mean_mm': round(sum(devs) / len(devs) * 1000, 2),
        'median_mm': round(devs[len(devs) // 2] * 1000, 2),
        'p99_mm': round(devs[int(len(devs) * 0.99)] * 1000, 2),
        'max_mm': round(devs[-1] * 1000, 2),
        'over_1mm_pct': round(100.0 * sum(1 for d in devs if d > 0.001) / len(devs), 2),
    }
OUT['eightfold_symmetry'] = sym
OUT['symmetry_sample_step'] = step
OUT['timing_symmetry_s'] = round(time.time() - t1, 1)
bm.free()

with open(ROOT + 'recovery_review/hull_audit.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print('HULL AUDIT OK')
