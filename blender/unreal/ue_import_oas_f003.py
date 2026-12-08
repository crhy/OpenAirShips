"""Surgically replace the 15 oas-f003 prop actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f003.py. The September 'main' chunk came from the lost Structural
Complete blend and 240/270 of its primitives are missing from the current master, so a whole-chunk
re-import would gut the level. This destroys exactly the fifteen actors this task touches, imports
the fifteen-actor glb, and leaves PlayerStart + everything else alone. The other 19 moved
hierarchies were never in the level (ue_probe_oas_f003.py), so there is nothing to replace for them.
Labels are matched exactly, not canonically: canon() collapses the four strawberry variants
('-4.25' and '4.25' both reduce to '_4_25'), so a canonical rename would collide them.
Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f003.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f003.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Bathroom_Aft_-_Stool',
    'Bathroom_Forward_-_Stool',
    'Edible_wedding_border_-_Strawberries_4_25_1_3',
    'Edible_wedding_border_-_Strawberries_4_25_-1_3',
    'Edible_wedding_border_-_Strawberries_-4_25_1_3',
    'Edible_wedding_border_-_Strawberries_-4_25_-1_3',
    'Kitchen_-_Lemons',
    'Library_-_Bust',
    'Library_-_Coffee_Table',
    'Library_-_Horse',
    'Library_-_Vase',
    'Lounge_-_Tea',
    'Media_-_Coffee_Table',
    'Water_feature_-_Gentle_cascade_01',
    'Water_feature_-_River_stone_pond_rim_and_cascade',
]
log = lambda *a: unreal.log_warning('OAS_F003 ' + ' '.join(str(x) for x in a))

eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

killed = []
for a in eas.get_all_level_actors():
    if a.get_actor_label() in LABELS:
        eas.destroy_actor(a)
        killed.append(a.get_actor_label())
log('destroyed %d/%d actors: %s' % (len(killed), len(LABELS), sorted(killed)))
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