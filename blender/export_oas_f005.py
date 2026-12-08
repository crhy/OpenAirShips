"""Export the 35 oas-f005 actors that Lvl_AirShip actually carries, as one small glb.

Surgical companion to export_for_unreal.py: the September 'main' chunk was exported from the lost
AirShip - Structural Complete.blend and 240 of its 270 primitives are absent from the current
master, so re-importing the whole chunk would gut the level (f003/f004 precedent). This task
settled 61 floating hierarchies onto their real supports, but only 35 of them are in the level -
the 26 absent ones (15 Orchard trees, the date palm, the bedroom/kitchen/lounge/library/suite
interior props) were never imported, so importing them would ADD actors, including BLOCKING
keyword 'tree'/'palm' actors that were deliberately absent (f004 lesson).

Unlike f004's 61 (all single exact-label roots), three of these 35 are hierarchies whose UE side
is a root Actor plus '___' mesh children (ue_import_oas_f005.py destroys those too):
  Bathroom Aft - Plant / Bathroom Forward - Plant -> potted_plant_02 dirt/leaves/pot
  Library - Bust -> marble_bust_01
The other 32 (30 pergola festoon bulbs, 2 ice cubes) are single mesh roots.
Usage: blender -b "$(cat blender/CURRENT)" --python <abs>/blender/export_oas_f005.py
"""
import bpy
import os
import time

OUT = '/media/rhy/data/OpenAirShipsUE/Import/'
NAMES = [
    'Bathroom Aft - Plant',
    'Bathroom Forward - Plant',
    'Drink - Ice Cube 04',
    'Library - Bust',
    'Pergola - Warm bulb -1 00',
    'Pergola - Warm bulb -1 01',
    'Pergola - Warm bulb -1 02',
    'Pergola - Warm bulb -1 03',
    'Pergola - Warm bulb -1 04',
    'Pergola - Warm bulb -1 05',
    'Pergola - Warm bulb -1 06',
    'Pergola - Warm bulb -1 07',
    'Pergola - Warm bulb -1 08',
    'Pergola - Warm bulb -1 09',
    'Pergola - Warm bulb -1 10',
    'Pergola - Warm bulb -1 11',
    'Pergola - Warm bulb -1 12',
    'Pergola - Warm bulb -1 13',
    'Pergola - Warm bulb -1 14',
    'Pergola - Warm bulb 1 00',
    'Pergola - Warm bulb 1 01',
    'Pergola - Warm bulb 1 02',
    'Pergola - Warm bulb 1 03',
    'Pergola - Warm bulb 1 04',
    'Pergola - Warm bulb 1 05',
    'Pergola - Warm bulb 1 06',
    'Pergola - Warm bulb 1 07',
    'Pergola - Warm bulb 1 08',
    'Pergola - Warm bulb 1 09',
    'Pergola - Warm bulb 1 10',
    'Pergola - Warm bulb 1 11',
    'Pergola - Warm bulb 1 12',
    'Pergola - Warm bulb 1 13',
    'Pergola - Warm bulb 1 14',
    'Second Drink - Ice Cube 04',
]

bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
n = 0
meshes = 0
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
            meshes += 1

t = time.time()
fn = OUT + 'airship_oas_f005.glb'
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED oas_f005 expected=%d roots=%d child_meshes=%d missing=%s %.2f MB %.0fs' % (
    len(NAMES), n, meshes, missing, os.path.getsize(fn) / 1e6, time.time() - t))