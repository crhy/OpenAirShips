"""oas-f007 probe 6: last-resort techniques on the hull + 3 stubbars. READ-ONLY.

Start from the best base repair, then try, cumulatively:
  dedup_pos : position-based face dedup (rounded vert-coord tuples) -> clean -> fill -> ngon
  split     : split every interior edge (iterated) -> clean -> fill -> ngon
  dissolve2 : dissolve_degenerate(1e-2) -> clean -> fill -> ngon
Report NM after each so we know if the hull / stubbars are reachable at all.
"""
import bpy, bmesh, json, os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'
TARGETS = ['Airship - Complete Exterior', 'ArmChair_01', 'gaming_console',
           'Scale Reference - Aya (Seated, Sun Deck)']
# best distance per probe5
BEST_DIST = {'Airship - Complete Exterior': 2e-3, 'ArmChair_01': None,
             'gaming_console': 5e-2, 'Scale Reference - Aya (Seated, Sun Deck)': None}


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


def nm(bm):
    b, w, i = census(bm)
    return b + w + i


def clean(bm):
    bm.verts.index_update()
    bm.faces.index_update()
    kill = []
    seen = set()
    for f in bm.faces:
        if len(f.verts) < 3 or f.calc_area() < 1e-12:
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


def lone_sheets(bm):
    return [f for f in bm.faces if len(f.verts) >= 3
            and all(len(e.link_faces) == 1 for e in f.edges)]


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
        ret = bmesh.ops.holes_fill(bm, edges=beds, sides=0)
        return len([g for g in ret['faces']])
    except Exception:
        return -1


def fill_solidify_ngon(bm):
    holes_fill0(bm)
    ls = lone_sheets(bm)
    if ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=0.0001)
        except Exception:
            pass
    ngon_fill(bm)


def dedup_pos(bm):
    """Remove faces whose sorted rounded vert-coordinate tuple repeats."""
    bm.verts.index_update()
    seen = {}
    kill = []
    for f in bm.faces:
        key = tuple(sorted(tuple(round(c, 6) for c in v.co) for v in f.verts))
        if key in seen:
            kill.append(f)
        else:
            seen[key] = f
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY')
    return len(kill)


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


def base_repair(bm, dist):
    if dist is not None:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    clean(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    fill_solidify_ngon(bm)
    for _ in range(3):
        if nm(bm) == 0:
            break
        try:
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-3)
        except Exception:
            pass
        clean(bm)
        fill_solidify_ngon(bm)


report = {}
for n in TARGETS:
    o = bpy.data.objects.get(n)
    if o is None:
        report[n] = {'error': 'missing'}
        continue
    dist = BEST_DIST[n]
    res = {}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    base_repair(bm, dist)
    res['base'] = {'census': census(bm), 'nm': nm(bm)}
    # dedup_pos
    nd = dedup_pos(bm)
    clean(bm)
    fill_solidify_ngon(bm)
    res['dedup_pos'] = {'removed': nd, 'census': census(bm), 'nm': nm(bm)}
    # split interior
    ns = split_interior(bm)
    clean(bm)
    fill_solidify_ngon(bm)
    res['split'] = {'split': ns, 'census': census(bm), 'nm': nm(bm)}
    # dissolve 1e-2
    try:
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-2)
    except Exception:
        pass
    clean(bm)
    fill_solidify_ngon(bm)
    res['dissolve2'] = {'census': census(bm), 'nm': nm(bm)}
    bm.free()
    report[n] = res
    print('== %s (dist=%s)' % (n, dist), flush=True)
    for k, v in res.items():
        print('   %-11s nm=%-5d census=%s %s' % (k, v['nm'], v['census'],
              {kk: v[kk] for kk in ('removed', 'split') if kk in v}))

with open(os.path.join(OUT, 'oas_f007_probe6.json'), 'w') as fh:
    json.dump(report, fh)
print('WROTE', os.path.join(OUT, 'oas_f007_probe6.json'))