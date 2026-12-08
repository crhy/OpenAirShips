"""oas-f007: clear the 519 nonmanifold findings in the AirShip scene.

Run ONCE from CURRENT (the post-oas-f006 master); re-running from the output is refused:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f007_nonmanifold.py

The audit counts an edge as nonmanifold when len(edge.link_faces) != 2 (ue_ready_audit.py:87),
so three families have to go: boundary edges (1 face), wire edges (0 faces) and interior edges
(>2 faces). Probes oas_f007_probe3..6 measured which bmesh op clears which family:

  merge by distance   closes near-coincident verts, turning interior edges into boundary ones
  clean               drops degenerate/duplicate faces, wires and loose verts
  holes_fill(sides=0) + ngon_fill(closed loops)   close single-edge boundary loops
  solidify(0.0001)    gives lone sheets (grass, leaves) a closed shell
  split_interior      the last resort: splitting an interior edge makes it a boundary edge,
                      which the fill then closes - probe6 reached NM=0 on the hull, ArmChair_01,
                      gaming_console and Aya this way, where no merge distance alone got there

Every mesh is repaired once per unique datablock. A distance ladder runs from 0.0001 m up to
0.05 m and stops at the first distance that reaches NM=0, so objects that only need a tiny
merge are never over-merged (probe5 showed 0.01 m wrecks the hull: NM 157 -> 1497). Fills only
ever use vertices the mesh already has, so no fill can land outside the object's own bounds;
the bbox growth is measured and reported anyway. Normals are made consistent last, once the
mesh is manifold, but the mesh's original global orientation is preserved: recalc_face_normals
orients an open sheet by a volume heuristic and would invert 'Meandering meadow knolls - tile
path reveal', whose SOLIDIFY(0.045) modifier then extrudes the wrong way and drops the terrain
45 mm - see the normals_flipped_back flag per object in the report.

Materials and BOTH UV layers ride through the bmesh round trip untouched (verified: holes_fill
keeps every loop's UV in both layers); the script asserts the layer names and material count
are identical before and after each swap.

Saves next to CURRENT as "AirShip - oas-f007 nonmanifold.blend" (never overwrites the master)
and points blender/CURRENT at it.
"""
import bpy
import bmesh
import json
import os

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
OUT_BLEND = ROOT + 'AirShip - oas-f007 nonmanifold.blend'
REPORT = ROOT + 'recovery_review/oas_f007_nonmanifold.json'
CURRENT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/CURRENT'
IDS = '/home/rhy/strata-fleet/tasks/oas-f007-gone-ids.txt'

# probe5/probe6 ladder: smallest merge first, stop at the first distance that reaches NM=0
DISTS = [None, 1e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 5e-2]
SOLIDIFY_T = 0.0001          # 0.1 mm - lone sheets only, far inside FLOAT_GAP
SPLIT_ROUNDS = 4
BBOX_TOL = 1e-3              # 1 mm: report growth beyond this as a deviation


# ---- topology helpers -------------------------------------------------------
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
    """Boundary edges grouped into loops whose every vertex has degree 2."""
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


def fill_solidify_ngon(bm, solidify=True):
    holes = holes_fill0(bm)
    ls = lone_sheets(bm)
    solid = 0
    if solidify and ls:
        try:
            bmesh.ops.solidify(bm, geom=ls, thickness=SOLIDIFY_T)
            solid = len(ls)
        except Exception:
            pass
    return holes, solid, ngon_fill(bm)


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


def repair(bm, dist, solidify=True, split=True):
    """One ladder rung. Returns (nm, stats)."""
    merged = 0
    if dist is not None:
        before = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
        merged = before - len(bm.verts)
    clean(bm)
    holes, solid, ngons = fill_solidify_ngon(bm, solidify=solidify)
    stats = {'merged_verts': merged, 'holes': holes, 'solidified': solid, 'ngons': ngons}
    if split and nm_of(bm):
        stats['split'] = split_interior(bm)
        clean(bm)
        fill_solidify_ngon(bm, solidify=solidify)
    stats['census'] = census(bm)
    stats['nm'] = nm_of(bm)
    return stats['nm'], stats


def bbox(me):
    if not me.vertices:
        return None
    xs = [v.co[0] for v in me.vertices]
    ys = [v.co[1] for v in me.vertices]
    zs = [v.co[2] for v in me.vertices]
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def signed_volume(bm):
    """Fan-triangulated signed volume. Only its SIGN is used, as an orientation signature.

    recalc_face_normals orients a mesh by a volume heuristic, which is meaningless for an
    open sheet: it picks whichever direction is consistent, not the direction the author
    set. Two passes over the same mesh before and after the recalc tell us whether that
    choice inverted the whole mesh.
    """
    tot = 0.0
    for f in bm.faces:
        vs = f.verts
        if len(vs) < 3:
            continue
        a = vs[0].co
        for i in range(1, len(vs) - 1):
            tot += a.dot(vs[i].co.cross(vs[i + 1].co)) / 6.0
    return tot


def bbox_growth(before, after):
    """Largest outward expansion of the object's own bounds, in metres.

    before/after are [minx, miny, minz, maxx, maxy, maxz]. Expansion on an axis is
    how far a side moved OUTWARD: the max side grew by after[i+3] - before[i+3], the
    min side grew by before[i] - after[i]. Comparing after[i] - before[i] instead would
    measure shrinkage, which clean() produces whenever it drops loose geometry.
    """
    if before is None or after is None:
        return 0.0
    return max(max(after[i + 3] - before[i + 3], before[i] - after[i], 0.0)
               for i in range(3))


# ---- targets ----------------------------------------------------------------
names = []
for ln in open(IDS):
    ln = ln.strip()
    if not ln:
        continue
    # the file stores gate ids "<check>:<object>"; the object name is what bpy.data.objects wants
    names.append(ln.split(':', 1)[1] if ln.startswith('nonmanifold:') else ln)
assert names, 'no ids read from %s' % IDS
targets = []
missing = []
for n in names:
    o = bpy.data.objects.get(n)
    if o is None or o.type != 'MESH':
        missing.append(n)
    else:
        targets.append(o)
assert not missing, 'targets missing from the scene: %s' % missing
assert len(targets) == 519, len(targets)

cur = open(CURRENT).read().strip()
assert cur != OUT_BLEND, 'CURRENT already points at the output - refusing to re-run'

tset = set(names)

# copy-on-write: only if a datablock is shared with an object OUTSIDE the 519 list
copied = []
for o in targets:
    me = o.data
    outsiders = [u.name for u in bpy.data.objects
                 if u.type == 'MESH' and u.data is me and u.name not in tset]
    if outsiders:
        me = me.copy()
        o.data = me
        copied.append({'object': o.name, 'mesh': me.name, 'outsiders': outsiders})

# group by unique datablock - every mesh is repaired exactly once
groups = {}
for o in targets:
    groups.setdefault(o.data.as_pointer(), []).append(o)

report = {'targets': len(targets), 'unique_meshes': len(groups),
          'shared_mesh_copies': copied, 'objects': {}, 'ladder_wins': {},
          'residual': [], 'errors': []}

for gi, (ptr, objs) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].name)):
    o0 = objs[0]
    me = o0.data
    name = o0.name
    before_bb = bbox(me)
    before_uvs = [u.name for u in me.uv_layers]
    before_mats = [m.name if m else None for m in me.materials]
    before_v = len(me.vertices)
    before_f = len(me.polygons)

    # Shape-key meshes (the two horse statues) must keep their vertex count: merge,
    # split and solidify all add/remove verts and would desync the key blocks. They
    # are closed by fills alone (census 90 boundary, 0 interior, 0 lone sheets), so
    # they get the no-merge / no-solidify / no-split path and the count is asserted.
    has_sk = bool(me.shape_keys)

    probe = bmesh.new()
    probe.from_mesh(me)
    raw_nm = nm_of(probe)
    probe.free()

    best = None            # (dist, stats, bm) with the lowest nm seen
    win = None             # (dist, stats, bm) at the first distance that reaches NM=0
    for dist in DISTS:
        if has_sk and dist is not None:
            break
        bm = bmesh.new()
        bm.from_mesh(me)
        nm, stats = repair(bm, dist, solidify=not has_sk, split=not has_sk)
        if nm == 0:
            win = (dist, stats, bm)
            break
        if best is None or nm < best[1]['nm']:
            if best is not None:
                best[2].free()
            best = (dist, stats, bm)
        else:
            bm.free()

    if win is not None:
        dist, stats, bm = win
        if best is not None:
            best[2].free()
    else:
        dist, stats, bm = best

    # normals consistent, once topology is final - but the author's orientation is kept.
    # Measured on the pre-f007 master: 'Meandering meadow knolls - tile path reveal' is an
    # open sheet with signed volume -1927.8 carrying SUBSURF + SOLIDIFY(0.045) + BEVEL.
    # recalc_face_normals inverted it, the solidify then extruded 0.045 m the other way,
    # the terrain dropped 45 mm, and the fresh audit reported 12 new major (orchard trees
    # floating 0.045-0.061 m) plus 5 new critical (interpenetration with the same terrain).
    # Flipping the whole mesh back when the global orientation inverted keeps locally
    # inconsistent normals fixed without moving any modifier-driven surface.
    vol_before = signed_volume(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    flipped_back = False
    if vol_before and signed_volume(bm) * vol_before < 0.0:
        for f in bm.faces:
            f.normal_flip()
        flipped_back = True
    final_nm = nm_of(bm)

    try:
        bm.to_mesh(me)
    except Exception as ex:
        report['errors'].append({'object': name, 'stage': 'to_mesh', 'error': str(ex)})
        bm.free()
        continue
    bm.free()
    me.update()

    if has_sk:
        assert len(me.vertices) == before_v, \
            'shape-key mesh %s changed vertex count %d -> %d' % (name, before_v, len(me.vertices))
        assert me.shape_keys is not None, 'shape keys lost on %s' % name

    after_uvs = [u.name for u in me.uv_layers]
    after_mats = [m.name if m else None for m in me.materials]
    assert after_uvs == before_uvs, 'UV layers changed on %s: %s -> %s' % (name, before_uvs, after_uvs)
    assert len(after_uvs) == 2, 'object %s has %d UV layers' % (name, len(after_uvs))
    assert after_mats == before_mats, 'materials changed on %s' % name

    after_bb = bbox(me)
    growth = bbox_growth(before_bb, after_bb)

    report['objects'][name] = {
        'mesh': me.name, 'instances': len(objs),
        'verts': [before_v, len(me.vertices)], 'faces': [before_f, len(me.polygons)],
        'raw_nm': raw_nm, 'final_nm': final_nm,
        'dist': dist, 'stats': stats, 'bbox_growth': round(growth, 6),
        'normals_flipped_back': flipped_back,
        'uv_layers': after_uvs, 'materials': len(after_mats),
    }
    report['ladder_wins'][name] = dist
    if final_nm:
        report['residual'].append({'object': name, 'nm': final_nm, 'census': stats['census']})
    if growth > BBOX_TOL:
        report.setdefault('bbox_deviations', []).append(
            {'object': name, 'growth': round(growth, 6)})

    if gi % 25 == 0 or final_nm:
        print('[%d/%d] %-60s nm %d -> %d  dist=%s' % (
            gi + 1, len(groups), name[:60], raw_nm, final_nm, dist), flush=True)

assert len(report['objects']) == len(groups), 'not every mesh was repaired'

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as fh:
    json.dump(report, fh, indent=1)

fixed = sum(1 for v in report['objects'].values() if v['final_nm'] == 0)
print('FIX OK ->', OUT_BLEND)
print('objects: %d  unique meshes: %d  fixed: %d  residual: %d  copies: %d' % (
    len(targets), len(groups), fixed, len(report['residual']), len(copied)))
print('REPORT ->', REPORT)