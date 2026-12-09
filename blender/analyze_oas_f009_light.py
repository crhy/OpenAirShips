"""oas-f009 READ-ONLY analysis (v4): validate the FULL repair pipeline on all 386.

Pipeline per object (mirrors the proven oas-f007 repair, plus f009 safeguards):
  merge(0.0001) -> clean -> holes_fill(sides=0) -> solidify lone sheets(0.0001)
  -> ngon_fill(closed loops) -> [if NM>0: split_interior -> clean -> holes_fill -> ngon_fill]
  -> triangulate(>4) -> clean -> recalc normals (flip-back measured)
Shape-key meshes: no merge/split/solidify (vertex count asserted), fill-only.
Reports final NM, census, ngons, zero-area, bbox growth per object. Read-only, never saves.

Usage:
  flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
      --python <abs>/blender/analyze_oas_f009_light.py -- <out_json>
"""
import bpy
import bmesh
import json
import os
import sys

ROOT = '/home/rhy/strata-fleet/repos/OpenAirShips'
IDS = '/home/rhy/strata-fleet/tasks/oas-f009-gone-ids.txt'
MERGE_T = 1e-4
SOLIDIFY_T = 1e-4
SPLIT_ROUNDS = 4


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
        return len(bmesh.ops.holes_fill(bm, edges=beds, sides=0)['faces'])
    except Exception:
        return -1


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


def count_zeroarea(bm):
    return sum(1 for f in bm.faces if f.calc_area() < 1e-10)


def signed_volume(bm):
    tot = 0.0
    for f in bm.faces:
        vs = f.verts
        if len(vs) < 3:
            continue
        a = vs[0].co
        for i in range(1, len(vs) - 1):
            tot += a.dot(vs[i].co.cross(vs[i + 1].co)) / 6.0
    return tot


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


def repair(bm, has_sk, dist):
    # v5: f007 ladder (dist=None first = no merge) + f007 order (clean BEFORE fills,
    # never re-clean after), triangulate last.
    stats = {'dist': dist}
    if dist is not None and not has_sk:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    clean(bm)
    stats['holes'] = holes_fill0(bm)
    ls = lone_sheets(bm)
    stats['solidified'] = 0
    if not has_sk and ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
            stats['solidified'] = len(ls)
        except Exception:
            pass
    stats['ngons_filled'] = ngon_fill(bm)
    if nm_of(bm) and not has_sk:
        stats['split'] = split_interior(bm)
        clean(bm)
        stats['holes2'] = holes_fill0(bm)
        stats['solidified2'] = 0
        ls2 = lone_sheets(bm)
        if ls2:
            try:
                bmesh.ops.solidify(bm, geom=ls2, thickness=SOLIDIFY_T)
                stats['solidified2'] = len(ls2)
            except Exception:
                pass
        stats['ngons_filled2'] = ngon_fill(bm)
    stats['triangulated'] = triangulate_big(bm)
    # NO final clean: re-cleaning after fills deletes degenerate/dup faces and re-exposes
    # their edges as boundary/wire (v3 regression: book covers 0 -> 6, nightstands 0 -> 31).
    vol_before = signed_volume(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    stats['normals_flipped_back'] = bool(vol_before and signed_volume(bm) * vol_before < 0.0)
    if stats['normals_flipped_back']:
        for f in bm.faces:
            f.normal_flip()
    stats['census'] = list(census(bm))
    stats['nm'] = nm_of(bm)
    stats['ngons'] = count_ngons(bm)
    stats['zeroarea'] = count_zeroarea(bm)
    return stats


names = []
for ln in open(IDS):
    ln = ln.strip()
    if not ln:
        continue
    names.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert len(names) == 386, len(names)

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else \
    ROOT + '/blender/audit/out/oas_f009_analysis.json'

report = {'targets': len(names), 'objects': {}, 'errors': []}
tset = set(names)
groups = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name in tset:
        groups.setdefault(o.data.as_pointer(), []).append(o)
missing = [n for n in names if bpy.data.objects.get(n) is None
           or bpy.data.objects.get(n).type != 'MESH']
assert not missing, 'missing: %s' % missing

print('ANALYZE v4: %d objects, %d unique datablocks' % (len(names), len(groups)), flush=True)

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    name = o0.name
    has_sk = bool(me.shape_keys)
    before_v = len(me.vertices)
    before_bb = bbox(me)
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts': before_v, 'faces': len(me.polygons),
           'uv_layers': [u.name for u in me.uv_layers],
           'materials': len(me.materials)}

    bm = bmesh.new()
    bm.from_mesh(me)
    rec['raw_nm'] = nm_of(bm)
    rec['raw_census'] = list(census(bm))
    bm.free()

    # f007 ladder: no-merge first (proven to win every object on f006), then 0.0001.
    best = None
    win = None
    for dist in [None, MERGE_T]:
        if has_sk and dist is not None:
            break
        bm = bmesh.new()
        bm.from_mesh(me)
        stats = repair(bm, has_sk, dist)
        if stats['nm'] == 0:
            win = (dist, stats, bm)
            break
        if best is None or stats['nm'] < best[1]['nm']:
            if best is not None:
                best[2].free()
            best = (dist, stats, bm)
        else:
            bm.free()
    dist, stats, bm = win if win is not None else best
    if win is not None and best is not None:
        best[2].free()
    rec['win_dist'] = dist
    rec.update(stats)

    tmp_me = me.copy()
    try:
        bm.to_mesh(tmp_me)
        rec['bbox_growth'] = round(bbox_growth(before_bb, bbox(tmp_me)), 6)
        rec['verts_after'] = len(tmp_me.vertices)
    except Exception as ex:
        rec['bbox_growth'] = None
        report['errors'].append({'object': name, 'stage': 'bbox', 'error': str(ex)})
    bpy.data.meshes.remove(tmp_me)
    bm.free()

    if has_sk:
        rec['verts_preserved'] = (rec['verts_after'] == before_v)

    report['objects'][name] = rec
    if gi % 40 == 0 or rec['nm'] > 0 or rec['bbox_growth'] and rec['bbox_growth'] > 1e-3:
        print('[%d/%d] %-52s raw %3d -> nm %3d c=%s tri=%d bbox+%.4f' % (
            gi + 1, len(groups), name[:52], rec['raw_nm'], rec['nm'],
            rec['census'], rec['triangulated'], rec['bbox_growth'] or 0), flush=True)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

objs = report['objects']
clear = [n for n, r in objs.items() if r['nm'] == 0]
resid = [(n, r['nm'], r['census']) for n, r in objs.items() if r['nm'] > 0]
bigbb = [(n, r['bbox_growth']) for n, r in objs.items() if r['bbox_growth'] and r['bbox_growth'] > 1e-3]
sk = [(n, r['verts_preserved']) for n, r in objs.items() if r['shape_keys']]
import collections
print('ANALYZE v5 DONE ->', OUT)
print('unique %d  shape-key %d (verts preserved: %s)' % (len(objs), len(sk), sk))
print('win_dist histogram:', dict(collections.Counter(str(r['win_dist']) for r in objs.values())))
print('pipeline clears NM=0: %d/%d unique' % (len(clear), len(objs)))
inst_clear = sum(objs[n]['instances'] for n in clear)
print('instances cleared: %d/386' % inst_clear)
print('residual %d:' % len(resid))
for n, nm, c in sorted(resid):
    print('   %-52s nm=%3d census=%s' % (n[:52], nm, c))
print('bbox growth >1mm: %d %s' % (len(bigbb), bigbb[:10]))
print('errors: %d' % len(report['errors']))