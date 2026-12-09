"""oas-f009 READ-ONLY probe #4: the SAFE pipeline, measured on all 242 datablocks.

Root cause of the 2 CRITICAL interpenetrations found: pipeline A's rounds loop runs while
`ngons > 0` EVEN WHEN nm IS ALREADY 0. The water ribbons reach nm 0 from the fill alone but
keep one 14-gon, so the loop triangulated + split_edges them, adding 10 verts that landed
inside the pond rim (n_in 2 -> 4, audit fires at n_in >= 3).

Safe pipeline ("S"): clean -> fill_all -> triangulate ONLY when it keeps nm == 0 (otherwise
keep the un-triangulated fill) -> rounds ONLY while nm > 0. Reported: datablocks/objects at
nm == 0, total ngons and objects that would gain an ngon finding, total zero-area and objects
that would gain one, vertex delta. Also variant "T" = S + a final zero-area clean/refill pass.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_safe.py
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = '/home/rhy/strata-fleet/tasks/oas-f009-gone-ids.txt'
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f009_safe.json')
MERGE_T = 1e-4
DEGENERATE = 1e-12
ZA_T = 1e-10
SOLIDIFY_T = 1e-4
SPLIT_ROUNDS = 4
MAX_ROUNDS = 6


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
        return len(bmesh.ops.holes_fill(bm, edges=beds, sides=0)['faces'])
    except Exception:
        return -1


def fill_all(bm, has_sk):
    h = holes_fill0(bm)
    s = 0
    ls = lone_sheets(bm)
    if ls and not has_sk:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
            s = len(ls)
        except Exception:
            pass
    return h, s, ngon_fill(bm)


def split_interior(bm):
    total = 0
    for _ in range(SPLIT_ROUNDS):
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


def triangulate_big(bm):
    big = [f for f in bm.faces if len(f.verts) > 4]
    if not big:
        return 0
    try:
        bmesh.ops.triangulate(bm, faces=big)
        return len(big)
    except Exception:
        return 0


def count_ngons(bm):
    return sum(1 for f in bm.faces if len(f.verts) > 4)


def count_za(bm):
    return sum(1 for f in bm.faces if f.calc_area() < ZA_T)


def snap(bm):
    return {'nm': nm_of(bm), 'census': list(census(bm)), 'verts': len(bm.verts),
            'faces': len(bm.faces), 'ngons': count_ngons(bm), 'za': count_za(bm)}


def pipe_S(bm, has_sk):
    clean(bm)
    fill_all(bm, has_sk)
    tri_kept = False
    if count_ngons(bm) > 0:
        alt = bm.copy()
        triangulate_big(alt)
        if nm_of(alt) == 0:
            bm.free()
            bm = alt
            tri_kept = True
        else:
            alt.free()
    rounds = []
    for r in range(MAX_ROUNDS):
        if nm_of(bm) == 0:
            break
        t = triangulate_big(bm)
        sp = 0 if has_sk else split_interior(bm)
        if nm_of(bm):
            fill_all(bm, has_sk)
        rounds.append({'round': r, 'tri': t, 'split': sp, 'nm': nm_of(bm)})
    return bm, {'tri_kept': tri_kept, 'rounds': rounds}


def pipe_T(bm, has_sk):
    bm, extra = pipe_S(bm, has_sk)
    pol = 0
    if count_za(bm) > 0 and nm_of(bm) == 0:
        alt = bm.copy()
        for _ in range(3):
            if count_za(alt) == 0:
                break
            clean(alt, ZA_T)
            fill_all(alt, has_sk)
            if count_ngons(alt) > 0:
                a2 = alt.copy()
                triangulate_big(a2)
                if nm_of(a2) == 0:
                    alt.free()
                    alt = a2
                else:
                    a2.free()
            pol += 1
        if nm_of(alt) == 0 and count_za(alt) < count_za(bm):
            bm.free()
            bm = alt
            extra['polish_rounds'] = pol
        else:
            alt.free()
    return bm, extra


PIPES = [('S', pipe_S), ('T', pipe_T)]

names = []
for ln in open(IDS):
    ln = ln.strip()
    if ln:
        names.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert len(names) == 386, len(names)
tset = set(names)

groups = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in tset:
        groups.setdefault(o.data.as_pointer(), []).append(o)
missing = [n for n in names if bpy.data.objects.get(n) is None
           or bpy.data.objects.get(n).type != 'MESH']
assert not missing, 'missing: %s' % missing

report = {'targets': len(names), 'unique_datablocks': len(groups),
          'objects': {}, 'errors': []}
print('SAFE: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    has_sk = bool(me.shape_keys)
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts': len(me.vertices), 'faces': len(me.polygons)}
    raw = bmesh.new()
    raw.from_mesh(me)
    rec['raw'] = snap(raw)
    raw.free()
    for pname, pfn in PIPES:
        bm = bmesh.new()
        bm.from_mesh(me)
        try:
            bm, extra = pfn(bm, has_sk)
            rec[pname] = snap(bm)
            rec[pname].update(extra)
        except Exception as e:
            rec[pname] = {'error': repr(e)}
        bm.free()
    report['objects'][o0.name] = rec
    if gi % 40 == 0:
        print('[%d/%d] %-44s raw nm%5d ng%3d | ' % (gi + 1, len(groups), o0.name[:44],
              rec['raw']['nm'], rec['raw']['ngons'])
              + ' '.join('%s nm%4d ng%3d za%4d' % (p, rec[p].get('nm', -1),
                          rec[p].get('ngons', -1), rec[p].get('za', -1)) for p, _ in PIPES),
              flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

inst = sum(r['instances'] for r in report['objects'].values())
print('=== results over %d datablocks / %d objects ===' % (len(report['objects']), inst),
      flush=True)
for k in ('raw', 'S', 'T'):
    nm0_db = sum(1 for r in report['objects'].values() if r[k]['nm'] == 0)
    nm0_ob = sum(r['instances'] for r in report['objects'].values() if r[k]['nm'] == 0)
    ng_db = sum(1 for r in report['objects'].values() if r[k]['ngons'] > 0)
    ng_ob = sum(r['instances'] for r in report['objects'].values() if r[k]['ngons'] > 0)
    za_db = sum(1 for r in report['objects'].values() if r[k]['za'] > 0)
    za_ob = sum(r['instances'] for r in report['objects'].values() if r[k]['za'] > 0)
    tv = sum(r[k]['verts'] for r in report['objects'].values())
    print('%-4s nm0 %3d db /%3d ob | ngons %3d db /%3d ob (total %5d) | '
          'za %3d db /%3d ob (total %5d) | verts %8d'
          % (k, nm0_db, nm0_ob, ng_db, ng_ob,
             sum(r[k]['ngons'] for r in report['objects'].values()),
             za_db, za_ob,
             sum(r[k]['za'] for r in report['objects'].values()), tv), flush=True)

for p, _ in PIPES:
    resid = [n for n, r in report['objects'].items() if r.get(p, {}).get('nm', 0) > 0]
    ngon_keep = [(n, r[p]['ngons']) for n, r in report['objects'].items()
                 if r.get(p, {}).get('ngons', 0) > 0]
    print('%s: residual %d; ngons kept on %d datablocks: %s'
          % (p, len(resid), len(ngon_keep), ngon_keep[:12]), flush=True)
print('done -> %s' % OUT, flush=True)