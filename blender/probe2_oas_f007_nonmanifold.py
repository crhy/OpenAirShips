"""oas-f007 probe 2: deep-dive into the 87 residual objects. READ-ONLY (never saves).

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/probe2_oas_f007_nonmanifold.py

For representative residual objects:
  1. boundary components with CORRECT degrees (vertex.index after index_update, not id())
  2. merge-distance ladder 0.0001 / 0.001 / 0.01 -> census at each (fresh bmesh each)
  3. lone-sheet detection (component whose faces are all boundary) + duplicate test
  4. interior-edge samples (coords, k, face normals) + split_edges effect
Writes blender/audit/out/oas_f007_probe2.json and prints a readable summary.
"""
import bpy, bmesh, json, os
from mathutils import Vector

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out'

REPS = [
    'Meadow - Dense fine grass blade clusters',
    'sofa_03',
    'ClassicNightstand_01',
    'Wailau - Waterfall 01',
    'wine_bottles_01_bordeaux',
    'wine_bottles_01_burgundy',
    'mantel_clock_01',
    'Dining - Chair E1 | dining_chair_02',
    'bar_chair_round_01',
    'Central Staircase - Main Spiral',
    'gaming_console',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Airship - Complete Exterior',
    'Central Staircase - Curved Segment A',
]
DISTANCES = [0.0001, 0.001, 0.01]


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


def components(bm):
    """Boundary-edge components with correct degrees. Returns list of dicts."""
    bm.verts.index_update()
    bm.edges.index_update()
    bm.faces.index_update()
    beds = [e for e in bm.edges if len(e.link_faces) == 1]
    if not beds:
        return []
    seen = set()
    out = []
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
        fseen = set()
        all_boundary = True
        for ed in comp:
            for v in ed.verts:
                deg[v.index] = deg.get(v.index, 0) + 1
            for f in ed.link_faces:
                fseen.add(f.index)
                if not all(len(e2.link_faces) == 1 for e2 in f.edges):
                    all_boundary = False
        faces = fseen
        open_ends = sum(1 for d in deg.values() if d == 1)
        out.append({'edges': len(comp), 'verts': len(deg), 'faces': len(faces),
                    'closed': open_ends == 0, 'open_ends': open_ends,
                    'all_boundary_faces': all_boundary})
    out.sort(key=lambda c: -c['edges'])
    return out


def ladder(o):
    me = o.data
    res = {}
    for d in DISTANCES:
        bm = bmesh.new()
        bm.from_mesh(me)
        v0 = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=d)
        merged = v0 - len(bm.verts)
        b, w, i = census(bm)
        res[str(d)] = {'merged': merged, 'b': b, 'w': w, 'i': i}
        bm.free()
    return res


def dup_test(o, dist):
    """Merge at dist, dedup/degen/loose, then duplicate every lone-sheet face in place."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bm.verts.index_update()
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
    b1, w1, i1 = census(bm)
    # duplicate faces that are lone sheets (all their edges boundary)
    targets = [f for f in bm.faces if len(f.verts) >= 3
               and all(len(e.link_faces) == 1 for e in f.edges)]
    dupn = 0
    for f in targets:
        bm.faces.new(list(f.verts))
        dupn += 1
    b2, w2, i2 = census(bm)
    bm.free()
    return {'after_clean_bwi': [b1, w1, i1], 'duplicated': dupn, 'after_dup_bwi': [b2, w2, i2]}


def interior_samples(o, dist, limit=6):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    samples = []
    for e in bm.edges:
        if len(e.link_faces) > 2:
            samples.append({
                'co': [round(c, 4) for c in ((e.verts[0].co + e.verts[1].co) / 2)],
                'k': len(e.link_faces),
                'face_areas': [round(f.calc_area(), 5) for f in e.link_faces],
                'face_norms': [[round(c, 2) for c in f.normal] for f in e.link_faces],
            })
            if len(samples) >= limit:
                break
    bm.free()
    return samples


def split_test(o, dist):
    """Merge, clean, then split every interior edge; census before/after."""
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    bm.verts.index_update()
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
    b1, w1, i1 = census(bm)
    interior = [e for e in bm.edges if len(e.link_faces) > 2]
    err = None
    try:
        if interior:
            bmesh.ops.split_edges(bm, edges=interior)
    except Exception as ex:
        err = str(ex)
    b2, w2, i2 = census(bm)
    bm.free()
    return {'before_bwi': [b1, w1, i1], 'interior_count': len(interior),
            'split_error': err, 'after_bwi': [b2, w2, i2]}


report = {}
for n in REPS:
    o = bpy.data.objects.get(n)
    if o is None:
        report[n] = {'error': 'missing'}
        continue
    rec = {'verts': len(o.data.vertices), 'faces': len(o.data.polygons),
           'ladder': ladder(o)}
    # component structure at 0.0001
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0001)
    comps = components(bm)
    closed = [c for c in comps if c['closed']]
    openc = [c for c in comps if not c['closed']]
    rec['components_at_0.0001'] = {
        'count': len(comps), 'closed': len(closed), 'open': len(openc),
        'closed_edges': sum(c['edges'] for c in closed),
        'open_edges': sum(c['edges'] for c in openc),
        'biggest': comps[0] if comps else None,
        'lone_sheet_comps': sum(1 for c in comps if c['all_boundary_faces']),
    }
    bm.free()
    rec['dup_test_0.0001'] = dup_test(o, 0.0001)
    rec['interior_samples'] = interior_samples(o, 0.0001)
    rec['split_test'] = split_test(o, 0.0001)
    report[n] = rec
    print('== %s' % n, flush=True)
    print('   ladder:', rec['ladder'])
    print('   comps:', rec['components_at_0.0001'])
    print('   dup_test:', rec['dup_test_0.0001'])
    print('   split:', rec['split_test'])
    for s in rec['interior_samples'][:3]:
        print('   interior:', s)

with open(os.path.join(OUT, 'oas_f007_probe2.json'), 'w') as fh:
    json.dump(report, fh, indent=1)
print('PROBE2 DONE')