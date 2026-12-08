"""Surgically replace the 61 oas-f004 actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f004.py. The September 'main' chunk came from the lost Structural
Complete blend and 240/270 of its primitives are missing from the current master, so a whole-chunk
re-import would gut the level. This destroys exactly the 61 actors this task touches (the other 61
unwrapped hierarchies were never in the level - ue_probe_oas_f004.py), imports the 61-actor glb,
and leaves PlayerStart + everything else alone. The UV layers are the only change: geometry,
transforms and materials are untouched, so collision and walk results must not move.
Labels are matched exactly, not canonically (canon() collapses the strawberry variants, f003).
Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f004.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f004.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Drink_-_Hollow_Glass_Tumbler',
    'Edible_wedding_border_-_Strawberries_-4_25_-1_3',
    'Edible_wedding_border_-_Strawberries_-4_25_1_3',
    'Edible_wedding_border_-_Strawberries_4_25_-1_3',
    'Edible_wedding_border_-_Strawberries_4_25_1_3',
    'Grape_vines_-_Grounded_lower_stems',
    'Lower_Deck_-_Circular_Interior_Wall',
    'Lower_Deck_-_Pipe_Partition_01',
    'Lower_Deck_-_Pipe_Partition_02',
    'Lower_Deck_-_Pipe_Partition_03',
    'Lower_Deck_-_Pipe_Partition_04',
    'Lower_Deck_-_Pipe_Partition_05',
    'Lower_Deck_-_Pipe_Partition_06',
    'Lower_Deck_-_Pipe_Partition_07',
    'Lower_Deck_-_Pipe_Partition_08',
    'Lower_Deck_Glass_Window_01',
    'Lower_Deck_Glass_Window_02',
    'Lower_Deck_Glass_Window_03',
    'Lower_Deck_Glass_Window_04',
    'Lower_Deck_Glass_Window_05',
    'Lower_Deck_Glass_Window_06',
    'Lower_Deck_Glass_Window_07',
    'Lower_Deck_Glass_Window_08',
    'Meadow_-_Dense_fine_grass_blade_clusters',
    'Meadow_-_Organic_tree_and_vine_planting_beds',
    'Meandering_meadow_knolls_-_tile_path_reveal',
    'Natural_root_flares_-_orchard_and_palms',
    'Patio_Pitcher_-_Clear_glass_with_handle_and_pouring_spout',
    'Patio_Pitcher_-_Iced_tea_and_floating_ice',
    'Pergola_-_Ivory_wedding_drapes',
    'Second_Drink_-_Hollow_Glass_Tumbler',
    'Upper_Deck_Glass_Window_01',
    'Upper_Deck_Glass_Window_02',
    'Upper_Deck_Glass_Window_03',
    'Upper_Deck_Glass_Window_04',
    'Upper_Deck_Glass_Window_05',
    'Upper_Deck_Glass_Window_06',
    'Upper_Deck_Glass_Window_07',
    'Upper_Deck_Glass_Window_08',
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
    'Wedding_grape_pergola_-_Oak_frame',
]
log = lambda *a: unreal.log_warning('OAS_F004 ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

killed = []
for a in eas.get_all_level_actors():
    if a.get_actor_label() in LABELS:
        eas.destroy_actor(a)
        killed.append(a.get_actor_label())
log('destroyed %d/%d actors' % (len(killed), len(LABELS)))
if len(killed) != len(LABELS):
    log('WARNING: expected to destroy %d actors, destroyed %d: %s' % (
        len(LABELS), len(killed), sorted(set(LABELS) - set(killed))))

before = set(eas.get_all_level_actors())
mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
src = unreal.InterchangeManager.create_source_data(GLB)
p = unreal.ImportAssetParameters()
p.is_automated = True
p.replace_existing = True
ok = mgr.import_scene(DEST, src, p)
new = [a for a in eas.get_all_level_actors() if a not in before]
log('import ok=%s new actors=%d' % (ok, len(new)))

ncol = 0
for a in new:
    lbl = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    col = None
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        try:
            col = comp.is_collision_enabled()
        except Exception:
            col = None
        break
    ncol += 1 if col else 0
    log('  actor %r bounds centre (%.0f, %.0f, %.0f) collision=%s' % (lbl, o.x, o.y, o.z, col))
log('new actors with collision enabled: %d/%d' % (ncol, len(new)))

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved; new actor labels = %s' % sorted(a.get_actor_label() for a in new))
unreal.SystemLibrary.quit_editor()
