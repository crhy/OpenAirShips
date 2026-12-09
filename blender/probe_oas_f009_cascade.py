"""oas-f009 READ-ONLY probe: the 2 CRITICAL interpenetrations that fail the gate.

'Water feature - Gentle cascade 01/02' are open water ribbons (14 boundary edges, 14 verts,
6 faces). The f009 fill closed them but put 4 verts 0.035 m inside 'Water feature - River
stone pond rim and cascade' -> 2 new critical findings. Everything else in the 386 is fine,
so this probe isolates the ribbons and measures, for four fill variants, the resulting nm,
zero-area and the worst interpenetration depth against the pond rim (the audit's own
ray-parity test, simplified to this one pair).

Variants: none / ngon_fill only / holes_fill only / the full f009 fill_all.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_cascade.py
"""
import bpy
import bmesh
import os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

CASCADES = ['Water feature - Gentle cascade 01', 'Water feature - Gentle cascade 02']
RIM = 'Water feature - River stone pond rim and cascade'
OVERLAP_DEPTH = 0.015
SOLIDIFY_T = 1e-4


def census(bm):
    b = w = i = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1:
            b += 1
        elif n == 0:
            w += 1
        elif n > 2:
            i += 1
    return b, w, i


def nm_of(bm):
    return sum(census(bm))


def count_za(bm):
    return sum(1 for f in bm.faces if f.calc_area() < 1e-10)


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


def ngon_fill(bm):
    n = 0
    for order in closed_boundary_loops(bm):
        if len(order) < 3:
            continue
        try:
            bm.faces.new(order)
            n += 1
        except Exception:
            pass
    return n


def holes_fill0(bm):
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds:
        return 0
    try:
        return len(bmesh.ops.holes_fill(bm, edges=beds, sides=0)['faces'])
    except Exception:
        return -1


def lone_sheets(bm):
    return [f for f in bm.faces if len(f.verts) >= 3
            and all(len(e.link_faces) == 1 for e in f.edges)]


def solidify_sheets(bm):
    ls = lone_sheets(bm)
    if not ls:
        return 0
    try:
        bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
        return len(ls)
    except Exception:
        return 0


def triangulate_big(bm):
    big = [f for f in bm.faces if len(f.verts) > 4]
    if not big:
        return 0
    try:
        bmesh.ops.triangulate(bm, faces=big)
        return len(big)
    except Exception:
        return 0


def world_tri(obj, dg):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    if me is None:
        return None, None
    me.calc_loop_triangles()
    mw = obj.matrix_world
    V = [mw @ v.co for v in me.vertices]
    F = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return V, F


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


dg = bpy.context.evaluated_depsgraph_get()
rim = bpy.data.objects.get(RIM)
assert rim is not None, 'rim object missing'
rimV, rimF = world_tri(rim, dg)
rim_bb = (min(v.x for v in rimV), min(v.y for v in rimV), min(v.z for v in rimV),
          max(v.x for v in rimV), max(v.y for v in rimV), max(v.z for v in rimV))
rim_bvh = BVHTree.FromPolygons(rimV, rimF, epsilon=0.0)
print('rim: %d verts %d tris  bb=%s' % (len(rimV), len(rimF),
                                        [round(x, 3) for x in rim_bb]), flush=True)


def overlap(casc):
    pts = [v for v in casc if rim_bb[0] < v.x < rim_bb[3] and rim_bb[1] < v.y < rim_bb[4]
           and rim_bb[2] < v.z < rim_bb[5]]
    deep = 0.0
    n_in = 0
    for p in pts:
        if inside(rim_bvh, p):
            d = rim_bvh.find_nearest(p)[3] or 0.0
            if d > OVERLAP_DEPTH:
                n_in += 1
                deep = max(deep, d)
    return round(deep, 3), n_in


VARIANTS = {
    'none': lambda bm: None,
    'ngon': lambda bm: ngon_fill(bm),
    'holes': lambda bm: holes_fill0(bm),
    'full': lambda bm: (holes_fill0(bm), solidify_sheets(bm), ngon_fill(bm)),
}

for name in CASCADES:
    o = bpy.data.objects.get(name)
    assert o is not None, name
    me = o.data
    mw = o.matrix_world
    print('\n=== %s ===' % name, flush=True)
    base = bmesh.new()
    base.from_mesh(me)
    print('raw: verts %d faces %d nm %d za %d' % (len(base.verts), len(base.faces),
                                                  nm_of(base), count_za(base)), flush=True)
    loops = closed_boundary_loops(base)
    print('boundary loops: %s' % [len(l) for l in loops], flush=True)
    base_w = [mw @ v.co for v in base.verts]
    print('raw overlap vs rim: depth %s verts %s' % overlap(base_w), flush=True)
    base.free()

    for vname, vfn in VARIANTS.items():
        bm = bmesh.new()
        bm.from_mesh(me)
        info = vfn(bm)
        triangulate_big(bm)
        nm = nm_of(bm)
        za = count_za(bm)
        wv = [mw @ v.co for v in bm.verts]
        deep, n_in = overlap(wv)
        print('  %-6s verts %3d faces %3d nm %3d za %2d  overlap depth %s n_in %d  %s'
              % (vname, len(bm.verts), len(bm.faces), nm, za, deep, n_in, info), flush=True)
        bm.free()