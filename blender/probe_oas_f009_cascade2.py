"""oas-f009 READ-ONLY probe #3: step-by-step census + overlap for the 2 water ribbons.

On the raw master the ribbons are nm 14 with 2 verts already 0.035 m inside the pond rim
(audit fires at n_in >= 3, so the baseline passes by one vertex). An ngon fill alone leaves
nm 5 but keeps n_in at 2; the f009 pipeline reached nm 0 only through split_edges rounds,
which added verts and pushed n_in to 4 -> 2 new CRITICAL findings.

This probe prints the edge census after EVERY step and measures n_in after every step, for
five end-strategies, so the step that adds the offending verts is identified:
  fill          ngon_fill only
  fill+clean    + clean
  fill+merge    + clean + remove_doubles(1e-4) + clean
  fill+tri      + triangulate(>4)
  fill+tri+merge+ triangulate + clean + merge + clean
Nothing is saved.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_cascade2.py
"""
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

CASCADES = ['Water feature - Gentle cascade 01', 'Water feature - Gentle cascade 02']
RIM = 'Water feature - River stone pond rim and cascade'
OVERLAP_DEPTH = 0.015
MERGE_T = 1e-4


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


def clean(bm, thresh=1e-12):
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


def triangulate_big(bm):
    big = [f for f in bm.faces if len(f.verts) > 4]
    if not big:
        return 0
    try:
        bmesh.ops.triangulate(bm, faces=big)
        return len(big)
    except Exception:
        return 0


def split_interior(bm, rounds=4):
    total = 0
    for _ in range(rounds):
        interior = [e for e in bm.edges if len(e.link_faces) > 2]
        if not interior:
            break
        try:
            bmesh.ops.split_edges(bm, edges=interior)
            total += len(interior)
        except Exception:
            break
        clean(bm)
    return total


def merge(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)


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


def overlap(bm, mw):
    wv = [mw @ v.co for v in bm.verts]
    pts = [v for v in wv if rim_bb[0] < v.x < rim_bb[3] and rim_bb[1] < v.y < rim_bb[4]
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


def show(tag, bm, mw):
    deep, n_in = overlap(bm, mw)
    flag = 'CRIT' if n_in >= 3 else 'ok  '
    print('    %-22s verts %3d faces %3d nm %3d c=%s za %d  %s n_in %d depth %s'
          % (tag, len(bm.verts), len(bm.faces), nm_of(bm), census(bm),
             count_za(bm), flag, n_in, deep), flush=True)


for name in CASCADES:
    o = bpy.data.objects.get(name)
    me = o.data
    mw = o.matrix_world
    print('\n=== %s ===' % name, flush=True)

    bm = bmesh.new()
    bm.from_mesh(me)
    show('raw', bm, mw)

    b2 = bm.copy()
    n = ngon_fill(b2)
    print('    ngon_fill -> %d face(s)' % n, flush=True)
    show('after ngon_fill', b2, mw)

    b3 = b2.copy()
    clean(b3)
    show('+ clean', b3, mw)

    b4 = b3.copy()
    merge(b4)
    clean(b4)
    show('+ merge + clean', b4, mw)

    b5 = b2.copy()
    triangulate_big(b5)
    show('+ triangulate', b5, mw)

    b6 = b5.copy()
    clean(b6)
    merge(b6)
    clean(b6)
    show('+ tri + clean + merge', b6, mw)

    b7 = b6.copy()
    sp = split_interior(b7)
    show('+ split(%d)' % sp, b7, mw)

    b8 = b7.copy()
    clean(b8)
    show('+ final clean', b8, mw)

    bm.free()
    for b in (b2, b3, b4, b5, b6, b7, b8):
        b.free()