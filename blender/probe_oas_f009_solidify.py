"""oas-f009 READ-ONLY probe #2: clear the 2 water ribbons WITHOUT adding geometry that
reaches the pond rim.

Measured: the RAW 'Water feature - Gentle cascade 01/02' ribbons already put 2 verts 0.035 m
inside 'Water feature - River stone pond rim and cascade' - the audit fires at n_in >= 3, so
the baseline passes by one vertex. The f009 hole-fill closed the ribbon but landed 2 more verts
inside -> 4 -> 2 NEW CRITICAL findings -> gate fails.

A hole-fill spans the whole 14-edge outline, so it can land anywhere. A SOLIDIFY at 0.0001 m
builds a shell that stays within 0.1 mm of the original surface, so it cannot reach a vertex
35 mm deep. Variants measured here: solidify over all faces / over lone sheets only /
solidify + ngon fill, at 0.0001 and 0.001 m, reporting nm, zero-area, verts and the overlap.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_solidify.py
"""
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

CASCADES = ['Water feature - Gentle cascade 01', 'Water feature - Gentle cascade 02']
RIM = 'Water feature - River stone pond rim and cascade'
OVERLAP_DEPTH = 0.015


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


def lone_sheets(bm):
    return [f for f in bm.faces if len(f.verts) >= 3
            and all(len(e.link_faces) == 1 for e in f.edges)]


def solidify(bm, geom, t):
    if not geom:
        return 0
    try:
        bmesh.ops.solidify(bm, geom=geom, thickness=t)
        return len(geom)
    except Exception as e:
        print('   solidify failed: %r' % (e,), flush=True)
        return -1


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
rimV, rimF = world_tri(rim, dg)
rim_bb = (min(v.x for v in rimV), min(v.y for v in rimV), min(v.z for v in rimV),
          max(v.x for v in rimV), max(v.y for v in rimV), max(v.z for v in rimV))
rim_bvh = BVHTree.FromPolygons(rimV, rimF, epsilon=0.0)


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


def run(name, label, fn):
    o = bpy.data.objects.get(name)
    me = o.data
    mw = o.matrix_world
    bm = bmesh.new()
    bm.from_mesh(me)
    fn(bm)
    nm = nm_of(bm)
    za = count_za(bm)
    wv = [mw @ v.co for v in bm.verts]
    deep, n_in = overlap(wv)
    flag = 'CRIT' if n_in >= 3 else 'ok  '
    print('  %-34s verts %3d faces %3d nm %3d za %2d  %s depth %s n_in %d'
          % (label, len(bm.verts), len(bm.faces), nm, za, flag, deep, n_in), flush=True)
    bm.free()


for name in CASCADES:
    print('\n=== %s ===' % name, flush=True)
    run(name, 'raw', lambda bm: None)
    for t in (1e-4, 1e-3):
        run(name, 'solidify all faces %.4f' % t,
            lambda bm, t=t: solidify(bm, bm.faces[:], t))
        run(name, 'solidify lone sheets %.4f' % t,
            lambda bm, t=t: solidify(bm, lone_sheets(bm), t))
        run(name, 'solidify all + tri %.4f' % t,
            lambda bm, t=t: (solidify(bm, bm.faces[:], t), triangulate_big(bm)))