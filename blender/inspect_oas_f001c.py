"""oas-f001 inspect c: dump ALL master object names (+collections/parent/face count) for drift comparison. Read-only."""
import bpy, json
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
out = []
for o in bpy.data.objects:
    rec = {'name': o.name, 'type': o.type,
           'cols': [c.name for c in o.users_collection],
           'parent': o.parent.name if o.parent else None}
    if o.type == 'MESH' and o.data:
        rec['faces'] = len(o.data.polygons)
        rec['uv'] = [u.name for u in o.data.uv_layers]
        rec['mats'] = [s.material.name if s.material else None for s in o.material_slots]
    out.append(rec)
with open(ROOT + 'oas_f001_inspect_c.json', 'w') as f:
    json.dump(out, f)
print('INSPECT_C done: %d objects' % len(out))