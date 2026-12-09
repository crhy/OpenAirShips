"""oas-f009 surgical glb export: the 97 light nonmanifold objects Lvl_AirShip carries as
real StaticMeshActors. Probe (ue_present_oas_f009.json) found 98 of the 386 present;
'Library - Horse | horse_statue_01' is EXCLUDED: it is a SkeletalMeshActor and the level
carries TWO actors under that label (AirShip/lower1 and root), so a single glb node cannot
reproduce both - its nonmanifold fix stays blend-only (f008 Kitchen lesson). Flat export -
one node per object with its world transform baked, Y-up, same settings as f008.
Usage: flatpak run org.blender.Blender -b "$(cat blender/CURRENT)" --python <abs>/blender/export_oas_f009_nonmanifold.py
"""
import bpy, os

OUT = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f009_nonmanifold.glb'

NAMES = [
    'Airship - Complete Exterior',
    'Bathroom Aft - Plant | potted_plant_02_dirt',
    'Bathroom Aft - Stool | Ottoman_01',
    'Bathroom Forward - Plant | potted_plant_02_dirt',
    'Bathroom Forward - Stool | Ottoman_01',
    'Dining - Plant | potted_plant_01_pebbles',
    'Dining - Plant | potted_plant_01_stem',
    'Drink - Hollow Glass Tumbler',
    'Kitchen - Plant | potted_plant_01_pebbles',
    'Kitchen - Plant | potted_plant_01_stem',
    'Library - Arm Chair | modern_arm_chair_01',
    'Library - Chess Set | board',
    'Library - Chess Table | side_table_tall_01',
    'Library - Clock | vintage_grandfather_clock_01_HourHand',
    'Library - Clock | vintage_grandfather_clock_01_MinuteHand',
    'Library - Footstool | Ottoman_01',
    'Library - Plant East | pachira_aquatica_01_bark_a',
    'Library - Plant East | pachira_aquatica_01_bark_b',
    'Library - Plant East | pachira_aquatica_01_bark_c',
    'Library - Plant East | pachira_aquatica_01_bark_d',
    'Library - Plant West | potted_plant_01_pebbles',
    'Library - Plant West | potted_plant_01_stem',
    'Library - Side Sofa | sofa_02_Base',
    'Library - Side Sofa | sofa_02_Seat',
    'Library - Table Books | book_hardcover_01_cover02',
    'Library - Table Books | book_hardcover_01_cover06',
    'Library - Table Books | book_hardcover_01_cover07',
    'Library - Table Books | book_hardcover_01_cover08',
    'Library - Table Books | book_hardcover_01_cover13',
    'Library - Table Books | book_hardcover_01_cover15',
    'Library - Table Books | book_hardcover_01_cover23',
    'Library - Table Books | book_hardcover_01_cover24',
    'Library - Table Books | book_hardcover_01_cover29',
    'Library - Table Books | book_hardcover_01_cover34',
    'Library - Table Books | book_hardcover_01_cover35',
    'Library - Table Books | book_hardcover_01_cover36',
    'Library - Table Books | book_hardcover_01_cover37',
    'Library - Table Books | book_hardcover_01_cover41',
    'Library - Table Books | book_hardcover_01_cover42',
    'Library - Table Books | book_hardcover_01_cover47',
    'Library - Table Books | book_hardcover_01_cover48',
    'Library - Table Books | book_hardcover_01_cover49',
    'Library - Table Books | book_hardcover_01_cover51',
    'Library - Table Books | book_hardcover_01_cover54',
    'Library - Table Books | book_hardcover_01_cover62',
    'Library - Table Books | book_hardcover_01_cover65',
    'Library - Table Books | book_hardcover_01_cover66',
    'Library - Table Books | book_hardcover_01_cover68',
    'Library - Table Books | book_hardcover_01_cover69',
    'Library - Table Books | book_hardcover_01_cover75',
    'Library - Table Books | book_hardcover_01_cover79',
    'Library - Table Books | book_hardcover_01_cover80',
    'Library - Table Books | book_hardcover_01_cover83',
    'Library - Table Books | book_hardcover_01_cover85',
    'Library - Table Books | book_hardcover_01_cover87',
    'Library - Table Books | book_softcover_01_cover88',
    'Library - Table Books | catalogue_hardcover_01_cover03',
    'Library - Table Books | catalogue_hardcover_01_cover44',
    'Library - Table Books | catalogue_hardcover_01_cover55',
    'Library - Table Books | catalogue_hardcover_01_cover60',
    'Lounge - Bottles | wine_bottles_01_alsace',
    'Lounge - Bottles | wine_bottles_01_bordeaux',
    'Lounge - Bottles | wine_bottles_01_burgundy',
    'Lounge - Bottles | wine_bottles_01_champagne',
    'Lounge - Coffee Table | coffee_table_round_01',
    'Lounge - Drinks Table | side_table_tall_01',
    'Lounge - Ottoman | Ottoman_01',
    'Lounge - Plant | potted_plant_01_pebbles',
    'Lounge - Plant | potted_plant_01_stem',
    'Lounge - Side Sofa | sofa_02_Base',
    'Lounge - Side Sofa | sofa_02_Seat',
    'Media - Console | gaming_console_lid',
    'Media - Plant | potted_plant_01_pebbles',
    'Media - Plant | potted_plant_01_stem',
    'Media - Side Sofa | sofa_02_Base',
    'Media - Side Sofa | sofa_02_Seat',
    'Patio Pitcher - Clear glass with handle and pouring spout',
    'Patio Pitcher - Iced tea and floating ice',
    'Pergola - Ivory wedding drapes',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Second Drink - Hollow Glass Tumbler',
    'Sophia - Standing friend - Renderpeople',
    'Wailau - Pacific',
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