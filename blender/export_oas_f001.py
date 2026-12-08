"""Export the 7 oas-f001 actors (6 spiral staircases + Gym Pool Steps) as one small glb.

Surgical companion to export_for_unreal.py: the September 'main' chunk was exported from the
lost AirShip - Structural Complete.blend, and 240 of its 270 primitives are absent from the
Metric Scale master, so re-importing the whole main chunk would gut the level. Only the seven
actors this task touches are exported and replaced in UE.
Usage: blender -b "<fixed.blend>" --python export_oas_f001.py
"""
import bpy, os, time

OUT = '/media/rhy/data/OpenAirShipsUE/Import/'
NAMES = [
    'Central Staircase - Curved Segment A',
    'Central Staircase - Curved Segment B',
    'Central Staircase - Main Spiral',
    'Central Staircase 02 - Curved Segment A',
    'Central Staircase 02 - Curved Segment B',
    'Central Staircase 02 - Main Spiral',
    'Gym - Pool Steps',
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
fn = OUT + 'airship_oas_f001.glb'
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED oas_f001 objects=%d missing=%s %.2f MB %.0fs' % (n, missing, os.path.getsize(fn) / 1e6, time.time() - t))