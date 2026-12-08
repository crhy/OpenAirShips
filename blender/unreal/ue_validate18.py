"""Find a collision trace flag that makes Gym_-_Pool_Steps traceable in the audit's load_map context.

out/validate16.json: the steps centre trace never hits it after 226 s while the deck/ceiling/hull do,
so its collision is not registering. out/validate17.json: CTF_USE_SIMPLE does not exist. This lists
the real CollisionTraceFlag members, then cycles each one on the steps mesh (save + re-trace) and
reports which, if any, makes the trace hit. Stops at the first success. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate18.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V18 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'h': None, 'attempts': []}
CTF = unreal.CollisionTraceFlag


def steps_trace():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = eas.get_all_level_actors()
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        return None
    a = steps[0]
    o, e = a.get_actor_bounds(False)
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            w, unreal.Vector(o.x, o.y, o.z - e.z - 15.0),
            unreal.Vector(o.x, o.y, o.z + e.z + 15.0),
            5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception:
        return None
    out = []
    for h in (hits or []):
        act = h.to_tuple()[9]
        out.append(act.get_actor_label() if act else None)
    return out


def finish(reason):
    ST['reason'] = reason
    with open(os.path.join(OUT, 'validate18.json'), 'w') as f:
        json.dump(ST, f, indent=1)
    log('done (%s)' % reason)
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def attempt(name):
    actors = eas.get_all_level_actors()
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        return False
    a = steps[0]
    flag = getattr(CTF, name, None)
    if flag is None:
        ST['attempts'].append({'flag': name, 'error': 'no such enum member'})
        return False
    err = None
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        if not sm:
            continue
        try:
            sm.get_editor_property('body_setup').set_editor_property('collision_trace_flag', flag)
        except Exception as ex:
            err = repr(ex)
    if err:
        ST['attempts'].append({'flag': name, 'error': err})
        return False
    try:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    except Exception as ex:
        ST['attempts'].append({'flag': name, 'save_error': repr(ex)})
    time.sleep(3)
    tr = steps_trace()
    hit = bool(tr and 'Gym_-_Pool_Steps' in tr)
    ST['attempts'].append({'flag': name, 'trace': tr, 'hit': hit})
    log('flag %s -> hit=%s trace=%s' % (name, hit, tr))
    return hit


def tick(dt):
    ST['n'] += 1
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n == 0:
        if ST['n'] > 4000:
            finish('level never loaded')
        return
    ST['waited'] += 1
    if ST['waited'] < 60:
        return
    names = [n for n in dir(CTF) if n.startswith('CTF_')]
    ST['enum_members'] = names
    log('enum members: %s' % names)
    ST['baseline_trace'] = steps_trace()
    log('baseline trace=%s' % ST['baseline_trace'])
    for name in names:
        if attempt(name):
            finish('success with %s' % name)
            return
    finish('no trace flag made the steps traceable')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
log('watching')