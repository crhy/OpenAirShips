"""oas-f015: clear the 110 probe-verified dissolve-merge ngons with f008's default triangulate.

The 110 `ngon` minor findings (faces with >4 verts) this task clears are exactly the ngons
f013's dissolve-merge created: 22 book-cover ids x 5 placements (base + Bedroom One/Two - Books,
Library - Table Books, Quiet - Books). The oas-plan round-9 read-only probe
(probe_oasplan9_ngon.py -> oasplan9_ngon_probe.json, writeback-verified through a temp mesh)
tested BOTH triangulate methods on all 140 ngon objects:

  - f008's DEFAULT recipe - bmesh.ops.triangulate(bm, faces=[>4-vert faces]) with NO method
    args - clears these 110 objects / 315 ngon faces surgically: ng -> 0, nm unchanged (0 -> 0),
    za unchanged (0 -> 0), no degenerate faces, vert delta 0, no shape keys, both UV layers.
  - The 30 pre-f013 ngons are NOT clear by the default method (writeback-verified nm explosion)
    and are NOT touched. The hull "Airship - Complete Exterior" (18 ngons) is entirely
    off-limits. The 3 water-ribbon ngons (Wailau - Waterfall 01, Water feature - Gentle cascade
    01/02) are f009's deliberate leave-alone and are NOT touched.

All 110 meshes are UNIQUE (f013 made every shared copy unique; probe: users=1 on all 110), so
ONE in-place edit per object clears exactly its id. All 110 objects carry modifiers (probe: 5
each): the fix edits obj.data (the BASE mesh) ONLY - the audit reads the base mesh
(ue_ready_audit.py line 70 counts me.polygons). NO modifiers applied, baked or removed.

Fix per object (the f008 recipe, verbatim from the round-9 probe's method A):
    bm = bmesh.new(); bm.from_mesh(me)
    big = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=big)          # NO method args
    bm.to_mesh(me); bm.free(); me.update()

Guards, asserted per object before saving:
  - ng -> 0 by the AUDIT formula (len(p.vertices) > 4 on me.polygons);
    total ng_before across the 110 == 315 (probe + audit detail);
  - nonmanifold UNCHANGED (audit formula: edge link_faces != 2);
  - za UNCHANGED (audit formula: p.area < 1e-10);
  - no degenerate faces after (probe formula: < 3 unique vert indices);
  - vertex delta 0;
  - BOTH UV layers preserved by name; object material slots and len(me.materials) preserved;
  - modifier count unchanged (untouched);
  - every mesh users == 1, no shape keys; the hull and the 3 water-ribbon leave-alone ids
    are asserted absent from TARGETS.

Run ONCE from CURRENT (the oas-f014 master); re-running from the output is refused:
    nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f015_ngon_dissolve_tri.py

Saves next to CURRENT as "AirShip - oas-f015 ngon dissolve tri.blend" (never overwrites the
master) and points blender/CURRENT at it. Per-object report in
blender/audit/out/oas_f015_ngon_dissolve_tri_report.json. The UE side (which of the 110
objects Lvl_AirShip carries, surgical export/reimport) is steps 2-4, separate scripts.
"""
import bpy
import bmesh
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f015 ngon dissolve tri.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f015_ngon_dissolve_tri_report.json')

ZA_T = 1e-10          # audit formula threshold (ue_ready_audit.py line 65)
NG_TOTAL = 315        # probe + audit detail: total >4-vert faces across the 110

# The 110 objects (22 cover ids x 5 placements); audit id = "ngon:<object name>".
# == oas-plan round-9 probe safe_default list == tasks/oas-f015-gone-ids.txt (set-verified).
TARGETS = [
    'Bedroom One - Books | book_hardcover_01_cover02',
    'Bedroom One - Books | book_hardcover_01_cover06',
    'Bedroom One - Books | book_hardcover_01_cover07',
    'Bedroom One - Books | book_hardcover_01_cover08',
    'Bedroom One - Books | book_hardcover_01_cover24',
    'Bedroom One - Books | book_hardcover_01_cover29',
    'Bedroom One - Books | book_hardcover_01_cover35',
    'Bedroom One - Books | book_hardcover_01_cover37',
    'Bedroom One - Books | book_hardcover_01_cover41',
    'Bedroom One - Books | book_hardcover_01_cover47',
    'Bedroom One - Books | book_hardcover_01_cover48',
    'Bedroom One - Books | book_hardcover_01_cover49',
    'Bedroom One - Books | book_hardcover_01_cover51',
    'Bedroom One - Books | book_hardcover_01_cover54',
    'Bedroom One - Books | book_hardcover_01_cover68',
    'Bedroom One - Books | book_hardcover_01_cover69',
    'Bedroom One - Books | book_hardcover_01_cover79',
    'Bedroom One - Books | book_hardcover_01_cover80',
    'Bedroom One - Books | book_hardcover_01_cover85',
    'Bedroom One - Books | book_hardcover_01_cover87',
    'Bedroom One - Books | catalogue_hardcover_01_cover03',
    'Bedroom One - Books | catalogue_hardcover_01_cover55',
    'Bedroom Two - Books | book_hardcover_01_cover02',
    'Bedroom Two - Books | book_hardcover_01_cover06',
    'Bedroom Two - Books | book_hardcover_01_cover07',
    'Bedroom Two - Books | book_hardcover_01_cover08',
    'Bedroom Two - Books | book_hardcover_01_cover24',
    'Bedroom Two - Books | book_hardcover_01_cover29',
    'Bedroom Two - Books | book_hardcover_01_cover35',
    'Bedroom Two - Books | book_hardcover_01_cover37',
    'Bedroom Two - Books | book_hardcover_01_cover41',
    'Bedroom Two - Books | book_hardcover_01_cover47',
    'Bedroom Two - Books | book_hardcover_01_cover48',
    'Bedroom Two - Books | book_hardcover_01_cover49',
    'Bedroom Two - Books | book_hardcover_01_cover51',
    'Bedroom Two - Books | book_hardcover_01_cover54',
    'Bedroom Two - Books | book_hardcover_01_cover68',
    'Bedroom Two - Books | book_hardcover_01_cover69',
    'Bedroom Two - Books | book_hardcover_01_cover79',
    'Bedroom Two - Books | book_hardcover_01_cover80',
    'Bedroom Two - Books | book_hardcover_01_cover85',
    'Bedroom Two - Books | book_hardcover_01_cover87',
    'Bedroom Two - Books | catalogue_hardcover_01_cover03',
    'Bedroom Two - Books | catalogue_hardcover_01_cover55',
    'Library - Table Books | book_hardcover_01_cover02',
    'Library - Table Books | book_hardcover_01_cover06',
    'Library - Table Books | book_hardcover_01_cover07',
    'Library - Table Books | book_hardcover_01_cover08',
    'Library - Table Books | book_hardcover_01_cover24',
    'Library - Table Books | book_hardcover_01_cover29',
    'Library - Table Books | book_hardcover_01_cover35',
    'Library - Table Books | book_hardcover_01_cover37',
    'Library - Table Books | book_hardcover_01_cover41',
    'Library - Table Books | book_hardcover_01_cover47',
    'Library - Table Books | book_hardcover_01_cover48',
    'Library - Table Books | book_hardcover_01_cover49',
    'Library - Table Books | book_hardcover_01_cover51',
    'Library - Table Books | book_hardcover_01_cover54',
    'Library - Table Books | book_hardcover_01_cover68',
    'Library - Table Books | book_hardcover_01_cover69',
    'Library - Table Books | book_hardcover_01_cover79',
    'Library - Table Books | book_hardcover_01_cover80',
    'Library - Table Books | book_hardcover_01_cover85',
    'Library - Table Books | book_hardcover_01_cover87',
    'Library - Table Books | catalogue_hardcover_01_cover03',
    'Library - Table Books | catalogue_hardcover_01_cover55',
    'Quiet - Books | book_hardcover_01_cover02',
    'Quiet - Books | book_hardcover_01_cover06',
    'Quiet - Books | book_hardcover_01_cover07',
    'Quiet - Books | book_hardcover_01_cover08',
    'Quiet - Books | book_hardcover_01_cover24',
    'Quiet - Books | book_hardcover_01_cover29',
    'Quiet - Books | book_hardcover_01_cover35',
    'Quiet - Books | book_hardcover_01_cover37',
    'Quiet - Books | book_hardcover_01_cover41',
    'Quiet - Books | book_hardcover_01_cover47',
    'Quiet - Books | book_hardcover_01_cover48',
    'Quiet - Books | book_hardcover_01_cover49',
    'Quiet - Books | book_hardcover_01_cover51',
    'Quiet - Books | book_hardcover_01_cover54',
    'Quiet - Books | book_hardcover_01_cover68',
    'Quiet - Books | book_hardcover_01_cover69',
    'Quiet - Books | book_hardcover_01_cover79',
    'Quiet - Books | book_hardcover_01_cover80',
    'Quiet - Books | book_hardcover_01_cover85',
    'Quiet - Books | book_hardcover_01_cover87',
    'Quiet - Books | catalogue_hardcover_01_cover03',
    'Quiet - Books | catalogue_hardcover_01_cover55',
    'book_hardcover_01_cover02',
    'book_hardcover_01_cover06',
    'book_hardcover_01_cover07',
    'book_hardcover_01_cover08',
    'book_hardcover_01_cover24',
    'book_hardcover_01_cover29',
    'book_hardcover_01_cover35',
    'book_hardcover_01_cover37',
    'book_hardcover_01_cover41',
    'book_hardcover_01_cover47',
    'book_hardcover_01_cover48',
    'book_hardcover_01_cover49',
    'book_hardcover_01_cover51',
    'book_hardcover_01_cover54',
    'book_hardcover_01_cover68',
    'book_hardcover_01_cover69',
    'book_hardcover_01_cover79',
    'book_hardcover_01_cover80',
    'book_hardcover_01_cover85',
    'book_hardcover_01_cover87',
    'catalogue_hardcover_01_cover03',
    'catalogue_hardcover_01_cover55',
]

HULL = 'Airship - Complete Exterior'
# f009's deliberate leave-alone (earclip-clean but NOT overturned by this task) - never touched.
WATER_RIBBONS = ['Wailau - Waterfall 01',
                 'Water feature - Gentle cascade 01',
                 'Water feature - Gentle cascade 02']

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f015 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)


def stats(me):
    """ng/za by the audit formulas (me.polygons); nm/degen/verts by the probe's bmesh formulas."""
    ng = sum(1 for p in me.polygons if len(p.vertices) > 4)
    za = sum(1 for p in me.polygons if p.area < ZA_T)
    bm = bmesh.new()
    bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    degen = sum(1 for f in bm.faces if len(set(v.index for v in f.verts)) < 3)
    verts = len(bm.verts)
    bm.free()
    return ng, nm, za, degen, verts


# ---- resolve the 110 targets --------------------------------------------------
assert len(TARGETS) == 110, 'expected 110 targets, got %d' % len(TARGETS)
assert HULL not in TARGETS, 'the hull must never be touched'
for w in WATER_RIBBONS:
    assert w not in TARGETS, 'f009 leave-alone must not be touched: %r' % w

objs = {}
missing = []
for name in TARGETS:
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH' or o.data is None:
        missing.append(name)
        continue
    objs[name] = o

report = {'targets': len(TARGETS), 'missing': missing, 'objects_fixed': [],
          'shape_keys': [], 'errors': []}

assert not missing, 'names not in the blend: %r' % missing[:5]

ng_total_before = 0
# ---- per-object fix ------------------------------------------------------------
for name in sorted(objs):
    o = objs[name]
    me = o.data
    if me.shape_keys is not None:
        report['shape_keys'].append(name)
        continue
    assert me.users == 1, 'object %r mesh %s has %d users, expected 1 (unique)' % (name, me.name, me.users)

    uv_before = [uv.name for uv in me.uv_layers]
    assert len(uv_before) == 2, 'object %r has %d uv layers, expected 2' % (name, len(uv_before))
    mat_before = sorted(s.material.name if s.material else 'None' for s in o.material_slots)
    nmats_before = len(me.materials)
    mods_before = len(o.modifiers)

    ng_b, nm_b, za_b, dg_b, v_b = stats(me)
    assert ng_b > 0, 'object %r has no >4-vert faces before the fix' % name
    ng_total_before += ng_b

    bm = bmesh.new()
    bm.from_mesh(me)
    big = [f for f in bm.faces if len(f.verts) > 4]
    assert len(big) == ng_b, 'object %r bmesh/audit ngon mismatch' % name
    bmesh.ops.triangulate(bm, faces=big)          # f008 recipe: NO method args
    bm.to_mesh(me)                                # in-place: the mesh is unique (users=1)
    bm.free()
    me.update()

    ng_a, nm_a, za_a, dg_a, v_a = stats(me)
    uv_after = [uv.name for uv in me.uv_layers]
    mat_after = sorted(s.material.name if s.material else 'None' for s in o.material_slots)
    nmats_after = len(me.materials)
    mods_after = len(o.modifiers)

    entry = {'name': name, 'mesh': me.name,
             'ng': [ng_b, ng_a], 'nm': [nm_b, nm_a], 'za': [za_b, za_a],
             'degen_after': dg_a, 'verts': [v_b, v_a], 'vert_delta': v_a - v_b,
             'uv_layers': uv_after, 'nmats': nmats_before, 'modifiers': [mods_before, mods_after]}

    if ng_a != 0:
        report['errors'].append({'name': name, 'why': 'ngons not cleared', 'ng': [ng_b, ng_a]})
    if nm_a != nm_b:
        report['errors'].append({'name': name, 'why': 'nonmanifold changed', 'nm': [nm_b, nm_a]})
    if za_a != za_b:
        report['errors'].append({'name': name, 'why': 'zero-area changed', 'za': [za_b, za_a]})
    if dg_a != 0:
        report['errors'].append({'name': name, 'why': 'degenerate faces created', 'degen': dg_a})
    if v_a != v_b:
        report['errors'].append({'name': name, 'why': 'vertex count changed', 'verts': [v_b, v_a]})
    if uv_after != uv_before:
        report['errors'].append({'name': name, 'why': 'uv layers changed',
                                 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before or nmats_after != nmats_before:
        report['errors'].append({'name': name, 'why': 'materials changed',
                                 'before': mat_before, 'after': mat_after})
    if mods_after != mods_before:
        report['errors'].append({'name': name, 'why': 'modifiers touched',
                                 'modifiers': [mods_before, mods_after]})

    report['objects_fixed'].append(entry)

with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

assert not report['shape_keys'], 'shape-key object among the targets: %r' % report['shape_keys']
assert not report['errors'], 'guard failed: %r' % report['errors'][:3]
assert len(report['objects_fixed']) == 110, 'expected 110 objects, got %d' % len(report['objects_fixed'])
assert ng_total_before == NG_TOTAL, 'total ngons before %d, expected %d' % (ng_total_before, NG_TOTAL)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

print('FIX OK: %d objects triangulated with the f008 default recipe (no method args), '
      '%d ngon faces cleared (ng -> 0), nm/za unchanged, no degenerate faces, vert delta 0, '
      'uv+materials+modifiers preserved; saved %s; CURRENT updated' %
      (len(report['objects_fixed']), ng_total_before, OUT_BLEND))