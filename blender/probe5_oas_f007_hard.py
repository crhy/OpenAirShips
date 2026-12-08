"""oas-f007 probe 5: iterative repair battery on the hardest residuals. READ-ONLY.

For each hard object, escalate strategies and report the best NM reached and the
winning strategy, so we know whether NM=0 is reachable per object.
Battery per object:
  for dist in [None, 1e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2]:
    merge@dist -> clean -> recalc -> holes_fill(0) -> solidify(lone) -> ngon_fill
    -> up to 3 rounds of {dissolve_degenerate(1e-3) -> clean -> holes_fill(0) -> ngon_fill}
  track best NM.
Writes blender/audit/out/oas_f007_probe5.json.
"""
import bpy, bmesh, json, os

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'

HARD = [
    'wine_bottles_01_bordeaux', 'wine_bottles_01_burgundy',
    'Dining - Chair E1 | dining_chair_02', 'ArmChair_01', 'gaming_console',
    'Scale Reference - Aya (Seated, Sun Deck)', 'mantel_clock_01', 'bar_chair_round_01',
    'vintage_cabinet_01_body', 'vintage_grandfather_clock_01_Body',
    'sofa_03', 'ClassicNightstand_01', 'Airship - Complete Exterior',
]
DISTS = [None, 1e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2]
if 'Airship - Complete Exterior' in HARD:
    pass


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


def repair(bm, dist, rounds=3):
    if dist is not None:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    clean(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    holes_fill0(bm)
    ls = lone_sheets(bm)
    if ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=0.0001)
        except Exception:
            pass
    ngon_fill(bm)
    trace = []
    for r in range(rounds):
        b, w, i = census(bm)
        trace.append([b, w, i])
        if b + w + i == 0:
            break
        try:
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-3)
        except Exception:
            pass
        clean(bm)
        holes_fill0(bm)
        ngon_fill(bm)
    b, w, i = census(bm)
    trace.append([b, w, i])
    return b + w + i, trace


def run(o):
    me = o.data
    best = None
    results = []
    for dist in DISTS:
        bm = bmesh.new()
        bm.from_mesh(me)
        nm, trace = repair(bm, dist)
        bm.free()
        results.append({'dist': dist, 'nm': nm, 'trace': trace})
        if best is None or nm < best['nm']:
            best = {'dist': dist, 'nm': nm, 'trace': trace}
        if nm == 0:
            break
    return {'best': best, 'results': results}


report = {}
for n in HARD:
    o = bpy.data.objects.get(n)
    if o is None:
        report[n] = {'error': 'missing'}
        continue
    report[n] = run(o)
    b = report[n]['best']
    print('== %s -> best nm=%d (dist=%s)' % (n, b['nm'], b['dist']), flush=True)
    for r in report[n]['results']:
        print('   dist=%-6s nm=%-5d trace=%s' % (r['dist'], r['nm'], r['trace'][-3:]))

with open(os.path.join(OUT, 'oas_f007_probe5.json'), 'w') as fh:
    json.dump(report, fh)
print('WROTE', os.path.join(OUT, 'oas_f007_probe5.json'))