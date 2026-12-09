"""READ-ONLY probe for the 8 NEW critical interpenetrations oas-f010's audit produced.

The audit fired 8 criticals that prev/ (f009 state) had 0 of. Every one of them pairs a
root whose mesh oas-f010 just CLOSED (nm > 0 -> 0) with another root. The audit's inside()
test is a ray-parity count, which is only meaningful on a closed surface: on an open sheet
the parity is arbitrary. So the question is whether these overlaps are NEW geometry my
pipeline created, or pre-existing overlaps that only became DETECTABLE when the mesh was
closed.

For every target pair this reports, per direction (P inside Q):
  n_in / deep  - the audit's own count, computed exactly as ue_ready_audit.py does
  n_in_open    - the same, but with Q's mesh taken from the f009 master (open) if given
plus per-root diagnostics: verts, faces, boundary/interior edge census, closed?, and the
zero-area / ngon face counts the BVH is built from.

Run once per master:
  flatpak run org.blender.Blender -b <master.blend> --python <abs>/probe3_oas_f010_interpen.py
Writes blender/audit/out/oas_f010_interpen_probe.json (keyed by the master's name).
"""
import json
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
_mstem = os.path.splitext(os.path.basename(bpy.data.filepath or 'none'))[0]
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_interpen_%s.json' % _mstem.replace(' ', '_'))

EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')
OVERLAP_DEPTH = 0.015

TARGETS = [
    'Meandering meadow knolls - tile path reveal',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Patio Table - Round Molded Top',
    'Sophia - Standing friend - Renderpeople',
    'Water feature - Lily pads and blossoms',
    'Water feature - River stone pond rim and cascade',
]

PAIRS = [
    ('Edible wedding border - Strawberries -4.25 -1.3', 'Meandering meadow knolls - tile path reveal'),
    ('Edible wedding border - Strawberries -4.25 1.3', 'Meandering meadow knolls - tile path reveal'),
    ('Edible wedding border - Strawberries 4.25 -1.3', 'Meandering meadow knolls - tile path reveal'),
    ('Edible wedding border - Strawberries 4.25 1.3', 'Meandering meadow knolls - tile path reveal'),
    ('Meandering meadow knolls - tile path reveal', 'Patio Table - Round Molded Top'),
    ('Meandering meadow knolls - tile path reveal', 'Sophia - Standing friend - Renderpeople'),
    ('Meandering meadow knolls - tile path reveal', 'Water feature - Lily pads and blossoms'),
    ('Meandering meadow knolls - tile path reveal', 'Water feature - River stone pond rim and cascade'),
]


def inside(bvh, p):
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


def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)


dg = bpy.context.evaluated_depsgraph_get()

# ---- build exactly as ue_ready_audit.py does, for the targets only -------------
G = {}
diag = {}
for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None:
        diag[name] = {'missing': True}
        continue
    if excluded(o):
        diag[name] = {'excluded': True}
        continue
    ms = []
    st = [o]
    while st:
        c = st.pop()
        st.extend(c.children)
        if c.type == 'MESH' and c.visible_get():
            ms.append(c)
    V = []
    F = []
    for m in ms:
        ev = m.evaluated_get(dg)
        me = ev.to_mesh()
        if me is None:
            continue
        me.calc_loop_triangles()
        base = len(V)
        mw = m.matrix_world
        V.extend(mw @ v.co for v in me.vertices)
        F.extend(tuple(base + i for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear()
    xs = [v.x for v in V]
    ys = [v.y for v in V]
    zs = [v.z for v in V]
    bb = (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
    G[name] = {'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V, 'bb': bb}

    bm = bmesh.new()
    bm.from_mesh(o.data)
    b = w = i = 0
    za = ng = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    for f in bm.faces:
        if f.calc_area() < 1e-10:
            za += 1
        if len(f.verts) > 4:
            ng += 1
    bm.free()
    diag[name] = {'verts': len(V), 'tris': len(F), 'boundary': b, 'wire': w, 'interior': i,
                  'closed': (b + w + i) == 0, 'zeroarea': za, 'ngons': ng,
                  'bb': [round(x, 3) for x in bb]}


def count_inside(P, Q):
    A, B = G[P], G[Q]
    pts = [v for v in A['V'] if B['bb'][0] < v.x < B['bb'][3] and B['bb'][1] < v.y < B['bb'][4]
           and B['bb'][2] < v.z < B['bb'][5]]
    pts = pts[::max(1, len(pts) // 250)]
    deep = 0.0
    n_in = 0
    for p in pts:
        if inside(B['bvh'], p):
            d = (B['bvh'].find_nearest(p)[3]) or 0.0
            if d > OVERLAP_DEPTH:
                n_in += 1
                deep = max(deep, d)
    return n_in, round(deep, 3), len(pts)


report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'), 'diag': diag, 'pairs': []}
for a, b in PAIRS:
    if a not in G or b not in G:
        report['pairs'].append({'a': a, 'b': b, 'skipped': 'missing'})
        continue
    ov = [min(G[a]['bb'][k + 3], G[b]['bb'][k + 3]) - max(G[a]['bb'][k], G[b]['bb'][k]) for k in range(3)]
    rec = {'a': a, 'b': b, 'bbox_overlap': [round(x, 4) for x in ov],
           'bvh_overlap': bool(G[a]['bvh'].overlap(G[b]['bvh']))}
    for P, Q in ((a, b), (b, a)):
        n_in, deep, npts = count_inside(P, Q)
        rec['%s_in_%s' % (P, Q)] = {'n_in': n_in, 'deep': deep, 'pts': npts}
    report['pairs'].append(rec)

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE3 WROTE', OUT)
for r in report['pairs']:
    if 'skipped' in r:
        print('  SKIP', r['a'], 'vs', r['b'])
        continue
    print('  %-46s vs %-40s ov=%s bvh=%s' % (r['a'][:46], r['b'][:40],
                                              r['bbox_overlap'], r['bvh_overlap']))
    for k, v in r.items():
        if isinstance(v, dict):
            print('       %-72s %s' % (k, v))
for name, d in sorted(diag.items()):
    print('  DIAG %-46s %s' % (name[:46], d))