"""Decisive battery for the Gym_-_Pool_Steps trace failure.

validate13 hit the steps at their centre; validate14 got ZERO hits anywhere over the same footprint
(no rails either), with an unchanged .umap. This script separates the candidates in ONE process:
  A. control actors (a structural floor + a stair that the audit sweeps successfully)
  B. the steps: body-setup props, nanite, hidden/editor-only, trace types, radii, from-below vs from-above
  C. retry after a delay and after forcing StaticMesh.build()
Read-only: nothing is saved. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate15.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V15 ' + ' '.join(str(x) for x in a))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery
res = {}


def cap(world, s, e, r, hh, tt=TT.TRACE_TYPE_QUERY1):
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, s, e, r, hh, tt, True, [], unreal.DrawDebugTrace.NONE, True)
    out = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9] if len(t) > 9 else None
        out.append(act.get_actor_label() if act else None)
    return out


def probe(actor, label):
    o, e = actor.get_actor_bounds(False)
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    V = unreal.Vector
    info = {'label': label, 'centre': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
            'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
    info['down_up_r5'] = cap(world, V(o.x, o.y, zlo), V(o.x, o.y, zhi), 5.0, 5.0)
    info['up_down_r5'] = cap(world, V(o.x, o.y, zhi), V(o.x, o.y, zlo), 5.0, 5.0)
    info['up_down_r32'] = cap(world, V(o.x, o.y, zhi), V(o.x, o.y, zlo), 32.0, 32.0)
    info['up_down_r90'] = cap(world, V(o.x, o.y, zhi), V(o.x, o.y, zlo), 90.0, 55.0)
    for name in ('ECC_VISIBILITY', 'ECC_CAMERA', 'ECC_TRACE', 'ECC_WORLD_STATIC',
                 'ECC_DYNAMIC', 'ECC_OVERLAPALL'):
        tt = getattr(TT, name, None)
        if tt is None:
            continue
        try:
            info['tt_' + name] = cap(world, V(o.x, o.y, zhi), V(o.x, o.y, zlo), 5.0, 5.0, tt)
        except Exception as ex:
            info['tt_' + name] = repr(ex)
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        bs = sm.get_editor_property('body_setup') if sm else None
        d = {}
        try:
            d['collision_enabled'] = comp.is_collision_enabled()
        except Exception as ex:
            d['collision_enabled'] = repr(ex)
        try:
            d['query_enabled'] = comp.is_query_enabled()
        except Exception:
            pass
        try:
            d['hidden'] = comp.is_visible()
        except Exception:
            pass
        if sm:
            try:
                d['tris'] = sm.get_num_triangles(0)
            except Exception:
                d['tris'] = -1
            try:
                d['nanite'] = sm.is_nanite_supported()
            except Exception:
                pass
            if bs:
                for p in ('collision_profile_name', 'collision_response_type',
                          'collision_trace_flag', 'collision_width', 'collision_height',
                          'collision_complex', 'force_collision_complex'):
                    try:
                        d['bs_' + p] = str(bs.get_editor_property(p))
                    except Exception:
                        pass
        info['comp'] = d
    try:
        info['actor_hidden'] = actor.is_hidden()
        info['editor_only'] = actor.get_is_editor_only()
        info['folder'] = actor.get_folder_path()
    except Exception:
        pass
    return info


def dump():
    with open(os.path.join(OUT, 'validate15.json'), 'w') as f:
        json.dump(res, f, indent=1)


actors = eas.get_all_level_actors()
res['n_actors'] = len(actors)

steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
try:
    res['steps'] = probe(steps[0], 'Gym_-_Pool_Steps') if steps else {'error': 'missing'}
except Exception as ex:
    res['steps'] = {'error': repr(ex)}
    dump()
    raise
log('steps down_up=%s up_down=%s' % (res['steps'].get('down_up_r5'), res['steps'].get('up_down_r5')))

# controls: first structural-ish floor and first stair that is not the steps
ctrl_floor = next((a for a in actors
                   if 'Floor' in a.get_actor_label() and 'Pool' not in a.get_actor_label()), None)
ctrl_stair = next((a for a in actors
                   if 'Stair' in a.get_actor_label() and 'Pool' not in a.get_actor_label()), None)
try:
    res['control_floor'] = probe(ctrl_floor, ctrl_floor.get_actor_label()) if ctrl_floor else None
    res['control_stair'] = probe(ctrl_stair, ctrl_stair.get_actor_label()) if ctrl_stair else None
    log('control floor %s -> %s' % (ctrl_floor.get_actor_label() if ctrl_floor else None,
                                    res['control_floor']['up_down_r5'] if res['control_floor'] else None))
    log('control stair %s -> %s' % (ctrl_stair.get_actor_label() if ctrl_stair else None,
                                    res['control_stair']['up_down_r5'] if res['control_stair'] else None))
except Exception as ex:
    res['control_error'] = repr(ex)
    log('control probe failed: %r' % (ex,))

# C: retry after delay, and after forcing a mesh rebuild
time.sleep(20)
o, e = steps[0].get_actor_bounds(False) if steps else (None, None)
if steps:
    res['after_delay'] = cap(world, unreal.Vector(o.x, o.y, o.z - e.z - 15),
                             unreal.Vector(o.x, o.y, o.z + e.z + 15), 5.0, 5.0)
    log('after delay -> %s' % res['after_delay'])
    for comp in steps[0].get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        try:
            sm.build()
            res['built'] = True
        except Exception as ex:
            res['built'] = repr(ex)
    res['after_build'] = cap(world, unreal.Vector(o.x, o.y, o.z - e.z - 15),
                             unreal.Vector(o.x, o.y, o.z + e.z + 15), 5.0, 5.0)
    log('after build -> %s' % res['after_build'])

dump()
log('done -> validate15.json')