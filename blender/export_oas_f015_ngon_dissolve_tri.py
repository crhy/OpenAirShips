"""oas-f015 surgical glb export: the dissolve-merge ngon objects Lvl_AirShip actually carries.

Probe (blender/unreal/out/ue_present_oas_f015.json) found 22 of the 110 ngon objects in the
level - all twenty-two Library - Table Books placements (each live label is the canon form,
exact_count 0, matched through canon like f013's Library covers). The other 88 (Bedroom
One/Two - Books, Quiet - Books placements and the 22 base objects) are blend-only: their fix
lives in the .blend, no UE actor to update. The hull "Airship - Complete Exterior" is NOT
exported (entirely off-limits this round); the 30 unsafe ngons and the 3 water-ribbon
leave-alone ids are not in the 110 and are NOT exported either. Asserted below.

Probe also verified mesh usage: each of the 22 StaticMesh assets is referenced by exactly one
actor (the one replaced), so no other actor's geometry changes.

Flat export - one node per object with its world transform, Y-up, same settings as
f008/f009/f011/f012/f013/f014. The triangulation is in the BASE mesh (ng 315 -> 0 across the
110, f008 default recipe, no method args), so the exported geometry differs from the
f009-era UE mesh by exactly those triangulated faces; this round-trip replaces the mesh
datablocks behind the 22 actors. Every object carries two UV layers (standard_uv + cover),
so every primitive must carry TEXCOORD_0 + TEXCOORD_1 + NORMAL (verified by
verify_oas_f008_glb.py after the export).

Usage: nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/export_oas_f015_ngon_dissolve_tri.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f015_ngon_dissolve_tri.glb'

HULL = 'Airship - Complete Exterior'
NAMES = [
    'Library - Table Books | book_hardcover_01_cover02',
    'Library - Table Books | book_hardcover_01_cover06',
    'Library - Table Books | book_hardcover_01_cover07',
    'Library - Table Books | book_hardcover_01_cover08',
    'Library - Table Books | book_hardcover_01_cover24',
    'Library - Table Books | book_hardcover_01_cover29',
    'Library - Table Books | book_hardcover_01_cover35',
    'Library - Table Books | book_hardcover_01_cover37',
    'Library - Table Books | book_hardcover_01_cover41',
    'Library - Table Books | book_hardcover_01_cover47',
    'Library - Table Books | book_hardcover_01_cover48',
    'Library - Table Books | book_hardcover_01_cover49',
    'Library - Table Books | book_hardcover_01_cover51',
    'Library - Table Books | book_hardcover_01_cover54',
    'Library - Table Books | book_hardcover_01_cover68',
    'Library - Table Books | book_hardcover_01_cover69',
    'Library - Table Books | book_hardcover_01_cover79',
    'Library - Table Books | book_hardcover_01_cover80',
    'Library - Table Books | book_hardcover_01_cover85',
    'Library - Table Books | book_hardcover_01_cover87',
    'Library - Table Books | catalogue_hardcover_01_cover03',
    'Library - Table Books | catalogue_hardcover_01_cover55',
]

assert HULL not in NAMES, 'the hull must never be exported'
assert len(NAMES) == 22, 'expected the 22 probe-present+fixed names, got %d' % len(NAMES)

missing = [n for n in NAMES if bpy.data.objects.get(n) is None]
assert not missing, 'missing objects: %r' % missing[:5]

# Guard: every exported object must already be ngon-clean in its base mesh (the fix ran on
# THIS blend). Exporting a stale blend would silently ship the old ngons.
dirty = []
for n in NAMES:
    me = bpy.data.objects[n].data
    ng = sum(1 for p in me.polygons if len(p.vertices) > 4)
    if ng:
        dirty.append((n, ng))
assert not dirty, 'base mesh still has >4-vert faces: %r' % dirty[:5]

bpy.ops.object.select_all(action='DESELECT')
for n in NAMES:
    bpy.data.objects[n].select_set(True)
bpy.context.view_layer.update()

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True,
                          export_lights=False, export_cameras=False, export_extras=False,
                          export_image_format='AUTO', export_yup=True)
print('EXPORT OK -> %s %d bytes (%d nodes)' % (OUT, os.path.getsize(OUT), len(NAMES)))