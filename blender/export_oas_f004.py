"""Export the 61 oas-f004 actors that Lvl_AirShip actually carries, as one small glb.

Surgical companion to export_for_unreal.py: the September 'main' chunk was exported from the lost
AirShip - Structural Complete.blend and 240 of its 270 primitives are absent from the current
master, so re-importing the whole chunk would gut the level. This task UV-unwrapped 122
hierarchies, but the UE probe (blender/unreal/ue_probe_oas_f004.py) found only 61 of them in the
level - the 8 date palms, the 15 Orchard trees and the 38 Wailau clouds were never imported, so
there is nothing to replace for those (f003 precedent: importing them would ADD 61 new actors,
including BLOCKING-keyword 'tree'/'palm' actors that were deliberately absent). Only the 61
present actors are exported and replaced.
Usage: blender -b "$(cat blender/CURRENT)" --python <abs>/blender/export_oas_f004.py
"""
import bpy
import os
import time

OUT = '/media/rhy/data/OpenAirShipsUE/Import/'
NAMES = [
    'Drink - Hollow Glass Tumbler',
    'Edible wedding border - Strawberries -4.25 -1.3',
    'Edible wedding border - Strawberries -4.25 1.3',
    'Edible wedding border - Strawberries 4.25 -1.3',
    'Edible wedding border - Strawberries 4.25 1.3',
    'Grape vines - Grounded lower stems',
    'Lower Deck - Circular Interior Wall',
    'Lower Deck - Pipe Partition 01',
    'Lower Deck - Pipe Partition 02',
    'Lower Deck - Pipe Partition 03',
    'Lower Deck - Pipe Partition 04',
    'Lower Deck - Pipe Partition 05',
    'Lower Deck - Pipe Partition 06',
    'Lower Deck - Pipe Partition 07',
    'Lower Deck - Pipe Partition 08',
    'Lower Deck Glass Window 01',
    'Lower Deck Glass Window 02',
    'Lower Deck Glass Window 03',
    'Lower Deck Glass Window 04',
    'Lower Deck Glass Window 05',
    'Lower Deck Glass Window 06',
    'Lower Deck Glass Window 07',
    'Lower Deck Glass Window 08',
    'Meadow - Dense fine grass blade clusters',
    'Meadow - Organic tree and vine planting beds',
    'Meandering meadow knolls - tile path reveal',
    'Natural root flares - orchard and palms',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Pergola - Ivory wedding drapes',
    'Second Drink - Hollow Glass Tumbler',
    'Upper Deck Glass Window 01',
    'Upper Deck Glass Window 02',
    'Upper Deck Glass Window 03',
    'Upper Deck Glass Window 04',
    'Upper Deck Glass Window 05',
    'Upper Deck Glass Window 06',
    'Upper Deck Glass Window 07',
    'Upper Deck Glass Window 08',
    'Wailau - Amphitheatre Wall',
    'Wailau - Pacific',
    'Wailau - Plateau',
    'Wailau - Valley Floor',
    'Wailau - Waterfall 01',
    'Wailau - Waterfall 02',
    'Wailau - Waterfall 03',
    'Wailau - Waterfall 04',
    'Wailau - Waterfall 05',
    'Wailau - Waterfall 06',
    'Wailau - Waterfall 07',
    'Wailau - Waterfall 08',
    'Wailau - Waterfall 09',
    'Wailau - Waterfall 10',
    'Water feature - Clear lily pond',
    'Water feature - Dark natural pond bed',
    'Water feature - Gentle cascade 01',
    'Water feature - Gentle cascade 02',
    'Water feature - Lily pads and blossoms',
    'Water feature - River stone pond rim and cascade',
    'Wedding arbor - Trained grape vines, lobed leaves and hanging fruit',
    'Wedding grape pergola - Oak frame',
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
fn = OUT + 'airship_oas_f004.glb'
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED oas_f004 expected=%d objects=%d missing=%s %.2f MB %.0fs' % (
    len(NAMES), n, missing, os.path.getsize(fn) / 1e6, time.time() - t))
