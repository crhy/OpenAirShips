"""Surgically replace the 228 oas-f006 lightmap_uv actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f006.py. The 601 lightmap_uv objects only exist in the level where
they were imported before; the other 371 (and the 2 special cases: 'Kitchen' = meshless Actor
placeholder, 'Library - Horse | horse_statue_01' = SkeletalMeshActor x2) are absent and must stay
absent (f004 lesson: importing absent actors ADDS them and can introduce blocking issues). This
destroys exactly the 228 labels the flat glb re-imports (exact match; 244 actor instances incl. the
16 duplicate labels from the f003/f005 history), imports airship_oas_f006.glb into /Game/AirShip/main,
and leaves PlayerStart + everything else alone.

Labels are UE-sanitized Blender names: every char not in [A-Za-z0-9_-] -> '_' (verified against the
level: Aya's '(...)' and the f004 strawberries' '.' both map to '_'; '|' -> '_', spaces -> '_',
'-', '_' kept). The glb node names are the raw Blender names, so the round-trip reproduces the same
labels (f005 precedent: node 'Bathroom Aft - Plant | potted_plant_02_dirt' -> actor
'Bathroom_Aft_-_Plant___potted_plant_02_dirt').

Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f006.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f006.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Bathroom_Aft_-_Plant___potted_plant_02_dirt',
    'Bathroom_Aft_-_Plant___potted_plant_02_leaves',
    'Bathroom_Aft_-_Plant___potted_plant_02_pot',
    'Bathroom_Aft_-_Stool___Ottoman_01',
    'Bathroom_Aft_-_Vase___ceramic_vase_02',
    'Bathroom_Forward_-_Plant___potted_plant_02_dirt',
    'Bathroom_Forward_-_Plant___potted_plant_02_leaves',
    'Bathroom_Forward_-_Plant___potted_plant_02_pot',
    'Bathroom_Forward_-_Stool___Ottoman_01',
    'Bathroom_Forward_-_Vase___ceramic_vase_02',
    'Bedroom_One_-_Side_Table___side_table_01',
    'Bedroom_Two_-_Side_Table___side_table_01',
    'Core_Cove_-_Ceiling_Reveal',
    'Dining',
    'Dining_-_Cake___strawberry_chocolate_cake',
    'Dining_-_Centre_Vase___ceramic_vase_02',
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
    'Dining_-_Plant___potted_plant_01_pot',
    'Dining_-_Plant___potted_plant_01_stem',
    'Drink_-_Cork_Coaster',
    'Drink_-_Ice_Cube_01',
    'Drink_-_Ice_Cube_02',
    'Drink_-_Ice_Cube_03',
    'Drink_-_Ice_Cube_04',
    'Drink_-_Iced_Tea',
    'Drink_-_Paper_Straw',
    'Family_Photograph_Wall',
    'Kitchen_-_Chair_N1___dining_chair_02',
    'Kitchen_-_Chair_N2___dining_chair_02',
    'Kitchen_-_Chair_N3___dining_chair_02',
    'Kitchen_-_Chair_S1___dining_chair_02',
    'Kitchen_-_Chair_S2___dining_chair_02',
    'Kitchen_-_Chair_S3___dining_chair_02',
    'Kitchen_-_Croissant___croissant',
    'Kitchen_-_Fruit_Bowl___food_pomegranate_01',
    'Kitchen_-_Lemons___lemon',
    'Kitchen_-_Plant___potted_plant_01_leaves',
    'Kitchen_-_Plant___potted_plant_01_pebbles',
    'Kitchen_-_Plant___potted_plant_01_pot',
    'Kitchen_-_Plant___potted_plant_01_stem',
    'Library_-_Arm_Chair___modern_arm_chair_01',
    'Library_-_Bust___marble_bust_01',
    'Library_-_Chess_Set___board',
    'Library_-_Chess_Set___piece_bishop_black_01',
    'Library_-_Chess_Set___piece_bishop_black_02',
    'Library_-_Chess_Set___piece_bishop_white_01',
    'Library_-_Chess_Set___piece_bishop_white_02',
    'Library_-_Chess_Set___piece_knight_black_01',
    'Library_-_Chess_Set___piece_knight_black_02',
    'Library_-_Chess_Set___piece_knight_white_01',
    'Library_-_Chess_Set___piece_knight_white_02',
    'Library_-_Chess_Set___piece_pawn_black_01',
    'Library_-_Chess_Set___piece_pawn_black_02',
    'Library_-_Chess_Set___piece_pawn_black_03',
    'Library_-_Chess_Set___piece_pawn_black_04',
    'Library_-_Chess_Set___piece_pawn_black_05',
    'Library_-_Chess_Set___piece_pawn_black_06',
    'Library_-_Chess_Set___piece_pawn_black_07',
    'Library_-_Chess_Set___piece_pawn_black_08',
    'Library_-_Chess_Set___piece_pawn_white_01',
    'Library_-_Chess_Set___piece_pawn_white_02',
    'Library_-_Chess_Set___piece_pawn_white_03',
    'Library_-_Chess_Set___piece_pawn_white_04',
    'Library_-_Chess_Set___piece_pawn_white_05',
    'Library_-_Chess_Set___piece_pawn_white_06',
    'Library_-_Chess_Set___piece_pawn_white_07',
    'Library_-_Chess_Set___piece_pawn_white_08',
    'Library_-_Chess_Set___piece_queen_black',
    'Library_-_Chess_Set___piece_queen_white',
    'Library_-_Chess_Set___piece_rook_black_01',
    'Library_-_Chess_Set___piece_rook_black_02',
    'Library_-_Chess_Set___piece_rook_white_01',
    'Library_-_Chess_Set___piece_rook_white_02',
    'Library_-_Chess_Table___side_table_tall_01',
    'Library_-_Clock___vintage_grandfather_clock_01_Body',
    'Library_-_Clock___vintage_grandfather_clock_01_HourHand',
    'Library_-_Clock___vintage_grandfather_clock_01_MinuteHand',
    'Library_-_Coffee_Table___modern_coffee_table_01',
    'Library_-_Footstool___Ottoman_01',
    'Library_-_Lounge_Chair___mid_century_lounge_chair',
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
    'Library_-_Plant_West___potted_plant_01_pot',
    'Library_-_Plant_West___potted_plant_01_stem',
    'Library_-_Reading_Table_West___side_table_01',
    'Library_-_Side_Sofa___sofa_02_Base',
    'Library_-_Side_Sofa___sofa_02_Seat',
    'Library_-_Tea_Set___tea_set_01_cup_small_01',
    'Library_-_Tea_Set___tea_set_01_cup_small_02',
    'Library_-_Tea_Set___tea_set_01_plate_large_circular_03',
    'Library_-_Tea_Set___tea_set_01_plate_large_square_01',
    'Library_-_Tea_Set___tea_set_01_saucer_circular_03',
    'Library_-_Tea_Set___tea_set_01_saucer_circular_04',
    'Library_-_Tea_Set___tea_set_01_sugar_cup_01',
    'Library_-_Tea_Set___tea_set_01_sugar_cup_01_lid',
    'Library_-_Tea_Set___tea_set_01_teapot_01',
    'Library_-_Tea_Set___tea_set_01_teapot_01_lid',
    'Library_-_Vase___antique_ceramic_vase_01',
    'Lounge_-_Bottles___wine_bottles_01_alsace',
    'Lounge_-_Bottles___wine_bottles_01_bordeaux',
    'Lounge_-_Bottles___wine_bottles_01_burgundy',
    'Lounge_-_Bottles___wine_bottles_01_champagne',
    'Lounge_-_Chair_A___GreenChair_01',
    'Lounge_-_Chair_B___mid_century_lounge_chair',
    'Lounge_-_Coffee_Table___coffee_table_round_01',
    'Lounge_-_Drinks_Table___side_table_tall_01',
    'Lounge_-_Goblets___brass_goblet_01',
    'Lounge_-_Goblets___brass_goblet_02',
    'Lounge_-_Goblets___brass_goblet_03',
    'Lounge_-_Ottoman___Ottoman_01',
    'Lounge_-_Plant___potted_plant_01_leaves',
    'Lounge_-_Plant___potted_plant_01_pebbles',
    'Lounge_-_Plant___potted_plant_01_pot',
    'Lounge_-_Plant___potted_plant_01_stem',
    'Lounge_-_Side_Sofa___sofa_02_Base',
    'Lounge_-_Side_Sofa___sofa_02_Seat',
    'Lounge_-_Sofa___sofa_03',
    'Lounge_-_Tea___tea_set_01_cup_small_01',
    'Lounge_-_Tea___tea_set_01_cup_small_02',
    'Lounge_-_Tea___tea_set_01_plate_large_circular_03',
    'Lounge_-_Tea___tea_set_01_plate_large_square_01',
    'Lounge_-_Tea___tea_set_01_saucer_circular_03',
    'Lounge_-_Tea___tea_set_01_saucer_circular_04',
    'Lounge_-_Tea___tea_set_01_sugar_cup_01',
    'Lounge_-_Tea___tea_set_01_sugar_cup_01_lid',
    'Lounge_-_Tea___tea_set_01_teapot_01',
    'Lounge_-_Tea___tea_set_01_teapot_01_lid',
    'Lower_Deck_-_Bathroom_Aft_Fittings',
    'Lower_Deck_-_Bathroom_Aft_Floor',
    'Lower_Deck_-_Bathroom_Forward_Fittings',
    'Lower_Deck_-_Bathroom_Forward_Floor',
    'Lower_Deck_-_Bedroom_One_Floor',
    'Lower_Deck_-_Bedroom_Two_Floor',
    'Lower_Deck_-_Kitchen_Floor',
    'Lower_Deck_-_Laundry_and_Utility_Floor',
    'Lower_Deck_-_Library_Bookcase_East',
    'Lower_Deck_-_Library_Bookcase_West',
    'Lower_Deck_-_Library_Floor',
    'Lower_Deck_-_Lounge_Floor',
    'Main_Ceiling_-_Chalk_Plaster',
    'Main_Ceiling_-_Perimeter_Light_Channel',
    'Media_-_Coffee_Table___modern_coffee_table_01',
    'Media_-_Console___gaming_console',
    'Media_-_Console___gaming_console_lid',
    'Media_-_Lounge_Chair___mid_century_lounge_chair',
    'Media_-_Main_Sofa___sofa_03',
    'Media_-_Plant___potted_plant_01_leaves',
    'Media_-_Plant___potted_plant_01_pebbles',
    'Media_-_Plant___potted_plant_01_pot',
    'Media_-_Plant___potted_plant_01_stem',
    'Media_-_Side_Sofa___sofa_02_Base',
    'Media_-_Side_Sofa___sofa_02_Seat',
    'Media_Lounge',
    'Patio_-_Second_White_Plastic_Chair',
    'Patio_Table_-_Round_Molded_Top',
    'Patio_Table_-_Splayed_Leg_01',
    'Patio_Table_-_Splayed_Leg_02',
    'Patio_Table_-_Splayed_Leg_03',
    'Patio_Table_-_Splayed_Leg_04',
    'Patio_Table_-_Underside_Apron',
    'Pergola_-_Warm_bulb_-1_00',
    'Pergola_-_Warm_bulb_-1_01',
    'Pergola_-_Warm_bulb_-1_02',
    'Pergola_-_Warm_bulb_-1_03',
    'Pergola_-_Warm_bulb_-1_04',
    'Pergola_-_Warm_bulb_-1_05',
    'Pergola_-_Warm_bulb_-1_06',
    'Pergola_-_Warm_bulb_-1_07',
    'Pergola_-_Warm_bulb_-1_08',
    'Pergola_-_Warm_bulb_-1_09',
    'Pergola_-_Warm_bulb_-1_10',
    'Pergola_-_Warm_bulb_-1_11',
    'Pergola_-_Warm_bulb_-1_12',
    'Pergola_-_Warm_bulb_-1_13',
    'Pergola_-_Warm_bulb_-1_14',
    'Pergola_-_Warm_bulb_1_00',
    'Pergola_-_Warm_bulb_1_01',
    'Pergola_-_Warm_bulb_1_02',
    'Pergola_-_Warm_bulb_1_03',
    'Pergola_-_Warm_bulb_1_04',
    'Pergola_-_Warm_bulb_1_05',
    'Pergola_-_Warm_bulb_1_06',
    'Pergola_-_Warm_bulb_1_07',
    'Pergola_-_Warm_bulb_1_08',
    'Pergola_-_Warm_bulb_1_09',
    'Pergola_-_Warm_bulb_1_10',
    'Pergola_-_Warm_bulb_1_11',
    'Pergola_-_Warm_bulb_1_12',
    'Pergola_-_Warm_bulb_1_13',
    'Pergola_-_Warm_bulb_1_14',
    'Scale_Reference_-_Aya__Seated__Sun_Deck_',
    'Second_Drink_-_Cork_Coaster',
    'Second_Drink_-_Ice_Cube_01',
    'Second_Drink_-_Ice_Cube_02',
    'Second_Drink_-_Ice_Cube_03',
    'Second_Drink_-_Ice_Cube_04',
    'Second_Drink_-_Iced_Tea',
    'Second_Drink_-_Paper_Straw',
    'Sophia_-_Standing_friend_-_Renderpeople',
    'Sun_Deck_-_White_Plastic_Patio_Chair',
    'Wailau_-_Mist_01',
    'Wailau_-_Mist_02',
    'Wailau_-_Mist_03',
    'Wailau_-_Mist_04',
    'Wailau_-_Mist_05',
    'Wailau_-_Mist_06',
    'Wailau_-_Mist_07',
    'Wailau_-_Mist_08',
    'Wailau_-_Mist_09',
    'Wailau_-_Mist_10',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F006 ' + ' '.join(str(x) for x in a))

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
log('destroyed %d actor instances (%d unique labels, expected %d; 16 labels have duplicates)'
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
