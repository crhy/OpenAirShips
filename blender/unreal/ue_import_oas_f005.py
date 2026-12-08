"""Surgically replace the 35 oas-f005 hierarchies in /Game/AirShip/Lvl_AirShip (re-runnable).

Companion to blender/export_oas_f005.py. The September 'main' chunk came from the lost Structural
Complete blend and 240/270 of its primitives are missing from the current master, so a whole-chunk
re-import would gut the level (f003/f004 precedent). This destroys exactly the actors this task
touches, imports the 35-hierarchy glb, and leaves PlayerStart + everything else alone. Only the
35 hierarchies that are actually in the level are replaced; the other 26 settled props (15 Orchard
trees, the date palm, bedroom/kitchen/lounge/library/suite interior props) were never imported, so
importing them would ADD actors, including BLOCKING keyword 'tree'/'palm' actors deliberately
absent from the level (f004 lesson).

Hierarchy destroy list - the f003 lesson. f003 destroyed only the 15 ROOT labels, so the September
'___' mesh children survived next to the newly imported ones and the level now carries 18 duplicate
child actors (e.g. Library_-_Bust___marble_bust_01 x2: one at /Game/AirShip/lower1, one at
/Game/AirShip/main/airship_oas_f003). Three of the 35 here are hierarchies, so this script destroys
the root AND every '<root>___<child>' label, which also clears the stale Library_-_Bust duplicate.
Labels are matched exactly, never canonically (canon() collapses variants, f002/f003).
Run via the UnrealEditor-Cmd commandlet:  -ExecCmds="py <abs>/ue_import_oas_f005.py"
"""
import unreal

LEVEL = '/Game/AirShip/Lvl_AirShip'
GLB = '/media/rhy/data/OpenAirShipsUE/Import/airship_oas_f005.glb'
DEST = '/Game/AirShip/main'
ROOTS = [
    'Bathroom_Aft_-_Plant',
    'Bathroom_Forward_-_Plant',
    'Drink_-_Ice_Cube_04',
    'Library_-_Bust',
    'Pergola_-_Warm_bulb_-1_00',
    'Pergola_-_Warm_bulb_-1_01',
    'Pergola_-_Warm_bulb_-1_02',
    'Pergola_-_Warm_bulb_-1_03',
    'Pergola_-_Warm_bulb_-1_04',
    'Pergola_-_Warm_bulb_-1_05',
    'Pergola_-_Warm_bulb_-1_06',
    'Pergola_-_Warm_bulb_-1_07',
    'Pergola_-_Warm_bulb_-1_08',
    'Pergola_-_Warm_bulb_-1_09',
    'Pergola_-_Warm_bulb_-1_10',
    'Pergola_-_Warm_bulb_-1_11',
    'Pergola_-_Warm_bulb_-1_12',
    'Pergola_-_Warm_bulb_-1_13',
    'Pergola_-_Warm_bulb_-1_14',
    'Pergola_-_Warm_bulb_1_00',
    'Pergola_-_Warm_bulb_1_01',
    'Pergola_-_Warm_bulb_1_02',
    'Pergola_-_Warm_bulb_1_03',
    'Pergola_-_Warm_bulb_1_04',
    'Pergola_-_Warm_bulb_1_05',
    'Pergola_-_Warm_bulb_1_06',
    'Pergola_-_Warm_bulb_1_07',
    'Pergola_-_Warm_bulb_1_08',
    'Pergola_-_Warm_bulb_1_09',
    'Pergola_-_Warm_bulb_1_10',
    'Pergola_-_Warm_bulb_1_11',
    'Pergola_-_Warm_bulb_1_12',
    'Pergola_-_Warm_bulb_1_13',
    'Pergola_-_Warm_bulb_1_14',
    'Second_Drink_-_Ice_Cube_04',
]
# '<root>___<child>' labels observed in the level for the three hierarchies.
CHILDREN = [
    'Bathroom_Aft_-_Plant___potted_plant_02_dirt',
    'Bathroom_Aft_-_Plant___potted_plant_02_leaves',
    'Bathroom_Aft_-_Plant___potted_plant_02_pot',
    'Bathroom_Forward_-_Plant___potted_plant_02_dirt',
    'Bathroom_Forward_-_Plant___potted_plant_02_leaves',
    'Bathroom_Forward_-_Plant___potted_plant_02_pot',
    'Library_-_Bust___marble_bust_01',
]
LABELS = sorted(set(ROOTS) | set(CHILDREN))
log = lambda *a: unreal.log_warning('OAS_F005 ' + ' '.join(str(x) for x in a))


def is_touched(label):
    """True for a root label or any of its '___' children (prefix is exact, so
    Bathroom_Aft_-_Plant___ never catches Bathroom_Aft_-_Calathea___)."""
    if label in LABELS:
        return True
    return any(label.startswith(r + '___') for r in ROOTS)


eal = unreal.EditorAssetLibrary
unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

killed = []
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    if is_touched(lbl):
        eas.destroy_actor(a)
        killed.append(lbl)
log('destroyed %d actors (expected %d labels, %d instances incl. the stale bust duplicate)'
    % (len(killed), len(LABELS), len(LABELS) + 1))
stray = sorted(set(LABELS) - set(killed))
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
log('import ok=%s new actors=%d (expect 35 roots + 7 mesh children + maybe Scene)'
    % (ok, len(new)))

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

left = sorted(a.get_actor_label() for a in eas.get_all_level_actors() if is_touched(a.get_actor_label()))
dupes = len(left) - len(set(left))
log('post-import actors matching the touched set: %d (%d duplicate labels)' % (len(left), dupes))

unreal.EditorLoadingAndSavingUtils.save_map(world, LEVEL)
eal.save_directory('/Game/AirShip', only_if_is_dirty=True, recursive=True)
log('saved; new actor labels = %s' % sorted(a.get_actor_label() for a in new))
unreal.SystemLibrary.quit_editor()