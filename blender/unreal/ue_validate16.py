"""Measure when actor collision becomes traceable in the audit's own context.

ue_audit loads the map from a slate post-tick callback and then sweeps; Gym_-_Pool_Steps scores 0
even after 20 s and 40 s of sleeping there, while the same centre trace hits ~20 s after a plain
-ExecCmds script (out/validate15.json). This samples the steps centre trace on real engine ticks
(wall-clock stamped) to see whether registration needs ticks, and whether a sleep inside the
callback is what stalls it. Read-only. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate16.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V16 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'samples': [], 't0': time.time()}


def steps_trace():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    try:
        actors = eas.get_all_level_actors()
    except Exception:
        return None, 'no actors'
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        return None, 'no steps actor'
    a = steps[0]
    o, e = a.get_actor_bounds(False)
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            w, unreal.Vector(o.x, o.y, o.z - e.z - 15.0),
            unreal.Vector(o.x, o.y, o.z + e.z + 15.0),
            5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return None, repr(ex)
    out = []
    for h in (hits or []):
        act = h.to_tuple()[9]
        out.append(act.get_actor_label() if act else None)
    return out, 'ok'


def finish(reason):
    ST['reason'] = reason
    with open(os.path.join(OUT, 'validate16.json'), 'w') as f:
        json.dump(ST, f, indent=1)
    log('done (%s) -> validate16.json' % reason)
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    ST['n'] += 1
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n > 0:
        ST['waited'] += 1
    if ST['waited'] and ST['waited'] % 30 == 0:
        r, note = steps_trace()
        wall = round(time.time() - ST['t0'], 1)
        ST['samples'].append({'waited': ST['waited'], 'wall': wall, 'hits': r, 'note': note})
        log('waited=%d wall=%.1f hits=%s' % (ST['waited'], wall, r))
        if r and 'Gym_-_Pool_Steps' in r:
            ST['hit_wall'] = wall
            finish('steps traceable at %.1f s' % wall)
            return
    if time.time() - ST['t0'] > 420:
        finish('timeout 420 s, steps never traceable')
    elif ST['n'] > 20000:
        finish('tick cap')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
log('watching')