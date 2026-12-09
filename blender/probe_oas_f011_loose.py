"""READ-ONLY probe for oas-f011 (the 19 `loose` minor findings). Never saves.

Two jobs:
  1. settle the bmesh delete semantics this fix relies on (does deleting a wire edge
     orphan its verts? does deleting an isolated vert touch anything else?),
  2. measure every one of the 19 objects: mesh datablock + its users, vert/edge/face
     counts, loose verts (no link_faces) / loose edges (no link_faces) / truly isolated
     verts (no link_edges and no link_faces), UV layer names, material slots, shape keys,
     collections.

Run: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/probe_oas_f011_loose.py
"""
import json
import os

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '.build', 'oas-f011', 'probe_f011.json')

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


def semantics():
    """How bmesh.ops.delete behaves on the two shapes this fix meets."""
    r = {}
    # A: isolated vert (no edges, no faces)
    bm = bmesh.new()
    v = bm.verts.new((0.0, 0.0, 0.0))
    r['A_before'] = (len(bm.verts), len(bm.edges), len(bm.faces))
    bmesh.ops.delete(bm, geom=[v], context='VERTS')
    r['A_after'] = (len(bm.verts), len(bm.edges), len(bm.faces))
    bm.free()
    # B: wire edge (a diagonal) whose two verts already belong to a face
    bm = bmesh.new()
    a, b, c, d = (bm.verts.new(p) for p in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)))
    bm.faces.new((a, b, c, d))
    w = bm.edges.new((a, c))
    r['B_before'] = (len(bm.verts), len(bm.edges), len(bm.faces),
                     sum(1 for e in bm.edges if not e.link_faces))
    bmesh.ops.delete(bm, geom=[w], context='EDGES')
    r['B_after'] = (len(bm.verts), len(bm.edges), len(bm.faces),
                    sum(1 for e in bm.edges if not e.link_faces),
                    sum(1 for v in bm.verts if not v.link_faces))
    bm.free()
    # C: a lone wire edge (both verts have no face) - does deleting it orphan the verts?
    bm = bmesh.new()
    a, b = (bm.verts.new(p) for p in ((0, 0, 0), (1, 0, 0)))
    bm.edges.new((a, b))
    r['C_before'] = (len(bm.verts), len(bm.edges), len(bm.faces),
                     sum(1 for e in bm.edges if not e.link_faces),
                     sum(1 for v in bm.verts if not v.link_faces))
    bmesh.ops.delete(bm, geom=list(bm.edges), context='EDGES')
    r['C_after'] = (len(bm.verts), len(bm.edges), len(bm.faces),
                    sum(1 for e in bm.edges if not e.link_faces),
                    sum(1 for v in bm.verts if not v.link_faces))
    bm.free()
    return r


def measure(obj):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    loose_v = [v for v in bm.verts if not v.link_faces]
    loose_e = [e for e in bm.edges if not e.link_faces]
    isolated_v = [v for v in bm.verts if not v.link_faces and not v.link_edges]
    r = {
        'verts': len(me.vertices), 'edges': len(me.edges), 'faces': len(me.polygons),
        'loose_v': len(loose_v), 'loose_e': len(loose_e), 'isolated_v': len(isolated_v),
        'loose_v_coords': [[round(c, 4) for c in v.co] for v in loose_v][:4],
        'loose_e_verts_have_faces': [bool(v.link_faces) for e in loose_e for v in e.verts][:8],
        'uv_layers': [uv.name for uv in me.uv_layers],
        'materials': [s.material.name if s.material else None for s in obj.material_slots],
        'shape_keys': me.shape_keys is not None,
        'collections': sorted(c.name for c in obj.users_collection),
        'parent': obj.parent.name if obj.parent else None,
        'instance_type': obj.instance_type,
    }
    bm.free()
    return r


sem = semantics()
print('SEMANTICS', json.dumps(sem))

report = {'semantics': sem, 'objects': {}, 'missing': []}
for n in NAMES:
    o = bpy.data.objects.get(n)
    if o is None:
        report['missing'].append(n)
        continue
    if o.type != 'MESH' or o.data is None:
        report['objects'][n] = {'error': 'type %s' % o.type}
        continue
    me = o.data
    users = sorted(x.name for x in bpy.data.objects if x.type == 'MESH' and x.data is me)
    entry = measure(o)
    entry['mesh'] = me.name
    entry['mesh_users'] = me.users
    entry['mesh_object_users'] = users
    entry['all_users_in_list'] = all(u in NAMES for u in users)
    report['objects'][n] = entry

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as f:
    json.dump(report, f, indent=1)

print('PROBE OK -> %s' % OUT)
for n in NAMES:
    e = report['objects'].get(n)
    if not e or 'error' in e:
        print('  %-46s %s' % (n, e))
        continue
    print('  %-46s mesh=%-32s users=%-3d v/e/f=%d/%d/%d looseV=%d looseE=%d isoV=%d '
          'uv=%s mats=%d sk=%s inlist=%s'
          % (n, e['mesh'], e['mesh_users'], e['verts'], e['edges'], e['faces'],
             e['loose_v'], e['loose_e'], e['isolated_v'], e['uv_layers'],
             len(e['materials']), e['shape_keys'], e['all_users_in_list']))
print('missing: %r' % report['missing'])