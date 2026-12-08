"""Export the 15 oas-f003 prop actors that Lvl_AirShip actually carries, as one small glb.

Surgical companion to export_for_unreal.py: the September 'main' chunk was exported from the lost
AirShip - Structural Complete.blend and 240 of its 270 primitives are absent from the current
master, so re-importing the whole chunk would gut the level. This task moved 34 hierarchies, but
blender/unreal/ue_probe_oas_f003.py found only 15 of them in the level (the other 19 - the date
palms, the kitchen fruit, the pillows, the cabinet, the reading chair and the bedroom books - were
never imported), so only those 15 are exported and replaced.
Usage: blender -b "$(cat blender/CURRENT)" --python <abs>/blender/export_oas_f003.py
"""
import bpy
import os
import time

OUT = '/media/rhy/data/OpenAirShipsUE/Import/'
NAMES = [
    'Bathroom Aft - Stool',
    'Bathroom Forward - Stool',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Kitchen - Lemons',
    'Library - Bust',
    'Library - Coffee Table',
    'Library - Horse',
    'Library - Vase',
    'Lounge - Tea',
    'Media - Coffee Table',
    'Water feature - Gentle cascade 01',
    'Water feature - River stone pond rim and cascade',
]

bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
n = 0
missing = []
for name in NAMES:
    o = bpy.data.objects.get(name)
    if o is None or not o.visible_get():
        missing.append(name)
        continue
    o.select_set(True)
    n += 1
    for c in o.children_recursive:
        if c.type == 'MESH':
            c.select_set(True)

t = time.time()
fn = OUT + 'airship_oas_f003.glb'
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED oas_f003 expected=%d objects=%d missing=%s %.2f MB %.0fs' % (
    len(NAMES), n, missing, os.path.getsize(fn) / 1e6, time.time() - t))