"""Surgically replace the 27 oas-f013 zero-area actors in /Game/AirShip/Lvl_AirShip.

Companion to blender/export_oas_f013_zeroarea_clean.py. The probe
(blender/unreal/out/ue_present_oas_f013.json) found 30 of the 139 zero-area objects in the level;
27 were dissolved by the blend fix and are reimported here. The 3 present-but-not-clearable
objects (book_hardcover_01_cover36/42/65) are NOT touched. The hull "Airship - Complete Exterior"
is NOT in LABELS and is NOT touched: its UE actor stays on the f008 mesh (f009 hull revert).
The 109 absent objects are blend-only. PlayerStart and everything else is left alone.

Labels are the live actor labels from the probe dump (verified unique in
blender/unreal/out/ue_actors_oas_f013.json): each is the canon() form of the Blender name
([^0-9A-Za-z-] -> '_'); the chess board matched through canon too
('Library_-_Chess_Set___board', its exact label carries the pipe).

The glb was exported from the post-fix master with the dissolved zero-area faces gone, so this
replaces the mesh datablocks behind the 27 actors with the cleaned meshes. Mesh usage was checked:
each of the 27 StaticMesh assets is referenced by exactly one actor (the one replaced), so no
other actor's geometry changes.

Level backed up first (f008 lesson):
  cp /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip.umap \
     /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip_pre_f013.umap

Run via the UnrealEditor-Cmd commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_import_oas_f013_zeroarea_clean.py"
      -nullrhi -unattended -nosplash -log
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f013_zeroarea_clean.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Drink_-_Hollow_Glass_Tumbler',
    'Library_-_Chess_Set___board',
    'Library_-_Table_Books___book_hardcover_01_cover02',
    'Library_-_Table_Books___book_hardcover_01_cover06',
    'Library_-_Table_Books___book_hardcover_01_cover07',
    'Library_-_Table_Books___book_hardcover_01_cover08',
    'Library_-_Table_Books___book_hardcover_01_cover24',
    'Library_-_Table_Books___book_hardcover_01_cover29',
    'Library_-_Table_Books___book_hardcover_01_cover35',
    'Library_-_Table_Books___book_hardcover_01_cover37',
    'Library_-_Table_Books___book_hardcover_01_cover41',
    'Library_-_Table_Books___book_hardcover_01_cover47',
    'Library_-_Table_Books___book_hardcover_01_cover48',
    'Library_-_Table_Books___book_hardcover_01_cover49',
    'Library_-_Table_Books___book_hardcover_01_cover51',
    'Library_-_Table_Books___book_hardcover_01_cover54',
    'Library_-_Table_Books___book_hardcover_01_cover68',
    'Library_-_Table_Books___book_hardcover_01_cover69',
    'Library_-_Table_Books___book_hardcover_01_cover79',
    'Library_-_Table_Books___book_hardcover_01_cover80',
    'Library_-_Table_Books___book_hardcover_01_cover85',
    'Library_-_Table_Books___book_hardcover_01_cover87',
    'Library_-_Table_Books___catalogue_hardcover_01_cover03',
    'Library_-_Table_Books___catalogue_hardcover_01_cover55',
    'Patio_Pitcher_-_Clear_glass_with_handle_and_pouring_spout',
    'Patio_Pitcher_-_Iced_tea_and_floating_ice',
    'Second_Drink_-_Hollow_Glass_Tumbler',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F013 ' + ' '.join(str(x) for x in a))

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