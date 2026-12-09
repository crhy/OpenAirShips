"""oas-f011 loose-geometry cleanup: the 19 `loose` minor findings of the fresh audit
(blender/audit/out/audit.json), rhY #25 polish. Per object the audit counts
`loose_v = verts with no link_faces` and `loose_e = edges with no link_faces`; 17 of the
19 carry exactly 1 isolated vert (no link_edges either) and the 2 clock ids carry
0 loose verts but 2 loose (wire) edges whose 4 endpoints all belong to real faces.

Measured read-only first (blender/probe_oas_f011_loose.py) and the bmesh semantics that
make this safe were settled on the same run:
  - deleting an isolated vert with context='VERTS' removes the vert and nothing else;
  - deleting a wire edge whose endpoints already belong to a face with context='EDGES'
    removes the edge and keeps both verts (no vertex is orphaned).
Neither shape is in any face, so removing it cannot open a boundary, cannot create a
nonmanifold/ngon/zero-area finding and cannot change the exported geometry (glTF exports
faces only) - the UE round-trip is a no-op.

Run ONCE from CURRENT (the oas-f009 master); re-running from the output is refused:
    flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/fix_oas_f011_loose_verts.py

Saves next to CURRENT as "AirShip - oas-f011 loose verts.blend" (never overwrites the
master) and points blender/CURRENT at it. Per-object report in
blender/audit/out/oas_f011_loose_report.json.
"""
import bmesh
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CURRENT = os.path.join(HERE, 'CURRENT')
OUT_NAME = 'AirShip - oas-f011 loose verts.blend'
REPORT = os.path.join(HERE, 'audit', 'out', 'oas_f011_loose_report.json')

NAMES = [
    'Arrival - Console | ClassicConsole_01',
    'ClassicConsole_01',
    'Dining - Chair E1 | dining_chair_02',
    'Dining - Chair E2 | dining_chair_02',
    'Dining - Chair E3 | dining_chair_02',
    'Dining - Chair E4 | dining_chair_02',
    'Dining - Chair W1 | dining_chair_02',
    'Dining - Chair W2 | dining_chair_02',
    'Dining - Chair W3 | dining_chair_02',
    'Dining - Chair W4 | dining_chair_02',
    'dining_chair_02',
    'Kitchen - Chair N1 | dining_chair_02',
    'Kitchen - Chair N2 | dining_chair_02',
    'Kitchen - Chair N3 | dining_chair_02',
    'Kitchen - Chair S1 | dining_chair_02',
    'Kitchen - Chair S2 | dining_chair_02',
    'Kitchen - Chair S3 | dining_chair_02',
    'Library - Clock | vintage_grandfather_clock_01_Body',
    'vintage_grandfather_clock_01_Body',
]

cur = open(CURRENT).read().strip()
if os.path.basename(cur) == OUT_NAME:
    raise SystemExit('refusing to re-run: CURRENT already points at the f011 output')
OUT_BLEND = os.path.join(os.path.dirname(cur), OUT_NAME)

report = {'targets': len(NAMES), 'fixed': [], 'missing': [], 'skipped': [],
          'shared_copies': 0, 'verts_before': 0, 'verts_after': 0,
          'edges_before': 0, 'edges_after': 0, 'faces_before': 0, 'faces_after': 0,
          'loose_v_before': 0, 'loose_e_before': 0,
          'uv_layer_changed': [], 'material_changed': [], 'shape_key': [],
          'verts_not_preserved': [], 'errors': []}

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
        report['shape_key'].append(n)
        continue
    v_before, e_before, f_before = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_before = [uv.name for uv in mesh.uv_layers]
    mat_before = [s.material.name if s.material else None for s in o.material_slots]
    if mesh.users > 1:
        mesh = mesh.copy()
        o.data = mesh
        report['shared_copies'] += 1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    nv = ne = 0
    for _ in range(4):
        lv = [v for v in bm.verts if not v.link_faces]
        le = [e for e in bm.edges if not e.link_faces]
        if not lv and not le:
            break
        if lv:
            bmesh.ops.delete(bm, geom=lv, context='VERTS')
            nv += len(lv)
        if le:
            bmesh.ops.delete(bm, geom=le, context='EDGES')
            ne += len(le)
    loose_v_after = sum(1 for v in bm.verts if not v.link_faces)
    loose_e_after = sum(1 for e in bm.edges if not e.link_faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    v_after, e_after, f_after = len(mesh.vertices), len(mesh.edges), len(mesh.polygons)
    uv_after = [uv.name for uv in mesh.uv_layers]
    mat_after = [s.material.name if s.material else None for s in o.material_slots]
    if uv_after != uv_before:
        report['uv_layer_changed'].append({'name': n, 'before': uv_before, 'after': uv_after})
    if mat_after != mat_before:
        report['material_changed'].append({'name': n, 'before': mat_before, 'after': mat_after})
    if f_after != f_before:
        report['errors'].append({'name': n, 'why': 'face count changed',
                                 'before': f_before, 'after': f_after})
    if loose_v_after or loose_e_after:
        report['errors'].append({'name': n, 'why': 'loose geometry remains',
                                 'loose_v': loose_v_after, 'loose_e': loose_e_after})
    if v_after != v_before - nv or e_after != e_before - ne:
        report['verts_not_preserved'].append(
            {'name': n, 'v': (v_before, v_after, nv), 'e': (e_before, e_after, ne)})
    report['verts_before'] += v_before
    report['verts_after'] += v_after
    report['edges_before'] += e_before
    report['edges_after'] += e_after
    report['faces_before'] += f_before
    report['faces_after'] += f_after
    report['fixed'].append({'name': n, 'mesh': mesh.name, 'verts': (v_before, v_after),
                            'edges': (e_before, e_after), 'faces': (f_before, f_after),
                            'removed_verts': nv, 'removed_edges': ne,
                            'uv_layers': uv_after, 'materials': mat_after})

report['loose_v_before'] = sum(f['removed_verts'] for f in report['fixed'])
report['loose_e_before'] = sum(f['removed_edges'] for f in report['fixed'])

assert not report['missing'], 'names not in the blend: %r' % report['missing'][:5]
assert not report['skipped'], 'non-mesh targets: %r' % report['skipped'][:5]
assert not report['shape_key'], 'shape-key mesh among the 19: %r' % report['shape_key'][:5]
assert not report['uv_layer_changed'], 'UV layers changed: %r' % report['uv_layer_changed'][:3]
assert not report['material_changed'], 'materials changed: %r' % report['material_changed'][:3]
assert not report['errors'], 'per-object errors: %r' % report['errors'][:3]
assert not report['verts_not_preserved'], 'counts not preserved: %r' % report['verts_not_preserved'][:3]
assert len(report['fixed']) == len(NAMES), 'only %d of %d fixed' % (len(report['fixed']), len(NAMES))

os.makedirs(os.path.dirname(REPORT), exist_ok=True)
with open(REPORT, 'w') as f:
    json.dump(report, f, indent=1)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
with open(CURRENT, 'w') as fh:
    fh.write(OUT_BLEND + '\n')

print('FIX OK: %d objects cleaned (%d shared copies), loose verts %d -> 0, loose edges %d -> 0; '
      'verts %d -> %d, edges %d -> %d, faces %d -> %d'
      % (len(report['fixed']), report['shared_copies'], report['loose_v_before'],
         report['loose_e_before'], report['verts_before'], report['verts_after'],
         report['edges_before'], report['edges_after'], report['faces_before'],
         report['faces_after']))
print('saved %s; CURRENT -> it; report %s' % (OUT_BLEND, REPORT))