"""Surgically replace the 106 oas-f008 ngon actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f008_ngons.py. The probe (ue_present_oas_f008.json) found 107 of
the 200 ngon objects present; 106 are real StaticMeshActors and 1 ('Kitchen') is the meshless
Actor placeholder f006 excluded, so Kitchen stays absent-from-export (blend-only fix). This
destroys exactly the 106 labels the flat glb re-imports (all exact-1, no duplicate labels this
round), imports airship_oas_f008_ngons.glb into /Game/AirShip/main, and leaves PlayerStart +
everything else alone (f004 lesson: importing absent actors ADDS them).

Labels are UE-sanitized Blender names: every char not in [A-Za-z0-9_-] -> '_' (verified against
the live level: all 106 computed labels match exactly one actor each). The glb node names are the
raw Blender names, so the round-trip reproduces the same labels.

Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f008_ngons.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f008_ngons.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Airship_-_Complete_Exterior',
    'Airship_-_Lower_Core_Segment_1-01',
    'Airship_-_Lower_Core_Segment_1-02',
    'Airship_-_Lower_Core_Segment_1-03',
    'Airship_-_Lower_Core_Segment_1-04',
    'Airship_-_Lower_Core_Segment_1-05',
    'Airship_-_Lower_Core_Segment_1-06',
    'Airship_-_Lower_Core_Segment_1-07',
    'Airship_-_Lower_Core_Segment_1-08',
    'Airship_-_Lower_Core_Segment_2-01',
    'Airship_-_Lower_Core_Segment_2-02',
    'Airship_-_Lower_Core_Segment_2-03',
    'Airship_-_Lower_Core_Segment_2-04',
    'Airship_-_Lower_Core_Segment_2-05',
    'Airship_-_Lower_Core_Segment_2-06',
    'Airship_-_Lower_Core_Segment_2-07',
    'Airship_-_Lower_Core_Segment_2-08',
    'Airship_-_Propulsion_Duct_01',
    'Airship_-_Propulsion_Duct_02',
    'Airship_-_Propulsion_Duct_03',
    'Airship_-_Propulsion_Duct_04',
    'Airship_-_Propulsion_Duct_05',
    'Airship_-_Propulsion_Duct_06',
    'Airship_-_Propulsion_Duct_07',
    'Airship_-_Propulsion_Duct_08',
    'Airship_-_Sun_Deck_Core_Segment_1-01',
    'Airship_-_Sun_Deck_Core_Segment_1-02',
    'Airship_-_Sun_Deck_Core_Segment_1-03',
    'Airship_-_Sun_Deck_Core_Segment_1-04',
    'Airship_-_Sun_Deck_Core_Segment_1-05',
    'Airship_-_Sun_Deck_Core_Segment_1-06',
    'Airship_-_Sun_Deck_Core_Segment_1-07',
    'Airship_-_Sun_Deck_Core_Segment_1-08',
    'Airship_-_Sun_Deck_Core_Segment_2-01',
    'Airship_-_Sun_Deck_Core_Segment_2-02',
    'Airship_-_Sun_Deck_Core_Segment_2-03',
    'Airship_-_Sun_Deck_Core_Segment_2-04',
    'Airship_-_Sun_Deck_Core_Segment_2-05',
    'Airship_-_Sun_Deck_Core_Segment_2-06',
    'Airship_-_Sun_Deck_Core_Segment_2-07',
    'Airship_-_Sun_Deck_Core_Segment_2-08',
    'Central_Staircase_-_Curved_Segment_A',
    'Central_Staircase_02_-_Curved_Segment_A',
    'Dining_-_Chair_E1___dining_chair_02',
    'Dining_-_Chair_E2___dining_chair_02',
    'Dining_-_Chair_E3___dining_chair_02',
    'Dining_-_Chair_E4___dining_chair_02',
    'Dining_-_Chair_W1___dining_chair_02',
    'Dining_-_Chair_W2___dining_chair_02',
    'Dining_-_Chair_W3___dining_chair_02',
    'Dining_-_Chair_W4___dining_chair_02',
    'Drink_-_Cork_Coaster',
    'Drink_-_Iced_Tea',
    'Drink_-_Paper_Straw',
    'Grape_vines_-_Grounded_lower_stems',
    'Kitchen_-_Chair_N1___dining_chair_02',
    'Kitchen_-_Chair_N2___dining_chair_02',
    'Kitchen_-_Chair_N3___dining_chair_02',
    'Kitchen_-_Chair_S1___dining_chair_02',
    'Kitchen_-_Chair_S2___dining_chair_02',
    'Kitchen_-_Chair_S3___dining_chair_02',
    'Library_-_Chess_Set___piece_bishop_black_01',
    'Library_-_Chess_Set___piece_bishop_black_02',
    'Library_-_Chess_Set___piece_bishop_white_01',
    'Library_-_Chess_Set___piece_bishop_white_02',
    'Library_-_Chess_Set___piece_knight_black_01',
    'Library_-_Chess_Set___piece_knight_black_02',
    'Library_-_Chess_Set___piece_knight_white_01',
    'Library_-_Chess_Set___piece_knight_white_02',
    'Library_-_Chess_Table___side_table_tall_01',
    'Library_-_Clock___vintage_grandfather_clock_01_HourHand',
    'Library_-_Lounge_Chair___mid_century_lounge_chair',
    'Library_-_Main_Sofa___sofa_03',
    'Library_-_Plant_East___pachira_aquatica_01_bark_a',
    'Library_-_Table_Books___catalogue_softcover_01_cover10',
    'Library_-_Table_Books___catalogue_softcover_01_cover26',
    'Library_-_Table_Books___catalogue_softcover_01_cover57',
    'Library_-_Tea_Set___tea_set_01_plate_large_square_01',
    'Library_-_Tea_Set___tea_set_01_teapot_01',
    'Lounge_-_Chair_B___mid_century_lounge_chair',
    'Lounge_-_Drinks_Table___side_table_tall_01',
    'Lounge_-_Sofa___sofa_03',
    'Lounge_-_Tea___tea_set_01_plate_large_square_01',
    'Lounge_-_Tea___tea_set_01_teapot_01',
    'Lower_Deck_-_Bathroom_Aft_Fittings',
    'Lower_Deck_-_Bathroom_Forward_Fittings',
    'Media_-_Lounge_Chair___mid_century_lounge_chair',
    'Media_-_Main_Sofa___sofa_03',
    'Natural_root_flares_-_orchard_and_palms',
    'Patio_Pitcher_-_Clear_glass_with_handle_and_pouring_spout',
    'Patio_Table_-_Round_Molded_Top',
    'Patio_Table_-_Underside_Apron',
    'Second_Drink_-_Cork_Coaster',
    'Second_Drink_-_Iced_Tea',
    'Second_Drink_-_Paper_Straw',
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
    'Wedding_arbor_-_Trained_grape_vines__lobed_leaves_and_hanging_fruit',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F008 ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

want = set(LABELS)
killed = []
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    if lbl in want:
        eas.destroy_actor(a)
        killed.append(lbl)
log('destroyed %d actor instances (%d unique labels, expected %d)' % (len(killed), len(set(killed)), EXPECTED))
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
