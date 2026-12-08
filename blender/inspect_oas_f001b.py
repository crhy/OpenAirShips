"""oas-f001 inspect b: FULL master object census + support/material facts. Read-only."""
import bpy, json, math
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender/'
CX, CY = 0.923723, 0.925320
out = {}

# 1. full object census (name, type, collections, world-bbox)
objs = []
for o in bpy.data.objects:
    if o.type not in ('MESH', 'EMPTY'):
        continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box] if o.type == 'MESH' and o.data.vertices else []
    rec = {'name': o.name, 'type': o.type,
           'cols': [c.name for c in o.users_collection],
           'parent': o.parent.name if o.parent else None}
    if bb:
        xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
        rec['bb'] = [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2),
                     round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)]
    objs.append(rec)
out['n_objects'] = len(objs)
KW = ('gym', 'pool', 'landing', 'sun deck path', 'sundeck path', 'main floor', 'marble',
      'staircase', 'central stairway', 'atrium', 'gym - ')
out['keyword_objects'] = [r for r in objs if any(k in r['name'].lower() for k in KW)]

# 2. staircase mesh material slots + uv layers
st = {}
for nm in ('Central Staircase - Curved Segment A', 'Central Staircase - Curved Segment B',
           'Central Staircase - Main Spiral', 'Central Staircase 02 - Curved Segment A',
           'Central Staircase 02 - Curved Segment B', 'Central Staircase 02 - Main Spiral'):
    o = bpy.data.objects.get(nm)
    if not o:
        st[nm] = None
        continue
    st[nm] = {'slots': [(i, s.material.name if s.material else None) for i, s in enumerate(o.material_slots)],
               'uv': [u.name for u in o.data.uv_layers],
               'faces': len(o.data.polygons),
               'location': [round(o.location.x, 3), round(o.location.y, 3), round(o.location.z, 3)],
               'scale': [round(o.scale.x, 3), round(o.scale.y, 3), round(o.scale.z, 3)],
               'rotation_z': round(o.rotation_euler.z, 4)}
out['staircase_meshes'] = st

# 3. support under the gym pool-step spot (15.33, 23.89): ray down from several z
dg = bpy.context.evaluated_depsgraph_get()
scn = bpy.context.scene
sup = []
for z0 in (-2.0, -7.0, -12.0, -12.1):
    h, loc, nrm, idx, ob, mw = scn.ray_cast(dg, Vector((15.33, 23.89, z0)), Vector((0, 0, -1)), distance=30.0)
    sup.append({'from_z': z0, 'hit': ob.name if h else None,
                'hit_z': round(loc.z, 3) if h else None, 'nz': round(nrm.z, 2) if h else None})
out['gym_support'] = sup

# 4. what is at the lane top (8.667,-3.192) in the main chunk: ray down + up
lt = []
for z0 in (18.03, 19.0, 20.0):
    h, loc, nrm, idx, ob, mw = scn.ray_cast(dg, Vector((8.667, -3.192, z0)), Vector((0, 0, -1)), distance=10.0)
    lt.append({'from_z': z0, 'hit': ob.name if h else None, 'hit_z': round(loc.z, 3) if h else None,
               'nz': round(nrm.z, 2) if h else None,
               'cols': [c.name for c in ob.users_collection] if (h and ob) else None})
out['lane_top_support'] = lt

# 5. main floor extent: find the largest floor-ish object and its bbox
floors = [r for r in objs if r['type'] == 'MESH' and 'bb' in r
          and any(k in r['name'].lower() for k in ('floor', 'deck', 'marble'))]
def area(r):
    return (r['bb'][3] - r['bb'][0]) * (r['bb'][4] - r['bb'][1])
out['floor_objects'] = sorted(floors, key=area, reverse=True)[:20]
with open(ROOT + 'oas_f001_inspect_b.json', 'w') as f:
    json.dump(out, f, indent=1)
print('INSPECT_B done: %d objects, %d keyword' % (len(objs), len(out['keyword_objects'])))