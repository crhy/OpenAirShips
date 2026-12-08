"""Does the audit's 32x32 sweep see Gym_-_Pool_Steps if it starts above the supporting deck?

out/validate20.json: the steps IS hit by a capsule that starts above the marble deck and by one that
starts above the steps, but not by one starting 15 cm below its bbox (which is below the deck). The
audit sweeps every cell from o.z-e.z-15 upward, so for an object resting on a floor the floor blocks
every cell. This runs the audit's exact grid twice - once from below, once from above - and counts.
Read-only. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate21.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V21 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'h': None, 'done': False}
N = 32


def self_hit(world, apath, px, py, zlo, zhi):
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
            5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception:
        return False
    for h in (hits or []):
        try:
            act = h.to_tuple()[9]
            if act is not None and act.get_path_name() == apath:
                return True
        except Exception:
            continue
    return False


def grid(world, a, n, from_above):
    o, e = a.get_actor_bounds(False)
    apath = a.get_path_name()
    lo, hi = o.z - e.z - 15.0, o.z + e.z + 15.0
    hits = 0
    if (not from_above) and self_hit(world, apath, o.x, o.y, lo, hi):
        hits += 1
    if from_above and self_hit(world, apath, o.x, o.y, hi, lo):
        hits += 1
    for iy in range(n):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
        for ix in range(n):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
            if from_above:
                if self_hit(world, apath, x, y, hi, lo):
                    hits += 1
            else:
                if self_hit(world, apath, x, y, lo, hi):
                    hits += 1
    return hits


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = eas.get_all_level_actors()
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        ST['error'] = 'no steps actor'
        return
    a = steps[0]
    ST['label'] = a.get_actor_label()
    ST['hits_from_below'] = grid(world, a, N, False)
    log('from below: %d' % ST['hits_from_below'])
    ST['hits_from_above'] = grid(world, a, N, True)
    log('from above: %d' % ST['hits_from_above'])


def finish(reason):
    ST['reason'] = reason
    ST.pop('h', None)
    with open(os.path.join(OUT, 'validate21.json'), 'w') as f:
        json.dump(ST, f, indent=1)
    log('done (%s)' % reason)
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def tick(dt):
    if ST['done']:
        return
    ST['n'] += 1
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n > 0:
        ST['waited'] += 1
    if ST['waited'] >= 60:
        ST['done'] = True
        try:
            run()
        except Exception as ex:
            ST['error'] = repr(ex)
        finish('done')
    elif ST['n'] > 4000:
        ST['done'] = True
        finish('level never loaded')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
log('watching')