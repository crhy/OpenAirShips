"""oas-f009 hull revert: export ONLY 'Airship - Complete Exterior' from the blend passed on
the command line so Lvl_AirShip can keep the f008 hull while the blend keeps the f009 fix.

Why: the probe (ue_probe_walk_f009.py, walk_probe_f009.json) proved the f009 hull fill puts a
collision sliver (nz 0.175) exactly where the helix1 walker capsule sits, so the trace returns
only that sliver and the Main_Floor marble deck below is never hit -> helix1_up/helix1_down
nofloor (walk 8/9 -> 6/9). The hull's 323 boundary edges must be filled in the blend (its id
is in the Gate), but the fill unavoidably occupies walkable space, so the hull actor stays on
the f008 mesh in UE (f008 Kitchen precedent: blend-only fix when re-import regresses).

Run against the F008 MASTER, not CURRENT:
    flatpak run org.blender.Blender -b "/media/rhy/data/OpenAirShipsBlender/AirShip - oas-f008 ngons.blend" \
        --python <abs>/blender/export_oas_f009_hull_f008.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f009_hull_f008.glb'
NAME = 'Airship - Complete Exterior'

me = bpy.data.objects.get(NAME)
assert me is not None and me.type == 'MESH', 'hull object not in the loaded blend'

bpy.ops.object.select_all(action='DESELECT')
me.select_set(True)
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('HULL EXPORT OK -> %s %d bytes' % (OUT, os.path.getsize(OUT)))