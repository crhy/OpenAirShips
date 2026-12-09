"""READ-ONLY: compare NO-TRI (fills only) vs ITER (fills + triangulate/split/refill loop)
on the hard residual objects. Reports nm, ngons, zero-area, bbox growth per strategy."""
import bpy, bmesh

TARGETS = ['Bedroom One - Nightstand L | ClassicNightstand_01',
           'Wailau - Waterfall 05',
           'Airship - Complete Exterior',
           'Scale Reference - Aya (Seated, Sun Deck)',
           'Bedroom One - Books | book_hardcover_01_cover02']
MERGE_T = 1e-4
SOLIDIFY_T = 1e-4


def census(bm):
    b = w = i = 0
    for e in bm.edges:
        n = len(e.link_faces)
        if n == 1: b += 1
        elif n == 0: w += 1
        elif n > 2: i += 1
    return b, w, i


def nm(bm):
    return sum(census(bm))


def ngons(bm):
    return sum(1 for f in bm.faces if len(f.verts) > 4)


def za(bm):
    return sum(1 for f in bm.faces if f.calc_area() < 1e-10)


def clean(bm):
    bm.verts.index_update(); bm.faces.index_update()
    kill = []; seen = set()
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < 1e-12:
            kill.append(f); continue
        k = frozenset(v.index for v in f.verts)
        if k in seen: kill.append(f)
        else: seen.add(k)
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    wire = [e for e in bm.edges if not e.link_faces]
    if wire: bmesh.ops.delete(bm, geom=wire, context='EDGES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')


def holes_fill0(bm):
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds: return 0
    try: return len(bmesh.ops.holes_fill(bm, edges=beds, sides=0)['faces'])
    except Exception: return -1


def closed_boundary_loops(bm):
    bm.verts.index_update(); bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set(); loops = []
    for e in beds:
        if e.index in seen: continue
        comp = []; stack = [e]; vis = set()
        while stack:
            ed = stack.pop()
            if ed.index in vis: continue
            vis.add(ed.index); comp.append(ed)
            for v in ed.verts:
                for e2 in v.link_edges:
                    if len(e2.link_faces) == 1 and e2.index not in vis: stack.append(e2)
        for ed in comp: seen.add(ed.index)
        deg = {}
        for ed in comp:
            for v in ed.verts: deg[v.index] = deg.get(v.index, 0) + 1
        if any(d != 2 for d in deg.values()): continue
        order = [comp[0].verts[0], comp[0].verts[1]]
        while len(order) < len(comp) + 1:
            cur = order[-1]; nxt = None
            for ed in cur.link_edges:
                if len(ed.link_faces) == 1:
                    other = ed.other_vert(cur)
                    if other is not order[0] and other not in order[1:-1]: nxt = other; break
            if nxt is None: break
            order.append(nxt)
        loops.append(order)
    return loops


def ngon_fill(bm):
    n = 0
    for order in closed_boundary_loops(bm):
        if len(order) < 3: continue
        try: bm.faces.new(order); n += 1
        except Exception: pass
    return n


def lone_sheets(bm):
    return [f for f in bm.faces if len(f.verts) >= 3 and all(len(e.link_faces) == 1 for e in f.edges)]


def fill_all(bm):
    h = holes_fill0(bm)
    ls = lone_sheets(bm)
    s = 0
    if ls:
        try: bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T); s = len(ls)
        except Exception: pass
    ng = ngon_fill(bm)
    return h, s, ng


def split_interior(bm, rounds=4):
    total = 0
    for _ in range(rounds):
        interior = [e for e in bm.edges if len(e.link_faces) > 2]
        if not interior: break
        try: bmesh.ops.split_edges(bm, edges=interior); total += len(interior)
        except Exception: break
        clean(bm)
    return total


def triangulate_big(bm):
    big = [f for f in bm.faces if len(f.verts) > 4]
    if not big: return 0
    try: bmesh.ops.triangulate(bm, faces=big); return len(big)
    except Exception: return 0


def bbox_of(me):
    xs = [v.co[0] for v in me.vertices]; ys = [v.co[1] for v in me.vertices]; zs = [v.co[2] for v in me.vertices]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def bb_growth(a, b):
    return max(max(b[i + 3] - a[i + 3], a[i] - b[i], 0.0) for i in range(3))


def base(me):
    bm = bmesh.new(); bm.from_mesh(me)
    clean(bm)
    return bm


for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH':
        print('MISSING', name); continue
    me = o.data
    bb0 = bbox_of(me)
    print('=' * 72)
    print('OBJECT:', name)

    # Strategy A: fills only (no triangulate)
    bm = base(me)
    fill_all(bm)
    print('  A no-tri:      nm=%3d census=%s ngons=%3d za=%2d' % (nm(bm), census(bm), ngons(bm), za(bm)))
    tmpA = me.copy(); bm.to_mesh(tmpA)
    print('               bbox+=%.4f verts %d->%d' % (bb_growth(bb0, bbox_of(tmpA)), len(me.vertices), len(tmpA.vertices)))
    bpy.data.meshes.remove(tmpA); bm.free()

    # Strategy B: fills + iterative (triangulate -> split -> refill) up to 6 rounds
    bm = base(me)
    fill_all(bm)
    for r in range(6):
        t = triangulate_big(bm)
        if nm(bm) == 0 and ngons(bm) == 0:
            break
        s = split_interior(bm)
        if nm(bm):
            fill_all(bm)
        print('  B round %d: tri=%3d split=%3d -> nm=%3d census=%s ngons=%3d' % (
            r, t, s, nm(bm), census(bm), ngons(bm)))
    tmpB = me.copy(); bm.to_mesh(tmpB)
    print('               bbox+=%.4f verts %d->%d' % (bb_growth(bb0, bbox_of(tmpB)), len(me.vertices), len(tmpB.vertices)))
    bpy.data.meshes.remove(tmpB); bm.free()