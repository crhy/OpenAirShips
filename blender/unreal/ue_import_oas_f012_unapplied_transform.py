"""Surgically replace the 66 oas-f012 unapplied_transform actors in /Game/AirShip/Lvl_AirShip.

Companion to blender/export_oas_f012_unapplied_transform.py. The probe
(blender/unreal/out/ue_present_oas_f012.json) found ALL 66 non-hull objects present, real
StaticMeshActors, each matching exactly one actor label (0 absent, 0 duplicates). The hull
"Airship - Complete Exterior" is NOT in LABELS and is NOT touched: its UE actor stays on the
f008 mesh (f009 hull revert). PlayerStart and everything else is left alone.

Labels are the live actor labels from the probe dump (verified unique in
blender/unreal/out/ue_actors_oas_f012.json): most are the canon() form of the Blender name
([^0-9A-Za-z] -> '_'); the clock HourHand and Aya matched through canon too
('Library_-_Clock___vintage_grandfather_clock_01_HourHand', 'Scale_Reference_-_Aya__Seated__Sun_Deck_').

The glb was exported from the post-fix master (transforms applied, world geometry identical),
so this replaces the mesh datablocks behind the 66 actors with the transform-baked meshes.

Level backed up first (f008 lesson):
  cp /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip.umap \
     /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip_pre_f012.umap

Run via the UnrealEditor-Cmd commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_import_oas_f012_unapplied_transform.py"
      -nullrhi -unattended -nosplash -log
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f012_unapplied_transform.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Airship_-_Lower_Core_Segment_1-02',
    'Airship_-_Lower_Core_Segment_1-03',
    'Airship_-_Lower_Core_Segment_1-04',
    'Airship_-_Lower_Core_Segment_1-05',
    'Airship_-_Lower_Core_Segment_1-06',
    'Airship_-_Lower_Core_Segment_1-07',
    'Airship_-_Lower_Core_Segment_1-08',
    'Airship_-_Lower_Core_Segment_2-02',
    'Airship_-_Lower_Core_Segment_2-03',
    'Airship_-_Lower_Core_Segment_2-04',
    'Airship_-_Lower_Core_Segment_2-05',
    'Airship_-_Lower_Core_Segment_2-06',
    'Airship_-_Lower_Core_Segment_2-07',
    'Airship_-_Lower_Core_Segment_2-08',
    'Airship_-_Propulsion_Duct_02',
    'Airship_-_Propulsion_Duct_03',
    'Airship_-_Propulsion_Duct_04',
    'Airship_-_Propulsion_Duct_05',
    'Airship_-_Propulsion_Duct_06',
    'Airship_-_Propulsion_Duct_07',
    'Airship_-_Propulsion_Duct_08',
    'Airship_-_Sun_Deck_Core_Segment_1-02',
    'Airship_-_Sun_Deck_Core_Segment_1-03',
    'Airship_-_Sun_Deck_Core_Segment_1-04',
    'Airship_-_Sun_Deck_Core_Segment_1-05',
    'Airship_-_Sun_Deck_Core_Segment_1-06',
    'Airship_-_Sun_Deck_Core_Segment_1-07',
    'Airship_-_Sun_Deck_Core_Segment_1-08',
    'Airship_-_Sun_Deck_Core_Segment_2-02',
    'Airship_-_Sun_Deck_Core_Segment_2-03',
    'Airship_-_Sun_Deck_Core_Segment_2-04',
    'Airship_-_Sun_Deck_Core_Segment_2-05',
    'Airship_-_Sun_Deck_Core_Segment_2-06',
    'Airship_-_Sun_Deck_Core_Segment_2-07',
    'Airship_-_Sun_Deck_Core_Segment_2-08',
    'Central_Staircase_-_Curved_Segment_A',
    'Central_Staircase_-_Curved_Segment_B',
    'Central_Staircase_02_-_Curved_Segment_A',
    'Central_Staircase_02_-_Curved_Segment_B',
    'Central_Staircase_02_-_Main_Spiral',
    'Drink_-_Ice_Cube_02',
    'Drink_-_Ice_Cube_03',
    'Drink_-_Ice_Cube_04',
    'Library_-_Clock___vintage_grandfather_clock_01_HourHand',
    'Lower_Deck_Glass_Window_01',
    'Lower_Deck_Glass_Window_02',
    'Lower_Deck_Glass_Window_03',
    'Lower_Deck_Glass_Window_04',
    'Lower_Deck_Glass_Window_05',
    'Lower_Deck_Glass_Window_06',
    'Lower_Deck_Glass_Window_07',
    'Lower_Deck_Glass_Window_08',
    'Scale_Reference_-_Aya__Seated__Sun_Deck_',
    'Second_Drink_-_Ice_Cube_02',
    'Second_Drink_-_Ice_Cube_03',
    'Second_Drink_-_Ice_Cube_04',
    'Sophia_-_Standing_friend_-_Renderpeople',
    'Sun_Deck_-_White_Plastic_Patio_Chair',
    'Upper_Deck_Glass_Window_01',
    'Upper_Deck_Glass_Window_02',
    'Upper_Deck_Glass_Window_03',
    'Upper_Deck_Glass_Window_04',
    'Upper_Deck_Glass_Window_05',
    'Upper_Deck_Glass_Window_06',
    'Upper_Deck_Glass_Window_07',
    'Upper_Deck_Glass_Window_08',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F012 ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

want = set(LABELS)
assert len(want) == EXPECTED, 'duplicate labels in LABELS'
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