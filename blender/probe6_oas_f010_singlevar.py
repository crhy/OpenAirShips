"""READ-ONLY probe #6 - the decisive single-variable test for the 8 NEW criticals.

Two questions probe5 left open:

1. Was the knolls' EVALUATED mesh (after SUBSURF -> SOLIDIFY -> BEVEL) already watertight in
   the f009 master? The audit's nonmanifold check reads obj.data (the BASE mesh), so an open
   base sheet under a Solidify modifier renders as a closed solid and the finding may be an
   artefact of measuring the wrong mesh. If the evaluated mesh was already nm 0, closing the
   base changed geometry that never needed changing.

2. Does closing the knolls' BASE mesh alone - nothing else touched - produce the criticals?
   This runs the fix's own closure (merge@1e-4, clean, holes_fill, ngon_fill, triangulate>4)
   on a copy of the knolls base, swaps it into the object, refreshes the depsgraph and
   recomputes every pair's audit n_in. Everything else in the scene stays at f009.

Run on the f009 master:
  flatpak run org.blender.Blender -b <f009.blend> --python <abs>/probe6_oas_f010_singlevar.py
Writes blender/audit/out/oas_f010_singlevar.json
"""
import json
import os

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_singlevar.json')

EXCL_COL = ('_Asset Templates', 'PH Template', '90 - Environment', 'Hero Cameras', 'Tour Cameras')
OVERLAP_DEPTH = 0.015
MERGE_T = 1e-4
ZA_T = 1e-10
SOLIDIFY_T = 0.001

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
KNOLL = 'Meandering meadow knolls - tile path reveal'
PAIRS = [
    ('Edible wedding border - Strawberries -4.25 -1.3', KNOLL),
    ('Edible wedding border - Strawberries -4.25 1.3', KNOLL),
    ('Edible wedding border - Strawberries 4.25 -1.3', KNOLL),
    ('Edible wedding border - Strawberries 4.25 1.3', KNOLL),
    (KNOLL, 'Patio Table - Round Molded Top'),
    (KNOLL, 'Sophia - Standing friend - Renderpeople'),
    (KNOLL, 'Water feature - Lily pads and blossoms'),
    (KNOLL, 'Water feature - River stone pond rim and cascade'),
]


def excluded(o):
    cs = o.users_collection
    return (not cs) or all(any(c.name.startswith(e) for e in EXCL_COL) for c in cs)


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


def census(me):
    b = w = i = za = ng = 0
    bm = bmesh.new()
    bm.from_mesh(me)
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    for f in bm.faces:
        if f.calc_area() < ZA_T:
            za += 1
        if len(f.verts) > 4:
            ng += 1
    bm.free()
    return {'boundary': b, 'wire': w, 'interior': i, 'nm': b + w + i,
            'zeroarea': za, 'ngons': ng}


def build(name, dg):
    o = bpy.data.objects.get(name)
    if o is None or excluded(o):
        return None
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
        F.extend(tuple(base + k for k in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear()
    if len(F) < 4:
        return None
    xs = [v.x for v in V]
    ys = [v.y for v in V]
    zs = [v.z for v in V]
    return {'bvh': BVHTree.FromPolygons(V, F, epsilon=0.0), 'V': V,
            'bb': (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)),
            'n': len(V), 'tris': len(F)}


def count_inside(P, Q):
    A, B = P, Q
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
    return {'n_in': n_in, 'deep': round(deep, 3), 'pts': len(pts)}


def run_pairs(G):
    out = []
    for a, b in PAIRS:
        if a not in G or b not in G:
            out.append({'a': a, 'b': b, 'skipped': True})
            continue
        A, B = G[a], G[b]
        ov = [min(A['bb'][k + 3], B['bb'][k + 3]) - max(A['bb'][k], B['bb'][k]) for k in range(3)]
        rec = {'a': a, 'b': b, 'bbox_overlap': [round(x, 4) for x in ov],
               'bvh_overlap': bool(A['bvh'].overlap(B['bvh']))}
        for P, Q, qn in ((a, b, b), (b, a, a)):
            rec['%s_in_%s' % (P[:34], qn[:34])] = count_inside(G[P], G[Q])
        out.append(rec)
    return out


dg = bpy.context.evaluated_depsgraph_get()
G0 = {t: build(t, dg) for t in TARGETS}
G0 = {k: v for k, v in G0.items() if v}
report = {'master': os.path.basename(bpy.data.filepath or '(unsaved)'),
          'census': {}, 'before': run_pairs(G0)}

# ---- evaluated-vs-base census for every target ---------------------------------
for t in TARGETS:
    o = bpy.data.objects.get(t)
    if o is None:
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    report['census'][t] = {'base': census(o.data), 'evaluated': census(me),
                           'base_verts': len(o.data.vertices), 'ev_verts': len(me.vertices),
                           'mods': [m.type for m in o.modifiers]}
    ev.to_mesh_clear()

# ---- single variable: close ONLY the knolls base, everything else stays f009 ----
knoll = bpy.data.objects[KNOLL]
bm = bmesh.new()
bm.from_mesh(knoll.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
wire = [e for e in bm.edges if not e.link_faces]
if wire:
    bmesh.ops.delete(bm, geom=wire, context='EDGES')
beds = [e for e in bm.edges if len(e.link_faces) == 1]
holes = 0
if beds:
    try:
        holes = len(bmesh.ops.holes_fill(bm, edges=beds, sides=0)['faces'])
    except Exception:
        holes = -1
big = [f for f in bm.faces if len(f.verts) > 4]
if big:
    try:
        bmesh.ops.triangulate(bm, faces=big)
    except Exception:
        pass
new = bpy.data.meshes.new('probe6_knoll_closed')
bm.to_mesh(new)
bm.free()
report['knoll_closure'] = {'holes': holes, 'new_verts': len(new.vertices),
                           'new_faces': len(new.polygons),
                           'new_census': census(new)}

old = knoll.data
knoll.data = new
dg.update()
ev1 = knoll.evaluated_get(dg)
me1 = ev1.to_mesh()
report['after_census'] = {'evaluated': census(me1), 'ev_verts': len(me1.vertices),
                          'ev_tris': len(me1.loop_triangles)}
ev1.to_mesh_clear()
G1 = {t: build(t, dg) for t in TARGETS}
G1 = {k: v for k, v in G1.items() if v}
report['after'] = run_pairs(G1)
knoll.data = old
dg.update()

with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE6 WROTE', OUT)
for t, c in report['census'].items():
    print('CENSUS %-46s base=%s ev=%s mods=%s' % (t[:46], c['base'], c['evaluated'], c['mods']))
print('KNOLL CLOSURE', report['knoll_closure'])
for tag in ('before', 'after'):
    print('--- %s ---' % tag)
    for r in report[tag]:
        if r.get('skipped'):
            continue
        print('  %-36s vs %-36s ov=%s bvh=%s' % (r['a'][:36], r['b'][:36],
                                                r['bbox_overlap'], r['bvh_overlap']))
        for k, v in r.items():
            if isinstance(v, dict):
                print('       %-72s %s' % (k, v))