"""xa21 final step: verify the rebuilt workout bay and save it as the task master.

Reads AirShip - Structural Complete.blend (the chain's working master), prints the bay's
state, and saves 'AirShip - xa21 workout bay.blend' next to it per blender/README.md."""
import bpy, json, mathutils
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
R = {}
col = bpy.data.collections.get('10 - Work Out Bay')
R['collection'] = col.name if col else None
if col:
    R['objects'] = sorted(o.name for o in col.objects)
    R['lights'] = [o.name for o in col.objects if o.type == 'LIGHT']
for nm in ('Gym - Build', 'Gym - Lap Pool', 'Gym - Weight Room Set 1', 'Gym - Weight Room Set 2',
           'Gym - Boxing Bag'):
    o = bpy.data.objects.get(nm)
    if o is None:
        R[nm] = 'MISSING'
        continue
    if o.type == 'MESH':
        vs = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        R[nm] = {'verts': len(o.data.vertices),
                 'z': [round(min(v.z for v in vs), 3), round(max(v.z for v in vs), 3)]}
    else:
        R[nm] = {'type': o.type, 'children': len(o.children)}
print('GYM SAVEAS ' + json.dumps(R, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=ROOT + 'AirShip - xa21 workout bay.blend')
print('SAVED OK')