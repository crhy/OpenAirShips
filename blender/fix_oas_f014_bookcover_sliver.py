"""oas-f014 bookcover sliver: sliver-targeted edge collapse on the two shared book-cover meshes.

The 10 `zeroarea` minor findings of the fresh audit (blender/audit/out/audit.json) are the two
book covers the oas-plan round-8 read-only probe (probe_oasplan8_bookcover.py ->
oasplan8_probe.json, writeback-verified) proved surgically clearable:

  - Plane.034 (book_hardcover_01_cover62, 872 verts): za 4 -> 0, vert delta -6,
    nm 0 -> 0, loose unchanged.
  - Plane.038 (catalogue_hardcover_01_cover60, 846 verts): za 15 -> 0, vert delta -15,
    nm 0 -> 0, loose unchanged.

Each mesh datablock is SHARED by 5 placements (Bedroom One - Books, Bedroom Two - Books, the
base object, Library - Table Books, Quiet - Books), so ONE in-place edit per mesh clears all
5 placement ids -> 10 ids total. The other 60 probed book covers are NOT clear by this method
(collinear-vertex residual class, corroborating f013's 15 not-clearable ids) and are NOT
touched. The 6 dissolve-unsafe objects (hull, ArmChair_01 x3, Core Cove - Ceiling Reveal,
Wailau - Amphitheatre Wall) dissolve INTO nonmanifold and are NOT touched either.

Fix per mesh (the round-8 probe recipe, identical to probe_oasplan8_bookcover.py):
collapse ONLY the edges belonging to zero-area faces (shortest edge of each za face,
iteratively, cap 12), then delete remaining zero-area faces (FACES_ONLY) and isolated
verts/edges. Written back to the BASE mesh datablock (obj.data) in place - the audit reads
the base mesh (ue_ready_audit.py line 60/65). NO shape keys on either mesh (probe-verified;
asserted here). NO modifiers applied, baked or removed. NO mesh copies: the task's design is
one edit per shared mesh clearing all 5 placements (f013's copy-then-dissolve was for
per-object distances, not needed here).

Guards, re-asserted per mesh before saving:
  - za -> 0 by the AUDIT formula (p.area < 1e-10 on me.polygons), before-count matching the
    audit detail (4 / 15);
  - nonmanifold UNCHANGED (0 before and after; audit formula: edge link_faces != 2);
  - no loose verts/edges after;
  - BOTH UV layers preserved by name, material slots and len(mesh.materials) preserved;
  - vertex count never grows (probe: -6 / -15);
  - the 10 targets resolve to exactly 2 unique mesh datablocks named Plane.034 / Plane.038,
    each with exactly 5 users; no shape keys.

Run ONCE from CURRENT (the oas-f013 master); re-running from the output is refused:
    nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f014_bookcover_sliver.py

Saves next to CURRENT as "AirShip - oas-f014 bookcover sliver.blend" (never overwrites the
master) and points blender/CURRENT at it. Per-mesh report in
blender/audit/out/oas_f014_bookcover_sliver_report.json. The UE side (which of the 10 objects
Lvl_AirShip carries, surgical export/reimport) is steps 2-4, separate scripts.
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f014 bookcover sliver.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f014_bookcover_sliver_report.json')

ZA_T = 1e-10   # audit formula threshold (ue_ready_audit.py line 65)
CAP = 12       # collapse iterations (round-8 probe recipe)

# The 10 objects (5 placements x 2 shared meshes); audit id = "zeroarea:<object name>".
TARGETS = [
    'Bedroom One - Books | book_hardcover_01_cover62',
    'Bedroom One - Books | catalogue_hardcover_01_cover60',
    'Bedroom Two - Books | book_hardcover_01_cover62',
    'Bedroom Two - Books | catalogue_hardcover_01_cover60',
    'book_hardcover_01_cover62',
    'catalogue_hardcover_01_cover60',
    'Library - Table Books | book_hardcover_01_cover62',
    'Library - Table Books | catalogue_hardcover_01_cover60',
    'Quiet - Books | book_hardcover_01_cover62',
    'Quiet - Books | catalogue_hardcover_01_cover60',
]

# mesh name -> expected za before (audit detail) and expected vert delta from the probe
MESH_EXPECT = {'Plane.034': {'za': 4, 'verts': 872, 'delta': -6},
               'Plane.038': {'za': 15, 'verts': 846, 'delta': -15}}

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f014 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)


def stats(me):
    """za by the audit formula (p.area < 1e-10 on me.polygons); nm/loose by the
    audit's bmesh formulas (edge link_faces != 2; verts/edges without link_faces)."""
    za = sum(1 for p in me.polygons if p.area < ZA_T)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    lv = sum(1 for v in bm.verts if not v.link_faces)
    le = sum(1 for e in bm.edges if not e.link_faces)
    bm.free()
    return za, nm, lv, le


def targeted_collapse(bm):
    """Round-8 probe recipe, verbatim: collapse ONLY the edges belonging to zero-area
    faces (shortest edge of each za face, iteratively, cap CAP), then delete remaining
    za faces and isolated geometry."""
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


# ---- resolve the 10 targets, group by mesh datablock -------------------------
objs = {}
missing = []
for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH' or o.data is None:
        missing.append(name)
        continue
    objs[name] = o

groups = {}   # mesh pointer -> {'mesh':…, 'objects': […]}
for name, o in objs.items():
    groups.setdefault(o.data.as_pointer(), {'mesh': o.data, 'objects': []})['objects'].append(name)

report = {'targets': len(TARGETS), 'missing': missing, 'meshes': [], 'objects_fixed': [],
           'shape_keys': [], 'errors': []}

assert not missing, 'names not in the blend: %r' % missing[:5]
assert len(groups) == 2, 'expected exactly 2 unique meshes, got %d' % len(groups)

# ---- per-mesh fix ------------------------------------------------------------
for key in sorted(groups, key=lambda k: groups[k]['mesh'].name):
    g = groups[key]
    mesh = g['mesh']
    mname = mesh.name
    exp = MESH_EXPECT.get(mname)
    assert exp is not None, 'unexpected mesh datablock %r (users=%d) among targets' % (mname, mesh.users)
    if mesh.shape_keys is not None:
        report['shape_keys'].append(mname)
        continue
    assert mesh.users == 5, 'mesh %s has %d users, expected 5 placements' % (mname, mesh.users)

    uv_before = [uv.name for uv in mesh.uv_layers]
    assert len(uv_before) == 2, 'mesh %s has %d uv layers, expected 2' % (mname, len(uv_before))
    mat_before = sorted(s.material.name if s.material else 'None'
                        for o in (objs[n] for n in g['objects']) for s in o.material_slots)
    nmats_before = len(mesh.materials)
    za_b, nm_b, lv_b, le_b = stats(mesh)
    v_b, e_b, f_b = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    assert za_b == exp['za'], 'mesh %s za_before %d, audit says %d' % (mname, za_b, exp['za'])
    assert v_b == exp['verts'], 'mesh %s verts_before %d, probe says %d' % (mname, v_b, exp['verts'])

    bm = bmesh.new()
    bm.from_mesh(mesh)
    targeted_collapse(bm)
    bm.to_mesh(mesh)          # in-place: all 5 placements share this datablock
    bm.free()
    mesh.update()

    za_a, nm_a, lv_a, le_a = stats(mesh)
    v_a, e_a, f_a = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_after = [uv.name for uv in mesh.uv_layers]
    mat_after = sorted(s.material.name if s.material else 'None'
                       for o in (objs[n] for n in g['objects']) for s in o.material_slots)

    entry = {'mesh': mname, 'objects': sorted(g['objects']),
             'za_before': za_b, 'za_after': za_a,
             'nm_before': nm_b, 'nm_after': nm_a,
             'loose_before': [lv_b, le_b], 'loose_after': [lv_a, le_a],
             'verts': [v_b, v_a], 'edges': [e_b, e_a], 'faces': [f_b, f_a],
             'vert_delta': v_a - v_b, 'uv_layers': uv_after, 'nmats': nmats_before}

    if za_a != 0:
        report['errors'].append({'mesh': mname, 'why': 'za not cleared',
                                 'za_before': za_b, 'za_after': za_a})
    if nm_a != nm_b or nm_a != 0:
        report['errors'].append({'mesh': mname, 'why': 'nonmanifold changed or nonzero',
                                 'nm_before': nm_b, 'nm_after': nm_a})
    if lv_a or le_a:
        report['errors'].append({'mesh': mname, 'why': 'loose geometry left',
                                 'loose_v': lv_a, 'loose_e': le_a})
    if uv_after != uv_before:
        report['errors'].append({'mesh': mname, 'why': 'uv layers changed',
                                 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before or len(mesh.materials) != nmats_before:
        report['errors'].append({'mesh': mname, 'why': 'materials changed',
                                 'before': mat_before, 'after': mat_after})
    if v_a > v_b:
        report['errors'].append({'mesh': mname, 'why': 'vertex count grew',
                                 'verts_before': v_b, 'verts_after': v_a})

    report['meshes'].append(entry)
    for n in sorted(g['objects']):
        report['objects_fixed'].append({'name': n, 'mesh': mname})

with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

assert not report['shape_keys'], 'shape-key mesh among the targets: %r' % report['shape_keys']
assert not report['errors'], 'guard failed: %r' % report['errors'][:3]
assert len(report['meshes']) == 2, 'expected 2 mesh entries, got %d' % len(report['meshes'])
assert len(report['objects_fixed']) == 10, 'expected 10 objects, got %d' % len(report['objects_fixed'])

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

for m in report['meshes']:
    print('MESH %s: za %d->%d, nm %d->%d, loose %s, verts %d->%d (%+d), faces %d->%d, '
          'uv %s, materials %d' % (
              m['mesh'], m['za_before'], m['za_after'], m['nm_before'], m['nm_after'],
              m['loose_after'], m['verts'][0], m['verts'][1], m['vert_delta'],
              m['faces'][0], m['faces'][1], m['uv_layers'], m['nmats']))
print('FIX OK: 2 meshes collapsed sliver-targeted, 10 objects cleared (za -> 0), '
      'nonmanifold unchanged (0), no loose verts/edges, uv+materials preserved, no vert growth; '
      'saved %s; CURRENT updated' % OUT_BLEND)