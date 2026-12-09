"""oas-f011 surgical glb export: the loose-vert objects Lvl_AirShip actually carries.

Probe (blender/unreal/out/ue_present_oas_f011.json) found 15 of the 19 loose objects in the
level as real StaticMeshActors, each under a UNIQUE label. The other 4 are blend-only:
'Arrival - Console | ClassicConsole_01', 'ClassicConsole_01', 'dining_chair_02' and
'vintage_grandfather_clock_01_Body' have no matching actor (f004 lesson: importing an absent
actor ADDS it, so exporting it would create new actors in the level).

Flat export - one node per object with its world transform baked, Y-up, same settings as
f008/f009. The loose vert is in no face, so the exported geometry is unchanged; this
round-trip only replaces the mesh datablock behind those 15 actors.

Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/export_oas_f011_loose_verts.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f011_loose_verts.glb'

NAMES = [
    'Dining - Chair E1 | dining_chair_02',
    'Dining - Chair E2 | dining_chair_02',
    'Dining - Chair E3 | dining_chair_02',
    'Dining - Chair E4 | dining_chair_02',
    'Dining - Chair W1 | dining_chair_02',
    'Dining - Chair W2 | dining_chair_02',
    'Dining - Chair W3 | dining_chair_02',
    'Dining - Chair W4 | dining_chair_02',
    'Kitchen - Chair N1 | dining_chair_02',
    'Kitchen - Chair N2 | dining_chair_02',
    'Kitchen - Chair N3 | dining_chair_02',
    'Kitchen - Chair S1 | dining_chair_02',
    'Kitchen - Chair S2 | dining_chair_02',
    'Kitchen - Chair S3 | dining_chair_02',
    'Library - Clock | vintage_grandfather_clock_01_Body',
]

missing = [n for n in NAMES if bpy.data.objects.get(n) is None]
assert not missing, 'missing objects: %r' % missing[:5]

bpy.ops.object.select_all(action='DESELECT')
for n in NAMES:
    bpy.data.objects[n].select_set(True)
bpy.context.view_layer.update()

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORT OK -> %s %d bytes (%d nodes)' % (OUT, os.path.getsize(OUT), len(NAMES)))