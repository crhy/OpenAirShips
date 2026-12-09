"""READ-ONLY probe for oas-f012: the state of the 67 unapplied_transform objects in CURRENT.

Measures, per object: type, mesh counts, both UV layer names, material slots, shape keys,
mesh.users + the user object names (shared datablocks), parent/constraints/modifiers
(ARMATURE matters: baking a rotation into an armature-deformed mesh moves world geometry),
and the exact rotation_euler/scale/location the audit flags. Does NOT save, does NOT edit.

Run via:
  nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
      --python <abs>/blender/probe_oas_f012_transform.py
Writes blender/audit/out/oas_f012_probe.json.
"""
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f012_probe.json')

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

rows = []
missing = []
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        missing.append(n)
        continue
    row = {'name': n, 'type': o.type}
    if o.type == 'MESH' and o.data is not None:
        me = o.data
        row['mesh'] = me.name
        row['verts'] = len(me.vertices)
        row['edges'] = len(me.edges)
        row['faces'] = len(me.polygons)
        row['uv_layers'] = [uv.name for uv in me.uv_layers]
        row['materials'] = [s.material.name if s.material else None for s in o.material_slots]
        sk = me.shape_keys
        row['shape_keys'] = None if sk is None else {
            'count': len(sk.blocks), 'names': [b.name for b in sk.blocks],
            'basis_verts': len(sk.key_blocks[0].data) if sk.key_blocks else 0}
        row['mesh_users'] = me.users
        row['mesh_user_objects'] = sorted(u.name for u in bpy.data.objects if u.data is me)
        row['modifiers'] = [{'name': m.name, 'type': m.type} for m in o.modifiers]
    row['parent'] = None if o.parent is None else {'name': o.parent.name, 'type': o.parent.type}
    row['constraints'] = [c.type for c in o.constraints]
    row['rotation_euler'] = [round(r, 6) for r in o.rotation_euler]
    row['scale'] = [round(s, 6) for s in o.scale]
    row['location'] = [round(l, 6) for l in o.location]
    row['delta_rotation'] = [round(r, 6) for r in o.delta_rotation_euler] if hasattr(o, 'delta_rotation_euler') else None
    row['delta_scale'] = [round(s, 6) for s in o.delta_scale] if hasattr(o, 'delta_scale') else None
    rows.append(row)

out = {'current': open(os.path.join(HERE, 'CURRENT')).read().strip(),
       'missing': missing, 'rows': rows}
os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as f:
    json.dump(out, f, indent=1)

print('PROBE rows=%d missing=%d' % (len(rows), len(missing)))
if missing:
    print('MISSING: %r' % missing)
shared = [r for r in rows if r.get('mesh_users', 1) > 1]
sk = [r for r in rows if r.get('shape_keys')]
arm = [r for r in rows if any(m['type'] == 'ARMATURE' for m in r.get('modifiers', []))]
par = [r for r in rows if r['parent']]
con = [r for r in rows if r['constraints']]
delta = [r for r in rows if r.get('delta_rotation') and any(abs(x) > 1e-6 for x in r['delta_rotation'])
         or (r.get('delta_scale') and any(abs(x - 1) > 1e-6 for x in r['delta_scale']))]
print('shared mesh datablocks: %d' % len(shared))
for r in shared:
    print('  %s users=%d objects=%r' % (r['name'], r['mesh_users'], r['mesh_user_objects']))
print('shape keys: %d' % len(sk))
for r in sk:
    print('  %s %r' % (r['name'], r['shape_keys']))
print('armature modifiers: %d' % len(arm))
for r in arm:
    print('  %s %r' % (r['name'], r['modifiers']))
print('parented: %d' % len(par))
for r in par:
    print('  %s parent=%r' % (r['name'], r['parent']))
print('constrained: %d' % len(con))
for r in con:
    print('  %s %r' % (r['name'], r['constraints']))
print('delta transforms: %d' % len(delta))
for r in delta:
    print('  %s dr=%r ds=%r' % (r['name'], r.get('delta_rotation'), r.get('delta_scale')))
print('PROBE DONE (read-only, no save)')