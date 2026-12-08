"""Test whether the Gym_-_Pool_Steps collision registers when the mesh uses SIMPLE collision.

In the audit's load_map context the steps centre trace never hits it (out/validate16.json, 226 s of
samples) while the deck/ceiling/hull do, so its complex collision is not registering like the other
actors. This flips the mesh body setup to CTF_USE_SIMPLE, saves the map, and re-traces. Read the
json before keeping the change: it prints the baseline trace, the body setup, and the post-change
trace. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate17.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V17 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'h': None, 't0': time.time()}


def steps_trace():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    actors = eas.get_all_level_actors()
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


def body_info(actor):
    d = {}
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        if not sm:
            continue
        bs = sm.get_editor_property('body_setup')
        for p in ('collision_trace_flag', 'collision_profile_name', 'collision_response_type',
                  'collision_complex', 'collision_width', 'collision_height'):
            try:
                d[p] = str(bs.get_editor_property(p))
            except Exception:
                pass
        try:
            d['tris'] = sm.get_num_triangles(0)
        except Exception:
            pass
    return d


def finish(reason):
    ST['reason'] = reason
    with open(os.path.join(OUT, 'validate17.json'), 'w') as f:
        json.dump(ST, f, indent=1)
    log('done (%s)' % reason)
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def do_change():
    actors = eas.get_all_level_actors()
    steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
    if not steps:
        ST['error'] = 'no steps actor'
        finish('no steps actor')
        return
    a = steps[0]
    ST['before_body'] = body_info(a)
    ST['before_trace'] = steps_trace()[0]
    log('before body=%s trace=%s' % (ST['before_body'], ST['before_trace']))
    changed = []
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        if not sm:
            continue
        bs = sm.get_editor_property('body_setup')
        try:
            bs.set_editor_property('collision_trace_flag',
                                   unreal.CollisionTraceFlag.CTF_USE_SIMPLE)
            changed.append(sm.get_name())
        except Exception as ex:
            changed.append('ERR %r' % (ex,))
    ST['changed'] = changed
    log('changed=%s' % changed)
    try:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        ST['saved'] = 'save_dirty_packages'
    except Exception as ex:
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            unreal.EditorLoadingAndSavingUtils.save_map(w, True)
            ST['saved'] = 'save_map'
        except Exception as ex2:
            ST['saved'] = 'ERR %r | %r' % (ex, ex2)
    log('saved=%s' % ST['saved'])
    time.sleep(5)
    ST['after_trace'] = steps_trace()[0]
    ST['after_body'] = body_info(a)
    log('after trace=%s body=%s' % (ST['after_trace'], ST['after_body']))
    finish('simple collision test')


def tick(dt):
    ST['n'] += 1
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n > 0:
        ST['waited'] += 1
    if ST['waited'] >= 60:
        do_change()
    elif ST['n'] > 4000:
        finish('level never loaded')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
log('watching')