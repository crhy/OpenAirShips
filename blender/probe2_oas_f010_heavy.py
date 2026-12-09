"""oas-f010 READ-ONLY probe #2: pipeline variants for the 131 heavy datablocks.

Probe #1 measured: raw census 443,136 boundary / 4 wire / 373 interior; merge-first
(MCT) cannot clear (51k nm left, 47 datablocks keep open non-closed components); f009's
no-merge S pipeline clears 131/131 (nm 0, bbox growth <= 0.1 mm) but leaves za 56,715
and ngons 2,152 (fill byproducts). This probe measures the variants that decide the fix:

  A  S              control (clean -> fill -> conditional tri -> rounds while nm>0)
  B  S+tri+polish   A, then a guarded triangulate of every remaining >4-vert face
                    (adopt only when nm stays 0 AND za does not grow), then f009's
                    zero-area polish (clean@ZA_T + refill, adopt only when strictly better)
  C  merge+rounds   the task-literal merge route with S-style rounds:
                    merge@1e-4 -> clean -> fill -> rounds {tri -> split -> clean -> fill}
  D  S no solidify  A without the lone-sheet solidify (attributes the za source)

All on bmesh copies; the blend is never written.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe2_oas_f010_heavy.py
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = '/home/rhy/strata-fleet/tasks/oas-f010-gone-ids.txt'
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_heavy_probe2.json')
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


def fill_all(bm, has_sk, solidify=True):
    h = holes_fill0(bm)
    s = 0
    ls = lone_sheets(bm)
    if ls and solidify and not has_sk:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
            s = len(ls)
        except Exception:
            pass
    ng = ngon_fill(bm)
    return h, s, ng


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


def bbox(me):
    if not me.vertices:
        return None
    xs = [v.co[0] for v in me.vertices]
    ys = [v.co[1] for v in me.vertices]
    zs = [v.co[2] for v in me.vertices]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def bbox_growth(before, after):
    if before is None or after is None:
        return 0.0
    return max(max(after[i + 3] - before[i + 3], before[i] - after[i], 0.0)
               for i in range(3))


def snap(bm, bb0=None):
    s = {'nm': nm_of(bm), 'census': list(census(bm)), 'verts': len(bm.verts),
         'faces': len(bm.faces), 'ngons': count_ngons(bm), 'za': count_za(bm)}
    if bb0 is not None and bm.verts:
        xs = [v.co[0] for v in bm.verts]
        ys = [v.co[1] for v in bm.verts]
        zs = [v.co[2] for v in bm.verts]
        s['bbox_growth'] = round(bbox_growth(bb0, [min(xs), min(ys), min(zs),
                                                   max(xs), max(ys), max(zs)]), 6)
    return s


def pipe_A(bm, has_sk):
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
        sp = split_interior(bm)
        if nm_of(bm):
            fill_all(bm, has_sk)
        rounds.append({'round': r, 'tri': t, 'split': sp, 'nm': nm_of(bm)})
    return bm, {'tri_kept': tri_kept, 'rounds': rounds}


def za_polish(bm, has_sk):
    """f009's polish: clean@ZA_T + refill, adopted only when nm stays 0 and za drops."""
    if count_za(bm) == 0 or nm_of(bm) != 0:
        return bm, 0
    alt = bm.copy()
    pol = 0
    for _ in range(3):
        if count_za(alt) == 0:
            break
        clean(alt, ZA_T)
        fill_all(alt, has_sk)
        if count_ngons(alt) > 0:
            a2 = alt.copy()
            triangulate_big(a2)
            if nm_of(a2) == 0 and count_za(a2) <= count_za(alt):
                alt.free()
                alt = a2
            else:
                a2.free()
        pol += 1
    if nm_of(alt) == 0 and count_za(alt) < count_za(bm):
        bm.free()
        return alt, pol
    alt.free()
    return bm, 0


def pipe_B(bm, has_sk):
    bm, extra = pipe_A(bm, has_sk)
    # guarded final triangulation of every remaining >4-vert face (the task's mandate)
    tri_final = 0
    za0 = count_za(bm)
    if count_ngons(bm) > 0:
        alt = bm.copy()
        tri_final = triangulate_big(alt)
        if nm_of(alt) == 0 and count_za(alt) <= za0:
            bm.free()
            bm = alt
        else:
            alt.free()
            tri_final = 0
    bm, pol = za_polish(bm, has_sk)
    extra['tri_final'] = tri_final
    extra['polish_rounds'] = pol
    return bm, extra


def pipe_C(bm, has_sk):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
    clean(bm)
    fill_all(bm, has_sk)
    rounds = []
    for r in range(MAX_ROUNDS):
        if nm_of(bm) == 0:
            break
        t = triangulate_big(bm)
        sp = split_interior(bm)
        if nm_of(bm):
            fill_all(bm, has_sk)
        rounds.append({'round': r, 'tri': t, 'split': sp, 'nm': nm_of(bm)})
    return bm, {'rounds': rounds}


def pipe_D(bm, has_sk):
    clean(bm)
    fill_all(bm, has_sk, solidify=False)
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
        sp = split_interior(bm)
        if nm_of(bm):
            fill_all(bm, has_sk, solidify=False)
        rounds.append({'round': r, 'tri': t, 'split': sp, 'nm': nm_of(bm)})
    return bm, {'tri_kept': tri_kept, 'rounds': rounds}


PIPES = [('A', pipe_A), ('B', pipe_B), ('C', pipe_C), ('D', pipe_D)]

names = []
for ln in open(IDS):
    ln = ln.strip()
    if ln:
        names.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert len(names) == 133, len(names)
tset = set(names)

groups = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in tset:
        groups.setdefault(o.data.as_pointer(), []).append(o)
missing = [n for n in names if bpy.data.objects.get(n) is None
           or bpy.data.objects.get(n).type != 'MESH']
assert not missing, 'names not in the blend: %r' % missing[:5]

report = {'targets': len(names), 'unique_datablocks': len(groups), 'objects': {}}
print('HEAVY PROBE2: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    has_sk = bool(me.shape_keys)
    bb0 = bbox(me)
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts': len(me.vertices), 'faces': len(me.polygons),
           'object_names': [o.name for o in objs]}
    for pname, pfn in PIPES:
        bm = bmesh.new()
        bm.from_mesh(me)
        try:
            bm, extra = pfn(bm, has_sk)
            rec[pname] = snap(bm, bb0)
            rec[pname].update(extra)
        except Exception as e:
            rec[pname] = {'error': repr(e)}
        bm.free()
    report['objects'][o0.name] = rec
    if gi % 15 == 0:
        print('[%d/%d] %-44s ' % (gi + 1, len(groups), o0.name[:44])
              + ' '.join('%s nm%4d za%5d ng%4d' % (p, rec[p].get('nm', -1),
                          rec[p].get('za', -1), rec[p].get('ngons', -1))
                          for p, _ in PIPES), flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

db = list(report['objects'].values())
print('=== %d datablocks ===' % len(db), flush=True)
for k, _ in PIPES:
    have = [r for r in db if 'nm' in r[k]]
    nm0 = sum(1 for r in have if r[k]['nm'] == 0)
    print('%s: nm0 %3d/%3d | total nm %6d | ngons %6d | za %6d | max bbox+ %.4f'
          % (k, nm0, len(have), sum(r[k]['nm'] for r in have),
             sum(r[k].get('ngons', 0) for r in have),
             sum(r[k].get('za', 0) for r in have),
             max(r[k].get('bbox_growth', 0.0) for r in have)), flush=True)
resid = [(r['mesh'], r['B']['nm']) for r in db if r['B'].get('nm', 0) > 0]
print('B residual: %d %s' % (len(resid), resid[:10]), flush=True)
zaB = sorted(((r['mesh'], r['B']['za'], r['B']['ngons']) for r in db), key=lambda x: -x[1])
print('B top za:', [(m[:40], za, ng) for m, za, ng in zaB[:10]], flush=True)
print('done -> %s' % OUT, flush=True)