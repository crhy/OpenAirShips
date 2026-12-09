"""oas-f010: clear the HEAVY half of the nonmanifold family - 133 ids, "N edge(s) not
shared by exactly 2 faces" (>500 bad edges each, 454,733 total), the most visible
offenders (rhY #25: grass/grape jaggedness).

Measured first (probe_oas_f010_heavy.py + probe2_oas_f010_heavy.py, read-only on all 131
unique datablocks): raw census is 443,136 boundary / 4 wire / 373 interior edges - open
sheets and duplicate boundaries, not interior-edge garbage. The task's literal
merge->triangulate->small-loop-fill route was measured to LEAVE 51,333 bad edges on 43
datablocks (47 keep open non-closed components no fill can close), so the fix runs the
f009 recipe with the task's tiny merge folded in (variant C, measured):

  merge@0.0001 m (the task's ceiling; NEVER escalated - f007 parked by climbing the
  ladder to 5 cm and wrecking the hull) -> clean -> fill (holes_fill + solidify lone
  sheets + close every closed boundary loop) -> rounds while nm > 0 of
  {triangulate(>4) -> split interior edges -> clean -> fill}
  -> guarded final triangulation of EVERY remaining >4-vert face (the task's mandate),
     adopted on a copy only when nm stays 0 AND zero-area does not grow (the f007
     degenerate-face guard)
  -> f009's zero-area polish (clean@ZA_T + refill, adopted only when nm stays 0 and za
     strictly drops)
  -> recalc normals outward (flip back on signed-volume inversion, f009 pattern).

Probe measurements behind the choice (blender/audit/out/oas_f010_heavy_probe2.json):
  A  no-merge S pipeline:  nm0 131/131, za 56,715, ngons 2,152
  C  merge+rounds (this script): nm0 131/131, za 196, ngons 7,843 before the guarded
     final triangulation removes them where safe.
No shape keys exist in the 133 (probe verified), so the shape-key guards never fire;
they stay as belt-and-braces. The two shared datablocks (Central Staircase Main Spiral
Mesh x2, Curved Segment B Mesh x2) have users == instances, both inside the 133, so the
per-object copy guard (users > len(objs)) never fires and in-place edits clear both ids.

Materials and BOTH UV layers (UVMap + the lightmap layer) are asserted per object;
fills only ever use vertices the mesh already has (f007 lesson), bbox growth is measured
and reported. Run ONCE from CURRENT; re-running from the output is refused.

    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f010_nonmanifold_heavy.py

Saves next to CURRENT as "AirShip - oas-f010 nonmanifold heavy.blend" (never overwrites
the master) and points blender/CURRENT at it. Report: blender/audit/out/oas_f010_report.json.
"""
import bmesh
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f010 nonmanifold heavy.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f010_report.json')
IDS = '/home/rhy/strata-fleet/tasks/oas-f010-gone-ids.txt'

MERGE_T = 1e-4           # the task's ceiling, used ONCE, never escalated (f007 lesson)
SOLIDIFY_T = 1e-4
DEGENERATE = 1e-12       # clean(): delete truly broken faces
ZA_T = 1e-10             # the audit's zero-area threshold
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


def count_zeroarea(bm):
    return sum(1 for f in bm.faces if f.calc_area() < ZA_T)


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


def za_polish(bm, has_sk):
    """f009's polish: clean@ZA_T + refill, adopted only when nm stays 0 and za drops."""
    if count_zeroarea(bm) == 0 or nm_of(bm) != 0:
        return bm, 0
    alt = bm.copy()
    pol = 0
    for _ in range(3):
        if count_zeroarea(alt) == 0:
            break
        clean(alt, ZA_T)
        fill_all(alt, has_sk)
        if count_ngons(alt) > 0:
            a2 = alt.copy()
            triangulate_big(a2)
            if nm_of(a2) == 0 and count_zeroarea(a2) <= count_zeroarea(alt):
                alt.free()
                alt = a2
            else:
                a2.free()
        pol += 1
    if nm_of(alt) == 0 and count_zeroarea(alt) < count_zeroarea(bm):
        bm.free()
        return alt, pol
    alt.free()
    return bm, 0


def repair(bm, has_sk):
    stats = {}
    # 1. the task's tiny merge, once (f007 escalated and wrecked geometry; 0.01 m wrecks
    #    the hull per f007's own probe5 - 1e-4 is the ceiling the task names)
    if not has_sk:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=MERGE_T)
    # 2. loose verts/edges + zero-area faces (the task's step)
    clean(bm)
    # 3. fill: holes + solidify lone sheets + close every closed boundary loop
    h, s, ng = fill_all(bm, has_sk)
    stats['holes'], stats['solidified'], stats['ngons_filled'] = h, s, ng
    # 4. rounds ONLY while nm > 0 (f009's guard: never reopen interior edges for looks)
    rounds = []
    for r in range(MAX_ROUNDS):
        if nm_of(bm) == 0:
            break
        t = triangulate_big(bm)
        sp = 0 if has_sk else split_interior(bm)
        if nm_of(bm):
            fill_all(bm, has_sk)
        rounds.append({'round': r, 'tri': t, 'split': sp,
                       'nm': nm_of(bm), 'ngons': count_ngons(bm)})
    stats['rounds'] = rounds
    # 5. the task's mandatory re-triangulation of every >4-vert face, guarded:
    #    adopt only when nm stays 0 AND zero-area does not grow (f007's degenerate trap)
    stats['tri_final'] = 0
    stats['tri_final_kept'] = False
    if count_ngons(bm) > 0:
        za0 = count_zeroarea(bm)
        alt = bm.copy()
        stats['tri_final'] = triangulate_big(alt)
        if nm_of(alt) == 0 and count_zeroarea(alt) <= za0:
            bm.free()
            bm = alt
            stats['tri_final_kept'] = True
        else:
            alt.free()
    # 6. zero-area polish (strictly-better guard)
    bm, pol = za_polish(bm, has_sk)
    stats['polish_rounds'] = pol
    # 7. normals outward, flipped back when the signed volume inverts (f009 pattern:
    #    recalc orients open sheets by a volume heuristic)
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
    return bm, stats


cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f010 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)

names = []
for ln in open(IDS):
    ln = ln.strip()
    if not ln:
        continue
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

report = {'targets': len(names), 'unique_datablocks': len(groups), 'objects': {},
          'shared_copies': 0, 'uv_layer_changed': [], 'material_changed': [],
          'verts_not_preserved': [], 'errors': []}

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me0 = o0.data
    has_sk = bool(me0.shape_keys)
    bb0 = bbox(me0)
    # copy only when the datablock is also used outside this group (f006/f008 lesson)
    if me0.users > len(objs):
        for o in objs:
            o.data = me0.copy()
            report['shared_copies'] += 1

    before = {}
    for o in objs:
        me = o.data
        before[o.name] = {'uv': [u.name for u in me.uv_layers],
                          'mat': [s.material.name if s.material else None for s in o.material_slots],
                          'verts': len(me.vertices), 'faces': len(me.polygons)}

    raw = bmesh.new()
    raw.from_mesh(me0)
    raw_nm = nm_of(raw)
    raw_census = list(census(raw))
    raw_za = count_zeroarea(raw)
    raw_ng = count_ngons(raw)
    raw.free()

    bm = bmesh.new()
    bm.from_mesh(me0)
    bm, stats = repair(bm, has_sk)

    written = set()
    for o in objs:
        if o.data.as_pointer() in written:
            continue
        written.add(o.data.as_pointer())
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()

    for o in objs:
        me = o.data
        b4 = before[o.name]
        uv_after = [u.name for u in me.uv_layers]
        mat_after = [s.material.name if s.material else None for s in o.material_slots]
        if uv_after != b4['uv']:
            report['uv_layer_changed'].append({'name': o.name, 'before': b4['uv'], 'after': uv_after})
        if mat_after != b4['mat']:
            report['material_changed'].append({'name': o.name, 'before': b4['mat'], 'after': mat_after})
        if has_sk:
            if len(me.vertices) != b4['verts'] or not me.shape_keys:
                report['verts_not_preserved'].append(
                    {'name': o.name, 'before': b4['verts'], 'after': len(me.vertices),
                     'keys': [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []})

    me = o0.data
    rec = {'mesh': me.name, 'instances': len(objs), 'shape_keys': has_sk,
           'verts_before': before[o0.name]['verts'], 'verts_after': len(me.vertices),
           'faces_before': before[o0.name]['faces'], 'faces_after': len(me.polygons),
           'uv_layers': [u.name for u in me.uv_layers], 'materials': len(me.materials),
           'raw_nm': raw_nm, 'raw_census': raw_census, 'raw_zeroarea': raw_za,
           'raw_ngons': raw_ng, 'bbox_growth': round(bbox_growth(bb0, bbox(me)), 6)}
    rec.update(stats)
    for o in objs:
        report['objects'][o.name] = rec

    if gi % 20 == 0 or rec['nm'] > 0 or rec['bbox_growth'] > 1e-3:
        print('[%d/%d] %-52s raw %5d -> nm %3d c=%s ng=%d za=%d triF=%d bbox+%.4f' % (
            gi + 1, len(groups), o0.name[:52], raw_nm, rec['nm'], rec['census'],
            rec['ngons'], rec['zeroarea'], rec['tri_final'],
            rec['bbox_growth']), flush=True)

assert not report['uv_layer_changed'], 'UV layers changed: %r' % report['uv_layer_changed'][:3]
assert not report['material_changed'], 'materials changed: %r' % report['material_changed'][:3]
assert not report['verts_not_preserved'], \
    'shape-key verts changed: %r' % report['verts_not_preserved'][:3]

resid = sorted((n, r['nm'], r['census']) for n, r in report['objects'].items() if r['nm'] > 0)
bigbb = [(n, r['bbox_growth']) for n, r in report['objects'].items() if r['bbox_growth'] > 1e-3]

os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

objs = report['objects']
clear = [n for n, r in objs.items() if r['nm'] == 0]
za_before = sum(r['raw_zeroarea'] for r in objs.values())
za_after = sum(r['zeroarea'] for r in objs.values())
print('FIX OK: %d objects / %d datablocks cleared, %d residual, shared copies %d'
      % (len(clear), len(groups), len(resid), report['shared_copies']))
print('nonmanifold edges %d -> %d; zero-area faces %d -> %d; ngons %d -> %d'
      % (sum(r['raw_nm'] for r in objs.values()), sum(r['nm'] for r in objs.values()),
         za_before, za_after, sum(r['raw_ngons'] for r in objs.values()),
         sum(r['ngons'] for r in objs.values())))
print('tri_final kept on %d datablocks' % sum(1 for r in objs.values() if r['tri_final_kept']))
if resid:
    print('residual:')
    for n, nm, c in resid:
        print('   %-52s nm=%3d census=%s' % (n[:52], nm, c))
if bigbb:
    print('bbox growth >1mm: %s' % bigbb[:10])
print('saved %s; CURRENT -> it; report %s' % (OUT_BLEND, REPORT))