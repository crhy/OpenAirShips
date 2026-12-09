"""oas-f009 READ-ONLY pipeline shoot-out. Two facts now settled on the f008 master:

  * merge-first cannot work - remove_doubles(1e-4)+clean clears only 8 of 242 datablocks
    (boundary 33055 -> 31404). The 54,052 bad edges are genuine open boundaries, not
    duplicate verts, so clearing them REQUIRES adding faces.
  * clean() alone drops zero-area faces 1562 -> 1 and verts -28132.

The f009 run proved fill clears all 386 but grew zero-area 1562 -> 2345 and created 2
CRITICAL interpenetrations. So the question is which fill/clean ORDER keeps nm == 0 while
keeping zero-area low. Four pipelines are measured over all 242 datablocks (blend never
saved, nothing written to the .blend):

  A proven   clean -> fill_all -> {tri,split,fill} rounds -> polish      (the f009 run)
  B hardclean clean(1e-10) -> fill_all -> {tri,fill} -> clean(1e-10) -> fill_all ...
  C small    clean -> fill only loops <= 16 edges -> rounds -> clean(1e-10)
  D fillfirst fill_all -> clean(1e-10) -> merge -> clean -> rounds

Reports per pipeline: datablocks at nm == 0, total nm, total zero-area, total ngons,
vertex delta. Also the boundary-loop size histogram, to show what "small" really means.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f009_pipes.py
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = '/home/rhy/strata-fleet/tasks/oas-f009-gone-ids.txt'
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f009_pipes.json')
MERGE_T = 1e-4
DEGENERATE = 1e-12
ZA_T = 1e-10
SOLIDIFY_T = 1e-4
SPLIT_ROUNDS = 4
MAX_ROUNDS = 6
SMALL_LOOP = 16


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


def ngon_fill(bm, limit=None):
    n = 0
    for order in closed_boundary_loops(bm):
        if len(order) < 3:
            continue
        if limit is not None and len(order) > limit:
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


def fill_all(bm, has_sk, limit=None):
    h = holes_fill0(bm)
    s = 0
    ls = lone_sheets(bm)
    if ls and not has_sk:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
            s = len(ls)
        except Exception:
            pass
    return h, s, ngon_fill(bm, limit)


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


def rounds_loop(bm, has_sk, split=True):
    out = []
    for r in range(MAX_ROUNDS):
        if nm_of(bm) == 0 and count_ngons(bm) == 0:
            break
        triangulate_big(bm)
        sp = split_interior(bm) if (split and not has_sk) else 0
        if nm_of(bm):
            fill_all(bm, has_sk)
        out.append({'nm': nm_of(bm), 'ngons': count_ngons(bm), 'split': sp})
    return out


def pipe_A(bm, has_sk):
    clean(bm)
    fill_all(bm, has_sk)
    rec = rounds_loop(bm, has_sk)
    if count_za(bm) > 0 and nm_of(bm) == 0:
        alt = bm.copy()
        for _ in range(3):
            if count_za(alt) == 0:
                break
            clean(alt, ZA_T)
            fill_all(alt, has_sk)
            triangulate_big(alt)
        if nm_of(alt) == 0 and count_za(alt) < count_za(bm):
            bm.free()
            return alt, {'polish': True}
        alt.free()
    return bm, {'polish': False}


def pipe_B(bm, has_sk):
    clean(bm, ZA_T)
    fill_all(bm, has_sk)
    rec = rounds_loop(bm, has_sk)
    for _ in range(3):
        if count_za(bm) == 0:
            break
        clean(bm, ZA_T)
        if nm_of(bm):
            fill_all(bm, has_sk)
        triangulate_big(bm)
    return bm, {'rounds': rec}


def pipe_C(bm, has_sk):
    clean(bm)
    fill_all(bm, has_sk, limit=SMALL_LOOP)
    rec = rounds_loop(bm, has_sk)
    if nm_of(bm) == 0:
        clean(bm, ZA_T)
        if nm_of(bm):
            fill_all(bm, has_sk)
        triangulate_big(bm)
    return bm, {'rounds': rec}


def pipe_D(bm, has_sk):
    fill_all(bm, has_sk)
    clean(bm, ZA_T)
    if not has_sk:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
    clean(bm)
    rec = rounds_loop(bm, has_sk)
    return bm, {'rounds': rec}


PIPES = [('A', pipe_A), ('B', pipe_B), ('C', pipe_C), ('D', pipe_D)]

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
          'objects': {}, 'loops': {}, 'errors': []}
print('PIPES: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    has_sk = bool(me.shape_keys)
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts': len(me.vertices), 'faces': len(me.polygons)}

    raw = bmesh.new()
    raw.from_mesh(me)
    rec['raw'] = snap(raw)
    loops = closed_boundary_loops(raw)
    sizes = sorted((len(l) for l in loops), reverse=True)
    rec['loops'] = sizes[:8]
    rec['loop_total'] = len(loops)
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
        print('[%d/%d] %-46s raw %5d | ' % (gi + 1, len(groups), o0.name[:46],
                                            rec['raw']['nm'])
              + ' '.join('%s nm%5d za%5d' % (p, rec[p].get('nm', -1), rec[p].get('za', -1))
                         for p, _ in PIPES), flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

print('=== pipeline results over %d datablocks ===' % len(report['objects']), flush=True)
for p, _ in PIPES:
    zs = sum(1 for r in report['objects'].values() if r.get(p, {}).get('nm') == 0)
    tn = sum(r.get(p, {}).get('nm', 0) for r in report['objects'].values())
    tz = sum(r.get(p, {}).get('za', 0) for r in report['objects'].values())
    tg = sum(r.get(p, {}).get('ngons', 0) for r in report['objects'].values())
    tv = sum(r.get(p, {}).get('verts', 0) for r in report['objects'].values())
    errs = sum(1 for r in report['objects'].values() if r.get(p, {}).get('error'))
    print('%s: nm==0 %3d/%d  nm %6d  za %6d  ngons %6d  verts %8d  errors %d'
          % (p, zs, len(report['objects']), tn, tz, tg, tv, errs), flush=True)

raw_v = sum(r['raw']['verts'] for r in report['objects'].values())
raw_z = sum(r['raw']['za'] for r in report['objects'].values())
print('raw: verts %d  za %d' % (raw_v, raw_z), flush=True)

loop_hist = {}
for r in report['objects'].values():
    for s in r['loops']:
        loop_hist[s] = loop_hist.get(s, 0) + 1
print('boundary loop sizes (top 15):',
      sorted(loop_hist.items(), key=lambda kv: -kv[1])[:15], flush=True)
print('loops > %d edges: %d datablocks' % (SMALL_LOOP,
      sum(1 for r in report['objects'].values() if any(s > SMALL_LOOP for s in r['loops']))),
      flush=True)

for p, _ in PIPES:
    resid = sorted((n, r[p].get('nm', -1)) for n, r in report['objects'].items()
                   if r.get(p, {}).get('nm', 0) > 0)
    worst = sorted((n, r[p].get('za', 0)) for n, r in report['objects'].items())[-5:]
    print('%s residual %d; worst za: %s' % (p, len(resid), worst), flush=True)
print('done -> %s' % OUT, flush=True)