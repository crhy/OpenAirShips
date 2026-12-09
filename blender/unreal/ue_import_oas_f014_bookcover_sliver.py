"""Surgically replace the 2 oas-f014 bookcover-sliver actors in /Game/AirShip/Lvl_AirShip.

Companion to blender/export_oas_f014_bookcover_sliver.py. The probe
(blender/unreal/out/ue_present_oas_f014.json) found 2 of the 10 sliver objects in the level -
the two Library - Table Books placements (canon labels, exact-match 0, matched through canon
like f013's Library covers). The other 8 sliver objects are blend-only (no UE actor to
update). The hull "Airship - Complete Exterior" is NOT in LABELS and is NOT touched
(entirely off-limits this round). PlayerStart and everything else is left alone.

The probe verified mesh usage: each of the 2 StaticMesh assets (Plane_034 / Plane_038 under
/Game/AirShip/main/airship_oas_f009_nonmanifold) is referenced by exactly one actor (the one
replaced), so no other actor's geometry changes.

The glb was exported from the post-fix master with the sliver-targeted collapse in the base
meshes (Plane.034 za 4->0, Plane.038 za 15->0), so this replaces the mesh datablocks behind
the 2 actors with the cleaned meshes.

Level backed up first (f008 lesson):
  cp /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip.umap \
     /media/rhy/data/OpenAirShipsUE/Content/AirShip/Lvl_AirShip_pre_f014.umap

Run via the UnrealEditor-Cmd commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/blender/unreal/ue_import_oas_f014_bookcover_sliver.py"
      -nullrhi -unattended -nosplash -log
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f014_bookcover_sliver.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Library_-_Table_Books___book_hardcover_01_cover62',
    'Library_-_Table_Books___catalogue_hardcover_01_cover60',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F014 ' + ' '.join(str(x) for x in a))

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