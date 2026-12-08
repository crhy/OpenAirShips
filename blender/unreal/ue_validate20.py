"""Is the Gym_-_Pool_Steps collision occluded by the deck, or one-sided?

out/validate19.json: tracing the steps centre from ABOVE hits it; from BELOW the trace returns the
ceiling/exterior/deck but not the steps. This traces the same column from several start heights to
separate "the marble deck blocks the sweep" from "the collision body is one-sided". Read-only. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate20.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V20 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'h': None, 'done': False, 'traces': []}


def trace(world, x, y, z0, z1, r=5.0):
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1),
            r, r, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return {'error': repr(ex)}
    out = []
    for h in (hits or []):
        act = h.to_tuple()[9]
        out.append(act.get_actor_label() if act else None)
    return {'hits': out}


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = eas.get_all_level_actors()
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        ST['error'] = 'no steps actor'
        return
    a = steps[0]
    o, e = a.get_actor_bounds(False)
    x, y = o.x, o.y
    ST['bounds'] = {'centre': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                    'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    ST['zlo_zhi'] = [round(zlo, 1), round(zhi, 1)]
    # start heights relative to the steps bbox; the marble deck top is ~ -1220.3
    for z0 in (zlo, -1230.0, -1225.0, -1221.0, -1219.0, -1215.0, -1200.0, o.z, -1120.0):
        ST['traces'].append({'from': round(z0, 1), 'dir': 'up', 'to': round(zhi, 1),
                             **trace(world, x, y, z0, zhi)})
    for z0 in (zhi, -1150.0, -1130.0, o.z):
        ST['traces'].append({'from': round(z0, 1), 'dir': 'down', 'to': round(zlo, 1),
                             **trace(world, x, y, z0, zlo)})
    for t in ST['traces']:
        log('%s %.1f -> %.1f : %s' % (t['dir'], t['from'], t['to'], t.get('hits', t.get('error'))))


def finish(reason):
    ST['reason'] = reason
    ST.pop('h', None)
    with open(os.path.join(OUT, 'validate20.json'), 'w') as f:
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