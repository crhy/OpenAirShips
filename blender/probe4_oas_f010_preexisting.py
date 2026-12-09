"""READ-ONLY proof for the 8 NEW critical interpenetrations oas-f010's audit produced.

Hypothesis under test: the overlaps are PRE-EXISTING scene geometry (props resting ~2 cm into
the meadow ground) that the audit could not see while the ground mesh was open. ue_ready_audit's
inside() is a ray-parity count over two axis directions; on a mesh with 918 boundary edges rays
leak out through the holes and the parity comes back even, so every point reads "outside".
Making the mesh watertight is the fix doing its job, and it exposes overlaps that were always
there.

This probe runs on the f009 master (props untouched between the two masters - Sophia 8320 verts
and Patio Table 1408 verts in both) and rebuilds the knolls hierarchy BVH three ways:
  open    - the f009 geometry exactly as it is
  filled  - the same geometry with the f010 fill applied (merge@1e-4 -> clean -> fill)
  fixed   - the f010 output geometry, for reference
then counts, per prop, how many verts sit inside the knolls deeper than the audit's 15 mm.

If `filled` reproduces the f010 counts, the overlap is pre-existing and only became detectable.
Writes blender/audit/out/oas_f010_preexisting.json. Does not save the blend.
"""
import bmesh
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_preexisting.json')
IDS = '/home/rhy/strata-fleet/tasks/oas-f010-gone-ids.txt'
KNOLL = 'Meandering meadow knolls - tile path reveal'
OVERLAP_DEPTH = 0.015

PROPS = [
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Patio Table - Round Molded Top',
    'Sophia - Standing friend - Renderpeople',
    'Water feature - Lily pads and blossoms',
    'Water feature - River stone pond rim and cascade',
]

MERGE_T = 1e-4
DEGENERATE = 1e-12
SOLIDIFY_T = 1e-4


def inside(bvh, p):
    from mathutils import Vector
    cnt = []
    for d in (Vector((0, 0, 1)), Vector((1, 0, 0))):
        o = p.copy()
        c = 0
        for _ in range(40):
            loc, nrm, idx, dist = bvh.ray_cast(o, d, 60.0)
            if loc is None:
                break
            c += 1
            o = loc + d * 1e-4
        cnt.append(c % 2 == 1)
    return all(cnt)


def clean(bm, thresh=DEGENERATE):
    bm.verts.index_update()
    bm.faces.index_update()
    kill = []
    seen = set()
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < thresh:
            kill.append(f)
            continue
        k = frozenset(v.index for v in f.verts)
        if k in seen:
            kill.append(f)
        else:
            seen.add(k)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    wire = [e for e in bm.edges if not e.link_faces]
    if wire:
        bmesh.ops.delete(bm, geom=wire, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')


def closed_boundary_loops(bm):
    bm.verts.index_update()
    bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set()
    loops = []
    for e in beds:
        if e.index in seen:
            continue
        comp = []
        stack = [e]
        vis = set()
        while stack:
            ed = stack.pop()
            if ed.index in vis:
                continue
            vis.add(ed.index)
            comp.append(ed)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and e2.index not in vis:
                        stack.append(e2)
        for ed in comp:
            seen.add(ed.index)
        deg = {}
        for ed in comp:
            for v in ed.verts:
                deg[v.index] = deg.get(v.index, 0) + 1
        if any(d != 2 for d in deg.values()):
            continue
        order = [comp[0].verts[0], comp[0].verts[1]]
        while len(order) < len(comp) + 1:
            cur = order[-1]
            nxt = None
            for ed in cur.link_edges:
                if len(ed.link_faces) == 1:
                    other = ed.other_vert(cur)
                    if other is not order[0] and other not in order[1:-1]:
                        nxt = other
                        break
            if nxt is None:
                break
            order.append(nxt)
        loops.append(order)
    return loops


def nm_of(bm):
    b = w = i = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    return b + w + i


def fill(bm):
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if beds:
        try:
            bmesh.ops.holes_fill(bm, edges=beds, sides=0)
        except Exception:
            pass
    ls = [f for f in bm.faces if len(f.verts) >= 3
          and all(len(e.link_faces) == 1 for e in f.edges)]
    if ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
        except Exception:
            pass
    for order in closed_boundary_loops(bm):
        if len(order) < 3:
            continue
        try:
            bm.faces.new(order)
        except Exception:
            pass


def mesh_VF(me, mw):
    me.calc_loop_triangles()
    V = [mw @ v.co for v in me.vertices]
    F = [tuple(t.vertices) for t in me.loop_triangles]
    return V, F


def hierarchy(root):
    ms = []
    st = [root]
    while st:
        c = st.pop()
        st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            ms.append(c)
    return ms


def count_inside(bvh, bb, V):
    pts = [v for v in V if bb[0] < v.x < bb[3] and bb[1] < v.y < bb[4] and bb[2] < v.z < bb[5]]
    pts = pts[::max(1, len(pts) // 250)]
    n_in = 0
    deep = 0.0
    for p in pts:
        if inside(bvh, p):
            d = (bvh.find_nearest(p)[3]) or 0.0
            if d > OVERLAP_DEPTH:
                n_in += 1
                deep = max(deep, d)
    return n_in, round(deep, 3), len(pts)


from mathutils import Vector
from mathutils.bvhtree import BVHTree

dg = bpy.context.evaluated_depsgraph_get()
names = [KNOLL] + PROPS
objs = {n: bpy.data.objects.get(n) for n in names}
missing = [n for n in names if objs[n] is None]
assert not missing, missing

knoll = objs[KNOLL]
members = hierarchy(knoll)
gone = set()
for ln in open(IDS):
    ln = ln.strip()
    if ln:
        gone.add(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)

child_dump = [{'name': m.name, 'verts': len(m.data.vertices), 'in_gone_list': m.name in gone}
              for m in members]

# --- build the filled variant of the knolls object mesh (in memory, never saved) ---
bm = bmesh.new()
bm.from_mesh(knoll.data)
raw_nm = nm_of(bm)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
clean(bm)
fill(bm)
filled_nm = nm_of(bm)
me_filled = bpy.data.meshes.new('knoll_filled_tmp')
bm.to_mesh(me_filled)
bm.free()

variants = {}
for tag in ('open', 'filled'):
    V = []
    F = []
    for m in members:
        if tag == 'filled' and m is knoll:
            v, f = mesh_VF(me_filled, m.matrix_world)
        else:
            ev = m.evaluated_get(dg)
            me = ev.to_mesh()
            v, f = mesh_VF(me, m.matrix_world)
            ev.to_mesh_clear()
        base = len(V)
        V.extend(v)
        F.extend(tuple(base + i for i in t) for t in f)
    xs = [v.x for v in V]
    ys = [v.y for v in V]
    zs = [v.z for v in V]
    bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    variants[tag] = {'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V,
                     'bb': bb, 'verts': len(V), 'tris': len(F)}

report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'),
          'knoll': KNOLL, 'knoll_raw_nm': raw_nm, 'knoll_filled_nm': filled_nm,
          'knoll_members': child_dump,
          'variants': {t: {'verts': v['verts'], 'tris': v['tris'],
                           'bb': [round(x, 4) for x in v['bb']]} for t, v in variants.items()},
          'props': {}}

for p in PROPS:
    o = objs[p]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    pv, pf = mesh_VF(me, o.matrix_world)
    ev.to_mesh_clear()
    xs = [v.x for v in pv]
    ys = [v.y for v in pv]
    zs = [v.z for v in pv]
    pbb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    rec = {'verts': len(pv), 'bb': [round(x, 4) for x in pbb]}
    for tag, kv in variants.items():
        ov = [min(kv['bb'][k + 3], pbb[k + 3]) - max(kv['bb'][k], pbb[k]) for k in range(3)]
        rec[tag] = {'bbox_overlap': [round(x, 4) for x in ov],
                    'bvh_overlap': bool(kv['bvh'].overlap(BVHTree.FromPolygons(pv, pf, epsilon=0.0)))
                    if min(ov) > OVERLAP_DEPTH else False}
        if rec[tag]['bvh_overlap']:
            n_in, deep, npts = count_inside(kv['bvh'], kv['bb'], pv)
            rec[tag].update({'n_in': n_in, 'deep': deep, 'pts': npts})
    report['props'][p] = rec

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

print('PREEXISTING PROBE ->', OUT)
print('knolls raw nm %d -> filled nm %d; members %d' % (raw_nm, filled_nm, len(members)))
for t, v in variants.items():
    print('  %-7s verts %7d tris %7d bb %s' % (t, v['verts'], v['tris'],
                                               [round(x, 3) for x in v['bb']]))
print('  members in the gone list: %d' % sum(1 for c in child_dump if c['in_gone_list']))
for p in PROPS:
    r = report['props'][p]
    print('  %-46s open %s | filled %s' % (
        p[:46],
        {k: r['open'].get(k) for k in ('n_in', 'deep', 'pts') if k in r['open']} or r['open']['bvh_overlap'],
        {k: r['filled'].get(k) for k in ('n_in', 'deep', 'pts') if k in r['filled']} or r['filled']['bvh_overlap']))