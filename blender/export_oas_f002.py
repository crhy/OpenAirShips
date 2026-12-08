"""Export the 40 oas-f002 hull actors (Lower/Sun Deck Core Segment 1/2 -01..08 + Propulsion Duct
01..08) as one small glb.

Surgical companion to export_for_unreal.py: the September 'main' chunk was exported from the lost
AirShip - Structural Complete.blend, and 240 of its 270 primitives are absent from the current
master, so re-importing the whole chunk would gut the level. Only the forty actors this task
touches are exported and replaced in UE.
Usage: blender -b "<fixed.blend>" --python export_oas_f002.py
"""
import bpy, os, time

OUT = '/media/rhy/data/OpenAirShipsUE/Import/'

bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
names = sorted(o.name for o in bpy.data.objects
               if o.type == 'MESH' and o.name.startswith('Airship - ')
               and ('Core Segment' in o.name or 'Propulsion Duct' in o.name))
assert len(names) == 40, len(names)
missing = []
n = 0
for name in names:
    o = bpy.data.objects[name]
    if not o.visible_get():
        missing.append(name)
        continue
    o.select_set(True)
    n += 1

t = time.time()
fn = OUT + 'airship_oas_f002.glb'
bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORTED oas_f002 objects=%d missing=%s %.2f MB %.0fs' % (
    n, missing, os.path.getsize(fn) / 1e6, time.time() - t))