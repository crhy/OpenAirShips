"""oas-f001: collidable tread support for both spiral stairs + sun-deck landing, and a
solid Gym - Pool Steps step block.

Run ONCE from CURRENT (the master); re-running from the output would double the pads
(objects are tagged oas_f001_padded and skipped):
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/fix_oas_f001_stair_support.py

What it does:
  1. Resamples both helix lanes (walk_lines.json lane 0, 0.5 m like walk_test.STEP_M) and
     merges a solid tread pad (1.6 radial x 0.7 tangential x 0.25 thick, top 2 cm below the
     lane z) into the staircase mesh that owns each lane point - nearest upward Tread face
     within 0.6 m wins, else the z band (B < -12.28 <= A < -9.06 <= Main Spiral). The deck
     extension points (z 18.03) land on the Main Spirals: that is the sun-deck landing floor.
     Pads use the mesh's existing oak slot and keep its 2 UV layers (box-projected UVs).
   2. Replaces/creates "Gym - Pool Steps" as one closed manifold 5-step block (0.22 m rise,
      0.36 m going, 1.8 x 1.8 m footprint) resting on the finished main floor, centred at
      (16.0, 23.89) — shifted +0.67 m in x from the old actor's spot (15.33, 23.89) so the
      block clears the potted plant "Dressing - Plant | potted_plant_02" at x 14.13..14.86
      (a first run at 15.33 interpenetrated it: new critical in the audit). 2 UV layers,
      Principled-only material.
  3. Probes: lane tread coverage before/after, landing floors, per-object manifold/UV facts,
     bbox-overlap neighbours of the new steps. Writes a JSON report next to the blend.

Saves next to CURRENT as "AirShip - oas-f001 stair support.blend" (never overwrites).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import interior_lib as L

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
OUT_BLEND = ROOT + 'AirShip - oas-f001 stair support.blend'
REPORT = ROOT + 'oas_f001_fix_report.json'
CX, CY = 0.923723, 0.925320
FIN = L.FIN                       # -12.209 finished main floor surface
STEP_M = 0.5                      # pad spacing along the lane (= walk_test.STEP_M)
PAD_R, PAD_T, PAD_H = 0.8, 0.35, 0.125   # pad half extents: radial, tangential, vertical
PAD_SINK = 0.02                   # pad top sits this far below the lane z

HELIX = {
    1: ['Central Staircase - Curved Segment B', 'Central Staircase - Curved Segment A',
        'Central Staircase - Main Spiral'],
    2: ['Central Staircase 02 - Curved Segment B', 'Central Staircase 02 - Curved Segment A',
        'Central Staircase 02 - Main Spiral'],
}
STEPS_NAME = 'Gym - Pool Steps'

def band_of(z):
    if z < -12.28:
        return 0                  # Curved Segment B
    if z < -9.06:
        return 1                  # Curved Segment A
    return 2                      # Main Spiral

def resample(pts, step=STEP_M):
    out = [list(pts[0])]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        Lxy = math.hypot(dx, dy)
        k = max(1, int(Lxy / step + 0.999))
        for j in range(1, k + 1):
            t = j / k
            out.append([a[0] + dx * t, a[1] + dy * t, a[2] + (b[2] - a[2]) * t])
    return out

def box_project_uvs(me, mw):
    """World-scale box-projected UVs (1 UV unit = 1 m) on every face, all UV layers."""
    for poly in me.polygons:
        wn = (mw.to_3x3() @ poly.normal).normalized()
        ax = max(range(3), key=lambda i: abs(wn[i]))
        a1, a2 = [i for i in range(3) if i != ax]
        for li in poly.loop_indices:
            wp = mw @ me.vertices[me.loops[li].vertex_index].co
            for layer in me.uv_layers:
                layer.data[li].uv = (wp[a1], wp[a2])

def mesh_facts(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    bm.free()
    return {'faces': len(me.polygons), 'uv': [u.name for u in me.uv_layers],
            'nonmanifold_edges': nm, 'loose_v': lv, 'loose_e': le,
            'zeroarea': sum(1 for p in me.polygons if p.area < 1e-10),
            'ngon': sum(1 for p in me.polygons if len(p.vertices) > 4)}

report = {}
lanes = json.load(open('/media/rhy/data/OpenAirShipsUE/Scripts/walk_lines.json'))

# ---- 1. tread-face census per segment (world centres of upward Tread faces) ----
seg_treads = {}
for names in HELIX.values():
    for nm in names:
        o = bpy.data.objects.get(nm)
        cs = []
        if o:
            mw = o.matrix_world
            mats = [s.material.name if s.material else '' for s in o.material_slots]
            for p in o.data.polygons:
                if 'Tread' in mats[p.material_index] and (mw.to_3x3() @ p.normal).z > 0.9:
                    cs.append(mw @ p.center)
        seg_treads[nm] = cs
report['tread_face_counts'] = {nm: len(v) for nm, v in seg_treads.items()}
report['stair_facts_before'] = {nm: mesh_facts(bpy.data.objects[nm].data)
                                for nm in seg_treads if bpy.data.objects.get(nm)}

# ---- 2. assign pads along each lane ----
pads = {nm: [] for nm in seg_treads}
coverage = {}
lane_pts = {}
for k, names in HELIX.items():
    pts = resample(lanes['helix%d' % k][0])
    lane_pts['helix%d' % k] = pts
    cov = {nm: 0 for nm in names}
    band_cnt = 0
    for p in pts:
        w = Vector((p[0], p[1], p[2]))
        best, bestd = None, 0.6
        for nm in names:
            for c in seg_treads[nm]:
                d = (c - w).length
                if d < bestd:
                    best, bestd = nm, d
        if best is None:
            best = names[band_of(p[2])]
            band_cnt += 1
        else:
            cov[best] += 1
        a = math.atan2(p[1] - CY, p[0] - CX)
        u = Vector((math.cos(a), math.sin(a), 0.0))
        v = Vector((-math.sin(a), math.cos(a), 0.0))
        top = p[2] - PAD_SINK
        pads[best].append((Vector((p[0], p[1], top - PAD_H)), u, v))
    coverage['helix%d' % k] = {'tread_assigned': cov, 'band_fallback': band_cnt,
                               'n_samples': len(pts)}
report['lane_assignment'] = coverage

# ---- 3. merge pads into the staircase meshes ----
merged = {}
for nm, plist in pads.items():
    o = bpy.data.objects.get(nm)
    if not o:
        continue
    if o.get('oas_f001_padded'):
        report.setdefault('skipped_already_padded', []).append(nm)
        continue
    if not plist:
        continue
    mw = o.matrix_world
    mwi = mw.inverted()
    mats = [s.material.name if s.material else '' for s in o.material_slots]
    oak = next((i for i, m in enumerate(mats) if 'Tread' in m), 1)
    faces_before = len(o.data.polygons)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    new_faces = []
    for center, u, v in plist:
        wz = Vector((0.0, 0.0, 1.0))
        c = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    wp = center + u * (sx * PAD_R) + v * (sy * PAD_T) + wz * (sz * PAD_H)
                    c[(sx, sy, sz)] = bm.verts.new(mwi @ wp)
        def quad(a, b, cc, d):
            new_faces.append(bm.faces.new((c[a], c[b], c[cc], c[d])))
        quad((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))    # top
        quad((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1))  # bottom
        quad((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))    # +radial side
        quad((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))  # -radial side
        quad((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1))    # +tangential side
        quad((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))  # -tangential side
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    bm.to_mesh(o.data)
    bm.free()
    me = o.data
    for poly in me.polygons[faces_before:]:
        poly.material_index = oak
    box_project_uvs(me, mw)
    me.update()
    o['oas_f001_padded'] = len(plist)
    merged[nm] = {'pads': len(plist), 'faces_before': faces_before,
                  'faces_after': len(me.polygons), 'oak_slot': oak}
report['merged_pads'] = merged

# ---- 4. Gym - Pool Steps: closed manifold 5-step block on the main floor ----
old = bpy.data.objects.get(STEPS_NAME)
if old:
    bpy.data.objects.remove(old, do_unlink=True)
RISE, GOING = 0.22, 0.36
x0, x1 = 16.0 - 0.9, 16.0 + 0.9
y0 = 23.89 - 0.9
prof = [(y0, FIN)]
for k in range(5):
    z = FIN + (k + 1) * RISE
    prof.append((y0 + k * GOING, z))
    prof.append((y0 + (k + 1) * GOING, z))
prof.append((y0 + 5 * GOING, FIN))
me = bpy.data.meshes.new(STEPS_NAME + ' Mesh')
bm = bmesh.new()
va = [bm.verts.new((x0, y, z)) for (y, z) in prof]
vb = [bm.verts.new((x1, y, z)) for (y, z) in prof]
n = len(prof)
for i in range(n):
    j = (i + 1) % n
    bm.faces.new((va[i], va[j], vb[j], vb[i]))
bm.faces.new(va)
bm.faces.new(list(reversed(vb)))
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new(STEPS_NAME, me)
me.uv_layers.new(name='UVMap')
me.uv_layers.new(name='Lightmap')
box_project_uvs(me, ob.matrix_world)
mat = L.solid_mat('Gym - Pool Steps Stone', (0.72, 0.70, 0.66, 1.0), roughness=0.55)
me.materials.append(mat)
col = bpy.data.collections.get('10 - Work Out Bay')
if col is None:
    col = bpy.data.collections.new('10 - Work Out Bay')
    bpy.context.scene.collection.children.link(col)
col.objects.link(ob)
report['steps_object'] = {'name': STEPS_NAME, 'collection': col.name,
                          'facts': mesh_facts(me),
                          'material': mat.name,
                          'material_nodes': sorted({nd.bl_idname for nd in mat.node_tree.nodes}),
                          'bb': [round(x0, 3), round(y0, 3), FIN, round(x1, 3),
                                 round(y0 + 5 * GOING, 3), FIN + 5 * RISE]}

# ---- 5. validation probes ----
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
scn = bpy.context.scene

def probe_down(x, y, z0, dist=30.0):
    h, loc, nrm, idx, hob, _mw = scn.ray_cast(dg, Vector((x, y, z0)), Vector((0, 0, -1)),
                                              distance=dist)
    if not h:
        return None
    return {'hit': hob.name, 'z': round(loc.z, 3), 'nz': round(nrm.z, 2)}

lane_support = {}
for k in (1, 2):
    names = HELIX[k]
    n_floor = n_stair = 0
    for p in lane_pts['helix%d' % k]:
        r = probe_down(p[0], p[1], p[2] + 0.5, dist=2.0)
        if r and r['nz'] > 0.6:
            n_floor += 1
            if r['hit'] in names:
                n_stair += 1
    lane_support['helix%d' % k] = {'n': len(lane_pts['helix%d' % k]),
                                   'floor_hits': n_floor, 'stair_hits': n_stair}
report['lane_support_after'] = lane_support

landing = {}
for k, pt in ((1, lane_pts['helix1'][-1]), (2, lane_pts['helix2'][-1])):
    landing['helix%d_landing' % k] = {'bl': [round(pt[0], 3), round(pt[1], 3), pt[2]],
                                      'from_18_5': probe_down(pt[0], pt[1], 18.5, dist=6.0),
                                      'from_19_5': probe_down(pt[0], pt[1], 19.5, dist=6.0)}
report['landing_probes'] = landing

gap_check = {'from_-9_5': probe_down(16.0, 23.89, -9.5, dist=3.0),
             'from_-11_0': probe_down(16.0, 23.89, -11.0, dist=2.0)}
report['gym_space_check'] = gap_check

report['stair_facts_after'] = {nm: mesh_facts(bpy.data.objects[nm].data)
                               for nm in seg_treads if bpy.data.objects.get(nm)}

# bbox-overlap neighbours of the new steps (interpenetration pre-warning; audit threshold 0.015)
sb = report['steps_object']['bb']
neighbours = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o is ob or not o.data or not o.data.vertices:
        continue
    mw = o.matrix_world
    bb = [mw @ Vector(c) for c in o.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    ov = [min(sb[3], max(xs)) - max(sb[0], min(xs)),
          min(sb[4], max(ys)) - max(sb[1], min(ys)),
          min(sb[5], max(zs)) - max(sb[2], min(zs))]
    if min(ov) > 0.015:
        neighbours.append({'name': o.name, 'ov': [round(x, 3) for x in ov]})
report['steps_bbox_neighbours'] = neighbours

with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('FIX OK ->', OUT_BLEND)
print('pads:', {nm: m['pads'] for nm, m in merged.items()})
print('lane coverage before:', {k: v['tread_assigned'] for k, v in coverage.items()})
print('lane support after:', lane_support)
print('landing:', json.dumps(landing))
print('gym space:', gap_check)
print('steps:', report['steps_object']['facts'], report['steps_object']['bb'])
print('neighbours:', neighbours)
print('REPORT ->', REPORT)