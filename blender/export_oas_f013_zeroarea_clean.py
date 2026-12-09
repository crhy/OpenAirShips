"""oas-f013 surgical glb export: the zero-area objects Lvl_AirShip actually carries.

Probe (blender/unreal/out/ue_present_oas_f013.json) found 30 of the 139 zero-area objects in the
level. 27 of those were dissolved by fix_oas_f013_zeroarea_clean.py and are exported here. The
other 3 present objects (book_hardcover_01_cover36/42/65) are NOT clearable (collinear-vertex
survivors) and were left untouched by the fix - they are NOT exported (f004 lesson: importing an
untouched object would still replace its mesh datablock). The hull "Airship - Complete Exterior"
is NOT exported: its UE actor stays on the f008 mesh (f009 hull revert). Asserted below.

The 109 absent objects are blend-only: their fix lives in the .blend, no UE actor to update.

Flat export - one node per object with its world transform, Y-up, same settings as
f008/f009/f011/f012. The dissolved zero-area faces are in the base mesh, so the exported geometry
differs from the f009-era UE mesh by exactly those removed slivers; this round-trip replaces the
mesh datablock behind those 27 actors. Every object has two UV layers, so every primitive must
carry TEXCOORD_0 + TEXCOORD_1 (verified by verify_oas_f008_glb.py after the export).

Usage: nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/export_oas_f013_zeroarea_clean.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f013_zeroarea_clean.glb'

HULL = 'Airship - Complete Exterior'
NOT_CLEARABLE = [
    'Library - Table Books | book_hardcover_01_cover36',
    'Library - Table Books | book_hardcover_01_cover42',
    'Library - Table Books | book_hardcover_01_cover65',
]

NAMES = [
    'Drink - Hollow Glass Tumbler',
    'Library - Chess Set | board',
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
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Second Drink - Hollow Glass Tumbler',
]

assert HULL not in NAMES, 'the hull must never be exported (f009 hull revert)'
assert len(NAMES) == 27, 'expected 27 present+fixed names, got %d' % len(NAMES)
for n in NOT_CLEARABLE:
    assert n not in NAMES, 'not-clearable object must not be exported: %r' % n

missing = [n for n in NAMES if bpy.data.objects.get(n) is None]
assert not missing, 'missing objects: %r' % missing[:5]

# Guard: every exported object must already be zero-area clean in its base mesh (the fix ran on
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