"""xa8 diagnostic: open Lvl_AirShip headless (-nullrhi commandlet), report engine/level facts. Read-only.
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this> -nullrhi -unattended -nosplash
Writes out/open_diag_xa8.json."""
import unreal, json, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
res = {}
try:
    res['engine_version'] = str(unreal.SystemLibrary.get_engine_version())
except Exception as e:
    res['engine_version_err'] = str(e)

world = unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
res['map_loaded'] = world is not None
res['world_name'] = world.get_name() if world else None

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
res['actor_count'] = len(actors)
res['actor_classes'] = {}
for a in actors:
    cls = a.get_class().get_name()
    res['actor_classes'][cls] = res['actor_classes'].get(cls, 0) + 1

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'open_diag_xa8.json'), 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('XA8_OPEN_DIAG done: loaded=%s actors=%d' % (res['map_loaded'], res['actor_count']))
unreal.SystemLibrary.quit_editor()