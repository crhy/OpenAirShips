"""xa21 pre-step: clear the lost workout bay's leftover from the CURRENT master.

The oas-f015 master's '10 - Work Out Bay' holds one orphan ('Gym - Pool Steps') and no
'Gym - Build'; build_gym_issue21.py renames '02 - Dressing and Vanity' into the bay, so the
stale collection must go first or the rename becomes '10 - Work Out Bay.001'. Re-runnable."""
import bpy
ROOT = '/media/rhy/data/OpenAirShipsBlender/'
info = {}
col = bpy.data.collections.get('10 - Work Out Bay')
if col:
    info['collection_objects'] = [o.name for o in col.objects]
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(col)
for nm in list(bpy.data.objects.keys()):
    if nm.startswith('Gym - ') or nm.startswith('Pool - '):
        o = bpy.data.objects[nm]
        if o.parent is None:
            bpy.data.objects.remove(o, do_unlink=True)
info['removed_roots'] = sorted(info.get('collection_objects', []))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT + 'AirShip - Structural Complete.blend')
print('GYM PRE OK', info)