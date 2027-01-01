"""xa20 final step: verify the rebuilt music studio bay and save it as the task master.

Reads AirShip - Structural Complete.blend (the chain's working master), prints the bay's
state, and saves 'AirShip - xa20 music studio bay.blend' next to it per blender/README.md."""
import bpy, json, math, mathutils
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
R = {}
col = bpy.data.collections.get('09 - Music Studio')
R['collection'] = col.name if col else None
if col:
    R['objects'] = sorted(o.name for o in col.objects)
    R['lights'] = [o.name for o in col.objects if o.type == 'LIGHT']
for nm in ('Studio - Cream Carpet', 'Studio - Grand Piano', 'Studio - Drum Kit', 'Studio - Guitar Panel',
           'Studio - String Panel', 'Studio - Bass', 'Studio - Cello', 'Studio - Violin', 'Studio - Desk',
           'Studio - Mixer', 'Studio - Monitor 1', 'Studio - Monitor 2', 'Studio - Computer', 'Studio - Chair',
           'Studio - Speaker 1', 'Studio - Speaker 1 Sub', 'Studio - Speaker 2', 'Studio - Speaker 2 Sub',
           'Studio - Speaker 3', 'Studio - Speaker 3 Sub', 'Studio - Speaker 4', 'Studio - Speaker 4 Sub',
           'Studio - Mic Stands', 'Studio - Hung Cables', 'Studio - Cables'):
    o = bpy.data.objects.get(nm)
    if o is None:
        R[nm] = 'MISSING'
        continue
    if o.type == 'MESH':
        vs = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        R[nm] = {'verts': len(o.data.vertices),
                 'z': [round(min(v.z for v in vs), 3), round(max(v.z for v in vs), 3)],
                 'bearing': round(math.degrees(math.atan2(sum(v.y for v in vs) / 8 - 0.925320,
                                                  sum(v.x for v in vs) / 8 - 0.923723)) % 360, 1)}
    else:
        R[nm] = {'type': o.type, 'children': len(o.children)}
print('STUDIO SAVEAS ' + json.dumps(R, indent=1))
bpy.ops.wm.save_as_mainfile(filepath=ROOT + 'AirShip - xa20 music studio bay.blend')
print('SAVED OK')