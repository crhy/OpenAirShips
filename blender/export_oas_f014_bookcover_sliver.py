"""oas-f014 surgical glb export: the bookcover-sliver objects Lvl_AirShip actually carries.

Probe (blender/unreal/out/ue_present_oas_f014.json) found 2 of the 10 sliver objects in the
level - the two Library - Table Books placements. The other 8 (Bedroom One/Two - Books,
Quiet - Books placements and the two base objects) are blend-only: their fix lives in the
.blend, no UE actor to update. The hull "Airship - Complete Exterior" is NOT exported
(entirely off-limits this round). Asserted below.

Flat export - one node per object with its world transform, Y-up, same settings as
f008/f009/f011/f012/f013. The sliver-targeted collapse is in the BASE mesh (Plane.034 /
Plane.038, za 4->0 and 15->0), so the exported geometry differs from the f009-era UE mesh
by exactly those removed slivers; this round-trip replaces the mesh datablocks behind the
2 actors. Mesh usage checked by the probe: each StaticMesh asset is referenced by exactly
one actor (the one replaced), so no other actor's geometry changes. Both meshes carry two
UV layers (standard_uv + cover), so every primitive must carry TEXCOORD_0 + TEXCOORD_1 +
NORMAL (verified by verify_oas_f008_glb.py after the export).

Usage: nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/export_oas_f014_bookcover_sliver.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f014_bookcover_sliver.glb'

HULL = 'Airship - Complete Exterior'
NAMES = [
    'Library - Table Books | book_hardcover_01_cover62',
    'Library - Table Books | catalogue_hardcover_01_cover60',
]

assert HULL not in NAMES, 'the hull must never be exported'
assert len(NAMES) == 2, 'expected the 2 probe-present+fixed names, got %d' % len(NAMES)

missing = [n for n in NAMES if bpy.data.objects.get(n) is None]
assert not missing, 'missing objects: %r' % missing[:5]

# Guard: every exported object must already be sliver-clean in its base mesh (the fix ran on
# THIS blend). Exporting a stale blend would silently ship the old slivers.
dirty = []
for n in NAMES:
    me = bpy.data.objects[n].data
    za = sum(1 for p in me.polygons if p.area < 1e-10)
    if za:
        dirty.append((n, za))
assert not dirty, 'base mesh still has zero-area faces: %r' % dirty[:5]

bpy.ops.object.select_all(action='DESELECT')
for n in NAMES:
    bpy.data.objects[n].select_set(True)
bpy.context.view_layer.update()

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORT OK -> %s %d bytes (%d nodes)' % (OUT, os.path.getsize(OUT), len(NAMES)))