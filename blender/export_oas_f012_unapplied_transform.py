"""oas-f012 surgical glb export: the 66 non-hull unapplied_transform objects Lvl_AirShip
carries.

Probe (blender/unreal/out/ue_present_oas_f012.json) found ALL 66 non-hull objects in the level
as real StaticMeshActors, each under a UNIQUE label (0 absent, 0 duplicates - cleaner than
f009/f011). The hull "Airship - Complete Exterior" is NOT exported: its UE actor must stay on
the f008 mesh (f009 hull revert - the f009 hull's filled boundary edges broke helix1); its fix
is blend-only. Asserted below.

Flat export - one node per object with its world transform baked, Y-up, same settings as
f008/f009/f011. The transforms were applied in the blend (rotation baked into the mesh data,
location kept), so the baked world geometry is IDENTICAL to before; this round-trip only
replaces the mesh datablocks behind those 66 actors. Every object has two UV layers (measured
by probe_oas_f012_transform.py), so every primitive must carry TEXCOORD_0 + TEXCOORD_1
(verified by verify_oas_f008_glb.py after the export).

Usage: nice -n 10 flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" \
    --python <abs>/blender/export_oas_f012_unapplied_transform.py
"""
import bpy
import os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f012_unapplied_transform.glb'

HULL = 'Airship - Complete Exterior'

NAMES = [
    'Airship - Lower Core Segment 1-02',
    'Airship - Lower Core Segment 1-03',
    'Airship - Lower Core Segment 1-04',
    'Airship - Lower Core Segment 1-05',
    'Airship - Lower Core Segment 1-06',
    'Airship - Lower Core Segment 1-07',
    'Airship - Lower Core Segment 1-08',
    'Airship - Lower Core Segment 2-02',
    'Airship - Lower Core Segment 2-03',
    'Airship - Lower Core Segment 2-04',
    'Airship - Lower Core Segment 2-05',
    'Airship - Lower Core Segment 2-06',
    'Airship - Lower Core Segment 2-07',
    'Airship - Lower Core Segment 2-08',
    'Airship - Propulsion Duct 02',
    'Airship - Propulsion Duct 03',
    'Airship - Propulsion Duct 04',
    'Airship - Propulsion Duct 05',
    'Airship - Propulsion Duct 06',
    'Airship - Propulsion Duct 07',
    'Airship - Propulsion Duct 08',
    'Airship - Sun Deck Core Segment 1-02',
    'Airship - Sun Deck Core Segment 1-03',
    'Airship - Sun Deck Core Segment 1-04',
    'Airship - Sun Deck Core Segment 1-05',
    'Airship - Sun Deck Core Segment 1-06',
    'Airship - Sun Deck Core Segment 1-07',
    'Airship - Sun Deck Core Segment 1-08',
    'Airship - Sun Deck Core Segment 2-02',
    'Airship - Sun Deck Core Segment 2-03',
    'Airship - Sun Deck Core Segment 2-04',
    'Airship - Sun Deck Core Segment 2-05',
    'Airship - Sun Deck Core Segment 2-06',
    'Airship - Sun Deck Core Segment 2-07',
    'Airship - Sun Deck Core Segment 2-08',
    'Central Staircase - Curved Segment A',
    'Central Staircase - Curved Segment B',
    'Central Staircase 02 - Curved Segment A',
    'Central Staircase 02 - Curved Segment B',
    'Central Staircase 02 - Main Spiral',
    'Drink - Ice Cube 02',
    'Drink - Ice Cube 03',
    'Drink - Ice Cube 04',
    'Library - Clock | vintage_grandfather_clock_01_HourHand',
    'Lower Deck Glass Window 01',
    'Lower Deck Glass Window 02',
    'Lower Deck Glass Window 03',
    'Lower Deck Glass Window 04',
    'Lower Deck Glass Window 05',
    'Lower Deck Glass Window 06',
    'Lower Deck Glass Window 07',
    'Lower Deck Glass Window 08',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Second Drink - Ice Cube 02',
    'Second Drink - Ice Cube 03',
    'Second Drink - Ice Cube 04',
    'Sophia - Standing friend - Renderpeople',
    'Sun Deck - White Plastic Patio Chair',
    'Upper Deck Glass Window 01',
    'Upper Deck Glass Window 02',
    'Upper Deck Glass Window 03',
    'Upper Deck Glass Window 04',
    'Upper Deck Glass Window 05',
    'Upper Deck Glass Window 06',
    'Upper Deck Glass Window 07',
    'Upper Deck Glass Window 08',
]

assert HULL not in NAMES, 'the hull must never be exported (f009 hull revert)'
assert len(NAMES) == 66, 'expected 66 non-hull names, got %d' % len(NAMES)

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