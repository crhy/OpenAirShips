"""oas-f007 probe 4: can robust fill + dissolve_degenerate clear the residuals? READ-ONLY.

Tests cumulative escalation on key objects:
  A: merge@0.0001 + clean + recalc + holes_fill(sides=0) + solidify(lone sheets)
  B: + N-gon fill of every remaining CLOSED boundary loop (verts ordered)
  C: + dissolve_degenerate(dist) for a few dists
  D: + merge@0.01 + clean + fill again
Reports census after each step so we learn the real fix path.
"""
import bpy, bmesh, json, os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'

KEYS = [
    'sofa_03', 'vintage_grandfather_clock_01_Body', 'ClassicNightstand_01',
    'Wailau - Waterfall 01', 'wine_bottles_01_bordeaux', 'Dining - Chair E1 | dining_chair_02',
    'ArmChair_01', 'gaming_console', 'Scale Reference - Aya (Seated, Sun Deck)',
    'Airship - Complete Exterior', 'Meadow - Dense fine grass blade clusters',
]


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
    """Return list of closed boundary loops, each an ordered list of verts."""
    bm.verts.index_update()
    bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set()
    loops = []
    for e in beds:
        if e.index in seen:
            continue
        # collect component edges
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
        # vertex degrees
        deg = {}
        for ed in comp:
            for v in ed.verts:
                deg[v.index] = deg.get(v.index, 0) + 1
        if any(d != 2 for d in deg.values()):
            continue  # open chain, not a closed loop
        # order the loop verts by walking edges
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
    """Fill every remaining closed boundary loop with one N-gon. Returns count filled."""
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


def step(o, dist=0.0001):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    if dist is not None:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    clean(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    b0, w0, i0 = census(bm)
    # holes_fill sides=0 (all)
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    hf = 0
    if beds:
        try:
            ret = bmesh.ops.holes_fill(bm, edges=beds, sides=0)
            hf = len([g for g in ret['faces']])
        except Exception:
            hf = -1
    b1, w1, i1 = census(bm)
    # solidify lone sheets
    ls = lone_sheets(bm)
    sol = 0
    if ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=0.0001)
            sol = len(ls)
        except Exception:
            sol = -1
    b2, w2, i2 = census(bm)
    # N-gon fill remaining closed loops
    ng = ngon_fill(bm)
    b3, w3, i3 = census(bm)
    bm.free()
    return {'after_merge_clean': [b0, w0, i0], 'holes_fill0': hf, 'after_holes': [b1, w1, i1],
            'solidified': sol, 'after_solidify': [b2, w2, i2], 'ngon_filled': ng,
            'after_ngon': [b3, w3, i3]}


def dissolve_test(o, dist=0.0001):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    clean(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if beds:
        try:
            bmesh.ops.holes_fill(bm, edges=beds, sides=0)
        except Exception:
            pass
    ls = lone_sheets(bm)
    if ls:
        bmesh.ops.solidify(bm, geom=ls, thickness=0.0001)
    ng = ngon_fill(bm)
    b_before, w_before, i_before = census(bm)
    out = {'before': [b_before, w_before, i_before], 'ngon': ng}
    for dd in (1e-5, 1e-4, 1e-3):
        bm2edges = [e for e in bm.edges]
        try:
            bmesh.ops.dissolve_degenerate(bm, edges=bm2edges, dist=dd)
            err = None
        except Exception as ex:
            err = str(ex)
        b, w, i = census(bm)
        out['dissolve_%s' % dd] = {'census': [b, w, i], 'err': err}
    bm.free()
    return out


report = {}
for n in KEYS:
    o = bpy.data.objects.get(n)
    if o is None:
        report[n] = {'error': 'missing'}
        continue
    report[n] = {'step': step(o), 'dissolve': dissolve_test(o)}
    s = report[n]['step']
    print('== %s' % n, flush=True)
    print('   merge+clean:', s['after_merge_clean'], 'holes0=%s ->' % s['holes_fill0'], s['after_holes'],
          'solid=%s ->' % s['solidified'], s['after_solidify'], 'ngon=%s ->' % s['ngon_filled'], s['after_ngon'])
    dd = report[n]['dissolve']
    print('   dissolve before:', dd['before'], {k: v['census'] for k, v in dd.items() if k.startswith('dissolve')})

with open(os.path.join(OUT, 'oas_f007_probe4.json'), 'w') as fh:
    json.dump(report, fh)
print('WROTE', os.path.join(OUT, 'oas_f007_probe4.json'))