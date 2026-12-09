"""oas-f010 READ-ONLY probe: the 133 HEAVY nonmanifold ids (>500 bad edges each, 454,733 total).

Measures every unique mesh datablock stage by stage, on bmesh copies only (never writes the
blend):
  raw            census (boundary/wire/interior), ngons, zero-area, boundary-loop size histogram
  M              + remove_doubles @ 1e-4 m (the task's merge ceiling; skipped for shape keys)
  MC             + clean (degenerate faces, wire edges, loose verts)
  MCT            + triangulate every face with >4 verts (the task's mandatory re-triangulation)
  MCT_fill_small + fill closed boundary loops with < 16 edges (the task's conservative fill)
  MCT_fill_all   + fill every closed boundary loop (comparison only)
  S              f009's no-merge pipeline (clean -> fill -> conditional tri -> rounds while nm>0)
Also reports per datablock: instances, datablock users, shape keys, materials, UV layers,
verts/faces, bbox growth per stage. The fix script is chosen from these numbers.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python /home/rhy/strata-fleet/repos/OpenAirShips/blender/probe_oas_f010_heavy.py
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = '/home/rhy/strata-fleet/tasks/oas-f010-gone-ids.txt'
OUT = os.path.join(HERE, 'audit', 'out', 'oas_f010_heavy_probe.json')
MERGE_T = 1e-4
DEGENERATE = 1e-12
ZA_T = 1e-10
SOLIDIFY_T = 1e-4
SMALL_LOOP = 16          # the task's "< ~16 edges" conservative fill ceiling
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


def boundary_loops(bm):
    """Return (closed_loops, open_components): closed loops as ordered vert lists,
    plus a size histogram of boundary-edge components that are NOT simple closed loops."""
    bm.verts.index_update()
    bm.edges.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    seen = set()
    loops = []
    open_sizes = []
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
            open_sizes.append(len(comp))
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
    return loops, open_sizes


def loop_hist(loops):
    h = {}
    for order in loops:
        n = len(order)
        h[n] = h.get(n, 0) + 1
    return h


def ngon_fill(bm, limit=None):
    n = 0
    for order in closed(bm, limit):
        if len(order) < 3:
            continue
        try:
            bm.faces.new(order)
            n += 1
        except Exception:
            pass
    return n


def closed(bm, limit=None):
    loops, _ = boundary_loops(bm)
    if limit is not None:
        loops = [o for o in loops if len(o) < limit]
    return loops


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
    loops, open_sizes = boundary_loops(bm)
    s = {'nm': nm_of(bm), 'census': list(census(bm)), 'verts': len(bm.verts),
         'faces': len(bm.faces), 'ngons': count_ngons(bm), 'za': count_za(bm),
         'loops': loop_hist(loops), 'open_comps': open_sizes[:20],
         'n_open': len(open_sizes)}
    if bb0 is not None:
        xs = [v.co[0] for v in bm.verts]
        ys = [v.co[1] for v in bm.verts]
        zs = [v.co[2] for v in bm.verts]
        if xs:
            s['bbox_growth'] = round(bbox_growth(bb0, [min(xs), min(ys), min(zs),
                                                       max(xs), max(ys), max(zs)]), 6)
    return s


def pipe_S(bm, has_sk):
    """f009's measured pipeline, no merge."""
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

report = {'targets': len(names), 'unique_datablocks': len(groups),
           'objects': {}, 'errors': []}
print('HEAVY PROBE: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    has_sk = bool(me.shape_keys)
    bb0 = bbox(me)
    rec = {'mesh': me.name, 'instances': len(objs), 'users': me.users,
           'shape_keys': has_sk, 'materials': len(me.materials),
           'uv_layers': [u.name for u in me.uv_layers],
           'verts': len(me.vertices), 'faces': len(me.polygons),
           'object_names': [o.name for o in objs]}
    stages = {}

    bm = bmesh.new()
    bm.from_mesh(me)
    stages['raw'] = snap(bm, bb0)
    bm.free()

    if not has_sk:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
        stages['M'] = snap(bm, bb0)
        clean(bm)
        stages['MC'] = snap(bm, bb0)
        tri = triangulate_big(bm)
        stages['MCT'] = snap(bm, bb0)
        stages['MCT']['triangulated'] = tri
        # conservative small-loop fill on a copy
        alt = bm.copy()
        h = holes_fill0(alt)
        ng = ngon_fill(alt, SMALL_LOOP)
        stages['MCT_fill_small'] = snap(alt, bb0)
        stages['MCT_fill_small']['holes'] = h
        stages['MCT_fill_small']['ngons_filled'] = ng
        alt.free()
        # fill-everything comparison
        alt = bm.copy()
        h = holes_fill0(alt)
        ng = ngon_fill(alt)
        stages['MCT_fill_all'] = snap(alt, bb0)
        stages['MCT_fill_all']['holes'] = h
        stages['MCT_fill_all']['ngons_filled'] = ng
        alt.free()
        bm.free()

    bm = bmesh.new()
    bm.from_mesh(me)
    try:
        bm, extra = pipe_S(bm, has_sk)
        stages['S'] = snap(bm, bb0)
        stages['S'].update(extra)
    except Exception as e:
        stages['S'] = {'error': repr(e)}
    bm.free()

    rec['stages'] = stages
    report['objects'][o0.name] = rec
    if gi % 10 == 0:
        line = '[%d/%d] %-46s v%6d f%6d raw nm%5d b%5d w%4d i%5d' % (
            gi + 1, len(groups), o0.name[:46], rec['verts'], rec['faces'],
            stages['raw']['nm'], stages['raw']['census'][0],
            stages['raw']['census'][1], stages['raw']['census'][2])
        if 'MCT' in stages:
            line += ' | M nm%5d MC nm%5d MCT nm%5d ng%4d | S nm%4d' % (
                stages['M']['nm'], stages['MC']['nm'], stages['MCT']['nm'],
                stages['MCT']['ngons'], stages['S'].get('nm', -1))
        print(line, flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

# ---- summary ---------------------------------------------------------------
db = list(report['objects'].values())
print('=== %d datablocks / %d objects ===' % (len(db), sum(r['instances'] for r in db)), flush=True)
for k in ('raw', 'M', 'MC', 'MCT', 'MCT_fill_small', 'MCT_fill_all', 'S'):
    have = [r for r in db if k in r['stages'] and 'nm' in r['stages'][k]]
    if not have:
        continue
    nm0 = sum(1 for r in have if r['stages'][k]['nm'] == 0)
    tot = sum(r['stages'][k]['nm'] for r in have)
    ng = sum(r['stages'][k]['ngons'] for r in have)
    za = sum(r['stages'][k]['za'] for r in have)
    bg = max(r['stages'][k].get('bbox_growth', 0.0) for r in have)
    print('%-14s nm0 %3d/%3d db | total nm %6d | ngons %6d | za %6d | max bbox+ %.4f'
          % (k, nm0, len(have), tot, ng, za, bg), flush=True)
resid = [(r['mesh'], r['stages']['MCT']['nm'], r['stages']['MCT']['census'])
         for r in db if 'MCT' in r['stages'] and r['stages']['MCT']['nm'] > 0]
print('MCT residual %d datablocks:' % len(resid), flush=True)
for m, nm, c in resid[:25]:
    print('   %-46s nm%5d census=%s' % (m[:46], nm, c), flush=True)
small_big = [(r['mesh'], r['stages']['MCT_fill_small']['nm'], r['stages']['MCT_fill_small']['loops'])
             for r in db if 'MCT_fill_small' in r['stages'] and r['stages']['MCT_fill_small']['nm'] > 0]
print('after small-loop fill, still non-zero: %d' % len(small_big), flush=True)
for m, nm, l in small_big[:25]:
    print('   %-46s nm%5d loops=%s' % (m[:46], nm, l), flush=True)
print('done -> %s' % OUT, flush=True)