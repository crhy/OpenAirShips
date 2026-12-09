"""oas-f009 hull revert: put the f008 hull mesh back on Lvl_AirShip's hull actor.

The f009 hull fill (323 boundary edges closed) puts a collision sliver where the helix1
walker capsule sits (probe walk_probe_f009.json: f009 hull nz=0.175 blocks the trace, f008
Main_Floor nz=1.0 gave the support), dropping the walk 8/9 -> 6/9. The hull fix stays in the
blend (its audit id is gated); this reverts only the UE actor to the f008 mesh exported by
blender/export_oas_f009_hull_f008.py. Destroys exactly one actor (Airship_-_Complete_Exterior),
imports the 1-node glb with replace_existing, verifies the label + collision, saves.

Run via commandlet: -ExecCmds="py <abs>/ue_revert_oas_f009_hull.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f009_hull_f008.glb'
DEST = '/Game/AirShip/main'
LABEL = 'Airship_-_Complete_Exterior'
log = lambda *a: unreal.log_warning('OAS_F009_REVERT ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

killed = 0
for a in eas.get_all_level_actors():
    if a.get_actor_label() == LABEL:
        eas.destroy_actor(a)
        killed += 1
log('destroyed hull actors: %d (expect 1)' % killed)
assert killed == 1, 'expected exactly 1 hull actor, got %d' % killed

before = set(eas.get_all_level_actors())
mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
src = unreal.InterchangeManager.create_source_data(GLB)
p = unreal.ImportAssetParameters()
p.is_automated = True
p.replace_existing = True
ok = mgr.import_scene(DEST, src, p)
new = [a for a in eas.get_all_level_actors() if a not in before]
labels = sorted(a.get_actor_label() for a in new)
log('import ok=%s new actors=%d labels=%s' % (ok, len(new), labels))
hull_new = [a for a in new if a.get_actor_label() == LABEL]
assert len(hull_new) == 1 and set(labels) <= {LABEL, 'Scene'}, \
    'unexpected import result: %s' % labels

ncol = 0
for comp in hull_new[0].get_components_by_class(unreal.StaticMeshComponent):
    try:
        ncol += 1 if comp.is_collision_enabled() else 0
    except Exception:
        pass
log('hull collision enabled: %d/1' % ncol)

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved hull revert')
unreal.SystemLibrary.quit_editor()