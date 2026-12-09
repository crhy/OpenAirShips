"""oas-f012 unapplied-transform cleanup: the 67 `unapplied_transform` minor findings of the
fresh audit (blender/audit/out/audit.json), rhY #25 polish. The audit flags every object whose
scale != (1,1,1) or |rotation_euler| > 1e-6; all 67 are rotation-only (scale is (1,1,1) on all
67, measured by blender/probe_oas_f012_transform.py).

Fix per object: bpy.ops.object.transform_apply(location=False, rotation=True, scale=True) -
location is the placement and is left alone. Baking the rotation into the mesh data leaves
topology, materials and both UV layers untouched, so no new nonmanifold/ngon/zeroarea finding
can appear and the unapplied_transform ids drop.

Measured read-only first (probe_oas_f012_transform.py), and the facts that shape this script:
  - NO shape keys on any of the 67 (Sophia included - measured, not assumed);
  - 3 shared mesh datablocks: "Central Staircase - Curved Segment B" + "Central Staircase 02 -
    Curved Segment B" (users=2, DIFFERENT rotations -0.60446 vs 2.537133 rad Z) and
    "Central Staircase 02 - Main Spiral" + "Central Staircase - Main Spiral" (users=2, the
    latter NOT in the 67). A shared mesh must be COPIED before applying or the rotation would
    bake twice / move the other user: every target with mesh.users > 1 gets mesh.copy() first
    (trap 1: uv layers + materials preserved through the copy, asserted per object);
  - "Library - Clock | vintage_grandfather_clock_01_HourHand" has an ARMATURE modifier and is
    parented to the clock rig - baking its rotation composes differently with the armature, so
    its world-space bounding box is measured evaluated before/after (tol 1 mm) like every other
    object (statics are exact by construction; the measured box is the proof);
  - 7 Propulsion Ducts are parented to Thruster Pivot empties - transform_apply bakes only the
    object's own rotation; parenting and world placement are untouched.

Run ONCE from CURRENT (the oas-f011 master); re-running from the output is refused:
    nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
        --python <abs>/blender/fix_oas_f012_unapplied_transform.py

Saves next to CURRENT as "AirShip - oas-f012 unapplied transform.blend" (never overwrites the
master) and points blender/CURRENT at it. Per-object report in
blender/audit/out/oas_f012_transform_report.json. The hull "Airship - Complete Exterior" is fixed
in the blend here; its UE actor stays on the f008 mesh (f009 hull revert) - the UE export step
excludes it.
"""
import bpy
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f012 unapplied transform.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f012_transform_report.json')
BOX_TOL = 1e-3  # 1 mm world-space bounding-box tolerance

NAMES = [
    'Airship - Complete Exterior',
    'Airship - Lower Core Segment 1-02',
    'Airship - Lower Core Segment 1-03',
    'Airship - Lower Core Segment 1-04',
    'Airship - Lower Core Segment 1-05',
    'Airship - Lower Core Segment 1-06',
    'Airship - Lower Core Segment 1-07',
    'Airship - Lower Core Segment 1-08',
    'Airship - Lower Core Segment 2-02',
    'Airship - Lower Core Segment 2-03',
    'Airship - Lower Core Segment 2-04',
    'Airship - Lower Core Segment 2-05',
    'Airship - Lower Core Segment 2-06',
    'Airship - Lower Core Segment 2-07',
    'Airship - Lower Core Segment 2-08',
    'Airship - Propulsion Duct 02',
    'Airship - Propulsion Duct 03',
    'Airship - Propulsion Duct 04',
    'Airship - Propulsion Duct 05',
    'Airship - Propulsion Duct 06',
    'Airship - Propulsion Duct 07',
    'Airship - Propulsion Duct 08',
    'Airship - Sun Deck Core Segment 1-02',
    'Airship - Sun Deck Core Segment 1-03',
    'Airship - Sun Deck Core Segment 1-04',
    'Airship - Sun Deck Core Segment 1-05',
    'Airship - Sun Deck Core Segment 1-06',
    'Airship - Sun Deck Core Segment 1-07',
    'Airship - Sun Deck Core Segment 1-08',
    'Airship - Sun Deck Core Segment 2-02',
    'Airship - Sun Deck Core Segment 2-03',
    'Airship - Sun Deck Core Segment 2-04',
    'Airship - Sun Deck Core Segment 2-05',
    'Airship - Sun Deck Core Segment 2-06',
    'Airship - Sun Deck Core Segment 2-07',
    'Airship - Sun Deck Core Segment 2-08',
    'Central Staircase - Curved Segment A',
    'Central Staircase - Curved Segment B',
    'Central Staircase 02 - Curved Segment A',
    'Central Staircase 02 - Curved Segment B',
    'Central Staircase 02 - Main Spiral',
    'Drink - Ice Cube 02',
    'Drink - Ice Cube 03',
    'Drink - Ice Cube 04',
    'Library - Clock | vintage_grandfather_clock_01_HourHand',
    'Lower Deck Glass Window 01',
    'Lower Deck Glass Window 02',
    'Lower Deck Glass Window 03',
    'Lower Deck Glass Window 04',
    'Lower Deck Glass Window 05',
    'Lower Deck Glass Window 06',
    'Lower Deck Glass Window 07',
    'Lower Deck Glass Window 08',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Second Drink - Ice Cube 02',
    'Second Drink - Ice Cube 03',
    'Second Drink - Ice Cube 04',
    'Sophia - Standing friend - Renderpeople',
    'Sun Deck - White Plastic Patio Chair',
    'Upper Deck Glass Window 01',
    'Upper Deck Glass Window 02',
    'Upper Deck Glass Window 03',
    'Upper Deck Glass Window 04',
    'Upper Deck Glass Window 05',
    'Upper Deck Glass Window 06',
    'Upper Deck Glass Window 07',
    'Upper Deck Glass Window 08',
]

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f012 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)


def world_box(obj):
    """World-space bounding box of the EVALUATED mesh (depsgraph), via numpy foreach_get."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        n = len(me.vertices)
        if n == 0:
            return None
        co = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get('co', co)
        mw = np.array(ev.matrix_world)
        w = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        return [float(w[:, i].min()) for i in range(3)] + [float(w[:, i].max()) for i in range(3)]
    finally:
        ev.to_mesh_clear()


report = {'targets': len(NAMES), 'fixed': [], 'missing': [], 'skipped': [],
          'shared_copies': 0, 'shape_keys': [],
          'uv_layer_changed': [], 'material_changed': [], 'location_changed': [],
          'rotation_not_cleared': [], 'verts_not_preserved': [], 'box_moved': [],
          'errors': []}

for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        report['missing'].append(n)
        continue
    if o.type != 'MESH' or o.data is None:
        report['skipped'].append({'name': n, 'type': o.type})
        continue
    mesh = o.data
    if mesh.shape_keys is not None:
        report['shape_keys'].append(n)  # measured: none; kept as a guard
    v_before, e_before, f_before = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_before = [uv.name for uv in mesh.uv_layers]
    mat_before = [s.material.name if s.material else None for s in o.material_slots]
    loc_before = [round(l, 9) for l in o.location]
    rot_before = [round(r, 6) for r in o.rotation_euler]
    box_before = world_box(o)

    if mesh.users > 1:
        mesh = mesh.copy()
        o.data = mesh
        report['shared_copies'] += 1
        # trap 1: the copy must keep both UV layers and the materials
        if [uv.name for uv in mesh.uv_layers] != uv_before:
            report['uv_layer_changed'].append({'name': n, 'why': 'copy lost uv layers',
                                              'before': uv_before})
        if [s.material.name if s.material else None for s in o.material_slots] != mat_before:
            report['material_changed'].append({'name': n, 'why': 'copy lost materials',
                                              'before': mat_before})

    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    mesh.update()

    v_after, e_after, f_after = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_after = [uv.name for uv in mesh.uv_layers]
    mat_after = [s.material.name if s.material else None for s in o.material_slots]
    loc_after = [round(l, 9) for l in o.location]
    rot_after = [round(r, 6) for r in o.rotation_euler]
    sc_after = [round(s, 6) for s in o.scale]
    box_after = world_box(o)

    if uv_after != uv_before:
        report['uv_layer_changed'].append({'name': n, 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before:
        report['material_changed'].append({'name': n, 'before': mat_before, 'after': mat_after})
    if loc_after != loc_before:
        report['location_changed'].append({'name': n, 'before': loc_before, 'after': loc_after})
    if any(abs(r) > 1e-6 for r in rot_after) or sc_after != [1.0, 1.0, 1.0]:
        report['rotation_not_cleared'].append({'name': n, 'rot': rot_after, 'scale': sc_after})
    if (v_after, e_after, f_after) != (v_before, e_before, f_before):
        report['verts_not_preserved'].append(
            {'name': n, 'before': (v_before, e_before, f_before), 'after': (v_after, e_after, f_after)})
    if box_before is None or box_after is None or any(
            abs(a - b) > BOX_TOL for a, b in zip(box_before, box_after)):
        report['box_moved'].append({'name': n, 'before': box_before, 'after': box_after})
    report['fixed'].append({'name': n, 'mesh': mesh.name, 'users_before': mesh.users,
                            'verts': v_before, 'edges': e_before, 'faces': f_before,
                            'rot_before': rot_before, 'uv_layers': uv_after,
                            'materials': mat_after, 'box': box_after})

report['shape_keys'] = sorted(set(report['shape_keys']))

os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

assert not report['missing'], 'names not in the blend: %r' % report['missing'][:5]
assert not report['skipped'], 'non-mesh targets: %r' % report['skipped'][:5]
assert not report['shape_keys'], 'shape-key mesh among the 67: %r' % report['shape_keys'][:5]
assert not report['uv_layer_changed'], 'UV layers changed: %r' % report['uv_layer_changed'][:3]
assert not report['material_changed'], 'materials changed: %r' % report['material_changed'][:3]
assert not report['location_changed'], 'location changed: %r' % report['location_changed'][:3]
assert not report['rotation_not_cleared'], 'rotation not cleared: %r' % report['rotation_not_cleared'][:3]
assert not report['verts_not_preserved'], 'counts not preserved: %r' % report['verts_not_preserved'][:3]
assert not report['box_moved'], 'world box moved > %g m: %r' % (BOX_TOL, report['box_moved'][:3])
assert len(report['fixed']) == len(NAMES), 'only %d of %d fixed' % (len(report['fixed']), len(NAMES))

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

print('FIX OK: %d objects transform-applied (%d shared-mesh copies), rotation+scale baked, '
      'location untouched; verts/edges/faces/uv/materials asserted unchanged; '
      'world boxes within %g m' % (len(report['fixed']), report['shared_copies'], BOX_TOL))
print('saved %s; CURRENT -> it; report %s' % (OUT_BLEND, REPORT))