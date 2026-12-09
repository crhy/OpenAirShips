"""Surgically replace the 15 oas-f011 loose-vert actors in /Game/AirShip/Lvl_AirShip.

Companion to blender/export_oas_f011_loose_verts.py. The probe
(blender/unreal/out/ue_present_oas_f011.json) found 15 of the 19 loose objects present, all
real StaticMeshActors, each matching exactly one actor label. The other 4 are NOT touched:
they have no actor in the level, their fix stays blend-only (f004 lesson: importing an absent
actor ADDS it).

Labels are UE-sanitised Blender names: every char not in [A-Za-z0-9_-] -> '_'. Verified
against the live actor dump - all 15 computed labels match exactly one actor each, and the
4 absent names match none. PlayerStart and everything else is left alone.

Run via the UnrealEditor-Cmd commandlet:
  /media/rhy/data/Linux_Unreal_Engine_5.8.0/Engine/Binaries/Linux/UnrealEditor-Cmd
      /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject
      -ExecCmds="py <abs>/ue_import_oas_f011_loose_verts.py" -nullrhi -unattended -nosplash -log
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f011_loose_verts.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Dining_-_Chair_E1___dining_chair_02',
    'Dining_-_Chair_E2___dining_chair_02',
    'Dining_-_Chair_E3___dining_chair_02',
    'Dining_-_Chair_E4___dining_chair_02',
    'Dining_-_Chair_W1___dining_chair_02',
    'Dining_-_Chair_W2___dining_chair_02',
    'Dining_-_Chair_W3___dining_chair_02',
    'Dining_-_Chair_W4___dining_chair_02',
    'Kitchen_-_Chair_N1___dining_chair_02',
    'Kitchen_-_Chair_N2___dining_chair_02',
    'Kitchen_-_Chair_N3___dining_chair_02',
    'Kitchen_-_Chair_S1___dining_chair_02',
    'Kitchen_-_Chair_S2___dining_chair_02',
    'Kitchen_-_Chair_S3___dining_chair_02',
    'Library_-_Clock___vintage_grandfather_clock_01_Body',
]
EXPECTED = len(LABELS)
log = lambda *a: unreal.log_warning('OAS_F011 ' + ' '.join(str(x) for x in a))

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