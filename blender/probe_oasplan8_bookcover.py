"""oas-plan round 8 READ-ONLY probe: sliver-targeted edge collapse vs the book-cover
zero-area slivers. Never saves the blend. Loads CURRENT via flatpak -b.

Round 7 rejected dissolve_degenerate for the 55 book covers: they need dist=1e-3 to
reach za=0, and that over-dissolves 225-267 verts per object (30-37% of the mesh).
This probe tests a targeted alternative: collapse ONLY the edges that belong to
zero-area faces (iteratively), then delete remaining zero-area faces and isolated
geometry. Measures per object with the audit's exact formulas (base mesh):
  za  = faces with area < 1e-10
  nm  = bmesh edges with len(link_faces) != 2
  loose_v = verts with no link_faces
Writeback-verified: the candidate bmesh is written to a temp mesh and re-measured.
Verdict per object: 'clear-surgical' (za=0, nm unchanged, loose unchanged, small
vert delta), 'clear-overshoot' (za=0 but big vert delta), 'not-clear' (za>0 left).
"""
import bpy, bmesh, json, re

OUT = '/home/rhy/strata-fleet/repos/OpenAirShips/blender/audit/out/oasplan8_probe.json'
ZA_T = 1e-10
CAP = 12

def measure_mesh(me):
    za = sum(1 for p in me.polygons if p.area < ZA_T)
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    nv = len(bm.verts)
    bm.free()
    return za, nm, lv, nv

def targeted_collapse(me):
    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(CAP):
        edges = set()
        for f in bm.faces:
            if f.calc_area() < ZA_T and f.edges:
                edges.add(min(f.edges, key=lambda e: e.calc_length()))
        if not edges:
            break
        bmesh.ops.collapse(bm, edges=list(edges))
    bad = [f for f in bm.faces if f.calc_area() < ZA_T]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')
    lv = [v for v in bm.verts if not v.link_faces]
    if lv:
        bmesh.ops.delete(bm, geom=lv, context='VERTS')
    le = [e for e in bm.edges if not e.link_faces]
    if le:
        bmesh.ops.delete(bm, geom=le, context='EDGES')
    return bm

results = []
seen_meshes = {}
for obj in bpy.data.objects:
    if obj.type != 'MESH':
        continue
    name = obj.name
    if not re.search(r'book_hardcover|catalogue_hardcover|book_softcover', name):
        continue
    me = obj.data
    za0, nm0, lv0, nv0 = measure_mesh(me)
    if za0 == 0:
        continue
    key = me.as_pointer()
    if key in seen_meshes:
        rec = dict(seen_meshes[key])
        rec['object'] = name
        rec['note'] = 'shared mesh, verdict of first placement'
        results.append(rec)
        continue
    bm = targeted_collapse(me)
    tmp = bpy.data.meshes.new('oasplan8_tmp')
    bm.to_mesh(tmp)
    bm.free()
    za1, nm1, lv1, nv1 = measure_mesh(tmp)
    bpy.data.meshes.remove(tmp)
    delta = nv1 - nv0
    if za1 == 0 and nm1 == nm0 and lv1 == lv0:
        verdict = 'clear-surgical' if abs(delta) <= 25 else 'clear-overshoot'
    elif za1 == 0:
        verdict = 'clear-but-geometry-changed'
    else:
        verdict = 'not-clear'
    rec = {'object': name, 'mesh': me.name, 'za_before': za0, 'za_after': za1,
           'nm_before': nm0, 'nm_after': nm1, 'loose_before': lv0, 'loose_after': lv1,
           'verts_before': nv0, 'verts_after': nv1, 'vert_delta': delta,
           'verdict': verdict}
    seen_meshes[key] = rec
    results.append(rec)

with open(OUT, 'w') as f:
    json.dump(results, f, indent=1)

from collections import Counter
c = Counter(r['verdict'] for r in results)
print(f'PROBE DONE: {len(results)} objects, verdicts {dict(c)}')
for r in results:
    if r['verdict'] != 'clear-surgical':
        print(f"  {r['verdict']:26s} {r['object'][:60]:60s} za {r['za_before']}->{r['za_after']} "
              f"nm {r['nm_before']}->{r['nm_after']} dv {r['vert_delta']:+d}")
print(f'WROTE {OUT}')