"""oas-u00 probe: what the -nullrhi commandlet sees in Lvl_AirShip. Read-only.
Run: UnrealEditor-Cmd <uproject> -run=pythonscript -script=<this> -nullrhi -unattended -nosplash
Writes out/probe.json (API names, actor census, kill-z location, hull bounds, PlayerStart)."""
import unreal, json, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'probe.json')
res = {}

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
res['world_name'] = world.get_name() if world else None
res['world_kill_attrs'] = [a for a in dir(world) if 'kill' in a.lower()] if world else []
try:
    ws = world.world_settings
    res['world_settings_class'] = ws.get_class().get_name() if ws else None
    res['world_settings_kill_attrs'] = [a for a in dir(ws) if 'kill' in a.lower()] if ws else []
except Exception as e:
    res['world_settings_err'] = str(e)

els_utils = [a for a in dir(unreal.EditorLoadingAndSavingUtils) if not a.startswith('_')]
res['els_utils'] = els_utils

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
res['actor_count'] = len(actors)

sm_probe_done = False
labels = []
for a in actors:
    cls = a.get_class().get_name()
    labels.append((a.get_actor_label(), cls))
    if not sm_probe_done and a.is_a(unreal.StaticMeshActor):
        comp = a.get_static_mesh_component()
        sm = comp.get_static_mesh() if comp else None
        if sm:
            res['staticmesh_api'] = [x for x in dir(sm) if any(
                k in x.lower() for k in ('nanite', 'tri', 'lightmap', 'collision', 'material'))]
            res['staticmeshcomp_api'] = [x for x in dir(comp) if any(
                k in x.lower() for k in ('collision', 'material', 'nanite'))]
            res['sample_mesh'] = sm.get_name()
            sm_probe_done = True

res['playerstarts'] = [l for l, c in labels if 'PlayerStart' in c or 'playerstart' in l.lower()]
res['class_counts'] = {}
for l, c in labels:
    res['class_counts'][c] = res['class_counts'].get(c, 0) + 1

# hull bounds + kill-z candidates + duplicate mesh census
hull = None
meshes = {}
below = []
for a in actors:
    l = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    if 'hull' in l.lower() and a.is_a(unreal.StaticMeshActor):
        if hull is None:
            hull = {'label': l, 'origin': [o.x, o.y, o.z], 'extent': [e.x, e.y, e.z]}
    if a.is_a(unreal.StaticMeshActor):
        comp = a.get_static_mesh_component()
        sm = comp.get_static_mesh() if comp else None
        if sm:
            key = (sm.get_path_name(), tuple(round(v, 1) for v in (o.x, o.y, o.z)),
                   tuple(round(v, 3) for v in (a.get_actor_scale3d().x, a.get_actor_scale3d().y, a.get_actor_scale3d().z)))
            meshes.setdefault(key, []).append(l)
res['hull_actor'] = hull
dups = {str(k): v for k, v in meshes.items() if len(v) > 1}
res['duplicate_mesh_groups'] = dict(list(dups.items())[:20])
res['duplicate_group_count'] = len(dups)

with open(OUT, 'w') as f:
    json.dump(res, f, indent=1)
unreal.log_warning('PROBE-U00 done -> %s' % OUT)
unreal.SystemLibrary.quit_editor()