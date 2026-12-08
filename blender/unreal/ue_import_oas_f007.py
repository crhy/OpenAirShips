"""Surgically replace the 150 oas-f007 nonmanifold actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f007.py. Of the 519 nonmanifold objects, only these 150 exist in the
level as a StaticMeshActor (blender/unreal/out/ue_present_oas_f007.json: present 151, absent 368). The
368 absent ones and the 2 special cases ('Kitchen' = meshless Actor placeholder, 'Library - Horse |
horse_statue_01' = SkeletalMeshActor x2) must stay absent - f004 lesson: importing absent actors ADDS
them. This destroys exactly the 150 labels the flat glb re-imports, imports airship_oas_f007.glb into
/Game/AirShip/main, and leaves PlayerStart + everything else alone.

Labels are UE-sanitized Blender names: every char not in [A-Za-z0-9_-] -> '_' (f005/f006 precedent).
The glb node names are the raw Blender names, so the round-trip reproduces the same labels.

Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f007.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f007.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Airship_-_Complete_Exterior',
    'Bathroom_Aft_-_Plant___potted_plant_02_dirt',
    'Bathroom_Aft_-_Plant___potted_plant_02_leaves',
    'Bathroom_Aft_-_Stool___Ottoman_01',
    'Bathroom_Forward_-_Plant___potted_plant_02_dirt',
    'Bathroom_Forward_-_Plant___potted_plant_02_leaves',
    'Bathroom_Forward_-_Stool___Ottoman_01',
    'Bedroom_One_-_Side_Table___side_table_01',
    'Bedroom_Two_-_Side_Table___side_table_01',
    'Central_Staircase_-_Curved_Segment_A',
    'Central_Staircase_-_Curved_Segment_B',
    'Central_Staircase_-_Main_Spiral',
    'Central_Staircase_02_-_Curved_Segment_A',
    'Central_Staircase_02_-_Curved_Segment_B',
    'Central_Staircase_02_-_Main_Spiral',
    'Dining_-_Chair_E1___dining_chair_02',
    'Dining_-_Chair_E2___dining_chair_02',
    'Dining_-_Chair_E3___dining_chair_02',
    'Dining_-_Chair_E4___dining_chair_02',
    'Dining_-_Chair_W1___dining_chair_02',
    'Dining_-_Chair_W2___dining_chair_02',
    'Dining_-_Chair_W3___dining_chair_02',
    'Dining_-_Chair_W4___dining_chair_02',
    'Dining_-_Plant___potted_plant_01_leaves',
    'Dining_-_Plant___potted_plant_01_pebbles',
    'Dining_-_Plant___potted_plant_01_stem',
    'Drink_-_Hollow_Glass_Tumbler',
    'Edible_wedding_border_-_Strawberries_-4_25_-1_3',
    'Edible_wedding_border_-_Strawberries_-4_25_1_3',
    'Edible_wedding_border_-_Strawberries_4_25_-1_3',
    'Edible_wedding_border_-_Strawberries_4_25_1_3',
    'Kitchen_-_Chair_N1___dining_chair_02',
    'Kitchen_-_Chair_N2___dining_chair_02',
    'Kitchen_-_Chair_N3___dining_chair_02',
    'Kitchen_-_Chair_S1___dining_chair_02',
    'Kitchen_-_Chair_S2___dining_chair_02',
    'Kitchen_-_Chair_S3___dining_chair_02',
    'Kitchen_-_Plant___potted_plant_01_leaves',
    'Kitchen_-_Plant___potted_plant_01_pebbles',
    'Kitchen_-_Plant___potted_plant_01_stem',
    'Library_-_Arm_Chair___modern_arm_chair_01',
    'Library_-_Chess_Set___board',
    'Library_-_Chess_Table___side_table_tall_01',
    'Library_-_Clock___vintage_grandfather_clock_01_Body',
    'Library_-_Clock___vintage_grandfather_clock_01_HourHand',
    'Library_-_Clock___vintage_grandfather_clock_01_MinuteHand',
    'Library_-_Footstool___Ottoman_01',
    'Library_-_Main_Sofa___sofa_03',
    'Library_-_Plant_East___pachira_aquatica_01_bark_a',
    'Library_-_Plant_East___pachira_aquatica_01_bark_b',
    'Library_-_Plant_East___pachira_aquatica_01_bark_c',
    'Library_-_Plant_East___pachira_aquatica_01_bark_d',
    'Library_-_Plant_East___pachira_aquatica_01_leaves_a',
    'Library_-_Plant_East___pachira_aquatica_01_leaves_b',
    'Library_-_Plant_East___pachira_aquatica_01_leaves_c',
    'Library_-_Plant_East___pachira_aquatica_01_leaves_d',
    'Library_-_Plant_West___potted_plant_01_leaves',
    'Library_-_Plant_West___potted_plant_01_pebbles',
    'Library_-_Plant_West___potted_plant_01_stem',
    'Library_-_Reading_Table_West___side_table_01',
    'Library_-_Side_Sofa___sofa_02_Base',
    'Library_-_Side_Sofa___sofa_02_Seat',
    'Library_-_Table_Books___book_hardcover_01_cover02',
    'Library_-_Table_Books___book_hardcover_01_cover06',
    'Library_-_Table_Books___book_hardcover_01_cover07',
    'Library_-_Table_Books___book_hardcover_01_cover08',
    'Library_-_Table_Books___book_hardcover_01_cover13',
    'Library_-_Table_Books___book_hardcover_01_cover15',
    'Library_-_Table_Books___book_hardcover_01_cover23',
    'Library_-_Table_Books___book_hardcover_01_cover24',
    'Library_-_Table_Books___book_hardcover_01_cover29',
    'Library_-_Table_Books___book_hardcover_01_cover34',
    'Library_-_Table_Books___book_hardcover_01_cover35',
    'Library_-_Table_Books___book_hardcover_01_cover36',
    'Library_-_Table_Books___book_hardcover_01_cover37',
    'Library_-_Table_Books___book_hardcover_01_cover41',
    'Library_-_Table_Books___book_hardcover_01_cover42',
    'Library_-_Table_Books___book_hardcover_01_cover47',
    'Library_-_Table_Books___book_hardcover_01_cover48',
    'Library_-_Table_Books___book_hardcover_01_cover49',
    'Library_-_Table_Books___book_hardcover_01_cover51',
    'Library_-_Table_Books___book_hardcover_01_cover54',
    'Library_-_Table_Books___book_hardcover_01_cover62',
    'Library_-_Table_Books___book_hardcover_01_cover65',
    'Library_-_Table_Books___book_hardcover_01_cover66',
    'Library_-_Table_Books___book_hardcover_01_cover68',
    'Library_-_Table_Books___book_hardcover_01_cover69',
    'Library_-_Table_Books___book_hardcover_01_cover75',
    'Library_-_Table_Books___book_hardcover_01_cover79',
    'Library_-_Table_Books___book_hardcover_01_cover80',
    'Library_-_Table_Books___book_hardcover_01_cover83',
    'Library_-_Table_Books___book_hardcover_01_cover85',
    'Library_-_Table_Books___book_hardcover_01_cover87',
    'Library_-_Table_Books___book_softcover_01_cover88',
    'Library_-_Table_Books___catalogue_hardcover_01_cover03',
    'Library_-_Table_Books___catalogue_hardcover_01_cover44',
    'Library_-_Table_Books___catalogue_hardcover_01_cover55',
    'Library_-_Table_Books___catalogue_hardcover_01_cover60',
    'Lounge_-_Bottles___wine_bottles_01_alsace',
    'Lounge_-_Bottles___wine_bottles_01_bordeaux',
    'Lounge_-_Bottles___wine_bottles_01_burgundy',
    'Lounge_-_Bottles___wine_bottles_01_champagne',
    'Lounge_-_Chair_A___GreenChair_01',
    'Lounge_-_Coffee_Table___coffee_table_round_01',
    'Lounge_-_Drinks_Table___side_table_tall_01',
    'Lounge_-_Ottoman___Ottoman_01',
    'Lounge_-_Plant___potted_plant_01_leaves',
    'Lounge_-_Plant___potted_plant_01_pebbles',
    'Lounge_-_Plant___potted_plant_01_stem',
    'Lounge_-_Side_Sofa___sofa_02_Base',
    'Lounge_-_Side_Sofa___sofa_02_Seat',
    'Lounge_-_Sofa___sofa_03',
    'Meadow_-_Dense_fine_grass_blade_clusters',
    'Meadow_-_Organic_tree_and_vine_planting_beds',
    'Meandering_meadow_knolls_-_tile_path_reveal',
    'Media_-_Console___gaming_console',
    'Media_-_Console___gaming_console_lid',
    'Media_-_Main_Sofa___sofa_03',
    'Media_-_Plant___potted_plant_01_leaves',
    'Media_-_Plant___potted_plant_01_pebbles',
    'Media_-_Plant___potted_plant_01_stem',
    'Media_-_Side_Sofa___sofa_02_Base',
    'Media_-_Side_Sofa___sofa_02_Seat',
    'Patio_Pitcher_-_Clear_glass_with_handle_and_pouring_spout',
    'Patio_Pitcher_-_Iced_tea_and_floating_ice',
    'Pergola_-_Ivory_wedding_drapes',
    'Scale_Reference_-_Aya__Seated__Sun_Deck_',
    'Second_Drink_-_Hollow_Glass_Tumbler',
    'Sophia_-_Standing_friend_-_Renderpeople',
    'Wailau_-_Amphitheatre_Wall',
    'Wailau_-_Pacific',
    'Wailau_-_Plateau',
    'Wailau_-_Valley_Floor',
    'Wailau_-_Waterfall_01',
    'Wailau_-_Waterfall_02',
    'Wailau_-_Waterfall_03',
    'Wailau_-_Waterfall_04',
    'Wailau_-_Waterfall_05',
    'Wailau_-_Waterfall_06',
    'Wailau_-_Waterfall_07',
    'Wailau_-_Waterfall_08',
    'Wailau_-_Waterfall_09',
    'Wailau_-_Waterfall_10',
    'Water_feature_-_Clear_lily_pond',
    'Water_feature_-_Dark_natural_pond_bed',
    'Water_feature_-_Gentle_cascade_01',
    'Water_feature_-_Gentle_cascade_02',
    'Water_feature_-_Lily_pads_and_blossoms',
    'Water_feature_-_River_stone_pond_rim_and_cascade',
    'Wedding_arbor_-_Trained_grape_vines__lobed_leaves_and_hanging_fruit',
]

EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F007 ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

want = set(LABELS)
killed = []
for a in eas.get_all_level_actors():
    if a.get_actor_label() in want:
        eas.destroy_actor(a)
        killed.append(a.get_actor_label())
log('destroyed %d actor instances (%d unique labels, expected %d)'
    % (len(killed), len(set(killed)), EXPECTED))
stray = sorted(want - set(killed))
if stray:
    log('WARNING: %d labels not found in the level: %s' % (len(stray), stray))

before = set(eas.get_all_level_actors())
mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
src = unreal.InterchangeManager.create_source_data(GLB)
p = unreal.ImportAssetParameters()
p.is_automated = True
p.replace_existing = True
ok = mgr.import_scene(DEST, src, p)
new = [a for a in eas.get_all_level_actors() if a not in before]
log('import ok=%s new actors=%d (expect %d)' % (ok, len(new), EXPECTED))

by_label = {}
for a in new:
    by_label.setdefault(a.get_actor_label(), []).append(a)
missing = sorted(want - set(by_label))
extra = sorted(set(by_label) - want)
dups = sorted(l for l, v in by_label.items() if len(v) > 1)
log('label check: missing=%d extra=%d duplicate=%d' % (len(missing), len(extra), len(dups)))
if missing:
    log('  MISSING: %s' % missing[:10])
if extra:
    log('  EXTRA: %s' % extra[:10])

ncol = 0
for a in new:
    col = None
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        try:
            col = comp.is_collision_enabled()
        except Exception:
            col = None
        break
    ncol += 1 if col else 0
log('new actors with collision enabled: %d/%d' % (ncol, len(new)))

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved; imported %d labels' % len(by_label))
unreal.SystemLibrary.quit_editor()
