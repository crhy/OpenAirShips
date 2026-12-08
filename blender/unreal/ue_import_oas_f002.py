"""Surgically replace the 40 oas-f002 hull actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f002.py. The September 'main' chunk came from the lost
Structural Complete blend and 240/270 of its primitives are missing from the current master, so a
whole-chunk re-import would gut the level. This destroys exactly the forty actors this task
touches, imports the forty-actor glb, and leaves PlayerStart + everything else alone.
Collision is deliberately left untouched: the task is UV-only, and neither 'core segment' nor
'duct' matches a WALKABLE/BLOCKING keyword in ue_audit.py, so no collision check applies.
Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f002.py"
"""
import re
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f002.glb'
DEST = '/Game/AirShip/main'
LABELS = (['Airship_-_Lower_Core_Segment_%d-%02d' % (s, i) for s in (1, 2) for i in range(1, 9)]
          + ['Airship_-_Sun_Deck_Core_Segment_%d-%02d' % (s, i) for s in (1, 2) for i in range(1, 9)]
          + ['Airship_-_Propulsion_Duct_%02d' % i for i in range(1, 9)])
log = lambda *a: unreal.log_warning('OAS_F002 ' + ' '.join(str(x) for x in a))


def canon(s):
    return re.sub(r'[^0-9A-Za-z]+', '_', str(s)).strip('_')


EXPECT = {canon(lbl): lbl for lbl in LABELS}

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
    log('WARNING: expected to destroy %d actors, destroyed %d' % (len(LABELS), len(killed)))

before = set(eas.get_all_level_actors())
mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
src = unreal.InterchangeManager.create_source_data(GLB)
p = unreal.ImportAssetParameters()
p.is_automated = True
p.replace_existing = True
ok = mgr.import_scene(DEST, src, p)
new = [a for a in eas.get_all_level_actors() if a not in before]
log('import ok=%s new actors=%d' % (ok, len(new)))

for a in new:
    lbl = a.get_actor_label()
    c = canon(lbl)
    if c in EXPECT and lbl != EXPECT[c]:
        a.set_actor_label(EXPECT[c])
        log('renamed %r -> %r' % (lbl, EXPECT[c]))
    o, e = a.get_actor_bounds(False)
    log('  actor %r bounds centre (%.0f, %.0f, %.0f)' % (a.get_actor_label(), o.x, o.y, o.z))

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved; new actor labels = %s' % sorted(a.get_actor_label() for a in new))
unreal.SystemLibrary.quit_editor()