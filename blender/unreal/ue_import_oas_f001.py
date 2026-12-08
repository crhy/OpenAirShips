"""Surgically replace the 7 oas-f001 actors in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f001.py. The September 'main' chunk came from the lost
Structural Complete blend and 240/270 of its primitives are missing from the Metric Scale
master, so a whole-chunk re-import would gut the level. This destroys exactly the seven actors
this task touches, imports the seven-actor glb, and leaves PlayerStart + everything else alone.
Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f001.py"
"""
import re
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f001.glb'
DEST = '/Game/AirShip/main'
LABELS = [
    'Central_Staircase_-_Curved_Segment_A',
    'Central_Staircase_-_Curved_Segment_B',
    'Central_Staircase_-_Main_Spiral',
    'Central_Staircase_02_-_Curved_Segment_A',
    'Central_Staircase_02_-_Curved_Segment_B',
    'Central_Staircase_02_-_Main_Spiral',
    'Gym_-_Pool_Steps',
]
log = lambda *a: unreal.log_warning('OAS_F001 ' + ' '.join(str(x) for x in a))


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
log('destroyed %d/%d actors: %s' % (len(killed), len(LABELS), killed))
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
    log('  actor %r bounds centre %s' % (a.get_actor_label(), o))

n = 0
for a in new:
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        if sm is None:
            continue
        bs = sm.get_editor_property('body_setup')
        if bs:
            bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            sm.modify()
            n += 1
log('complex collision set on %d new meshes' % n)

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved; new actor labels = %s' % sorted(a.get_actor_label() for a in new))