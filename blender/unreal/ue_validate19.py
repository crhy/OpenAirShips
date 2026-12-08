"""Compare collision setup of the failing Gym_-_Pool_Steps against actors the audit DOES sweep.

Read-only. Dumps, for each probe actor: component collision state and channels, mesh/body-setup
properties, nanite, and a centre-column capsule trace with the hit labels. Run:
UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate19.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
log = lambda *a: unreal.log_warning('V19 ' + ' '.join(str(x) for x in a))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
ST = {'n': 0, 'waited': 0, 'h': None, 'done': False, 'actors': []}

TARGETS = ['Gym_-_Pool_Steps', 'Central_Staircase_-_Curved_Segment_A',
           'Main_Floor_-_Marble_Deck', 'Gym_-_Pool_Rails']


def centre_trace(actor, r=5.0, up=True):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    o, e = actor.get_actor_bounds(False)
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    s, t = (unreal.Vector(o.x, o.y, zlo), unreal.Vector(o.x, o.y, zhi)) if up \
        else (unreal.Vector(o.x, o.y, zhi), unreal.Vector(o.x, o.y, zlo))
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            w, s, t, r, r, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return {'error': repr(ex)}
    out = []
    for h in (hits or []):
        act = h.to_tuple()[9]
        out.append(act.get_actor_label() if act else None)
    return {'hits': out}


def dump(actor):
    o, e = actor.get_actor_bounds(False)
    d = {'label': actor.get_actor_label(), 'path': actor.get_path_name(),
         'centre': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
         'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
    comps = []
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        c = {}
        for fn in ('is_collision_enabled', 'is_query_enabled', 'is_visible'):
            try:
                c[fn] = getattr(comp, fn)()
            except Exception as ex:
                c[fn] = repr(ex)
        try:
            c['collision_response'] = str(comp.get_collision_response())
        except Exception as ex:
            c['collision_response'] = repr(ex)
        sm = comp.get_editor_property('static_mesh')
        if sm:
            c['mesh'] = sm.get_name()
            try:
                c['tris'] = sm.get_num_triangles(0)
            except Exception:
                c['tris'] = -1
            try:
                c['nanite'] = sm.is_nanite_supported()
            except Exception:
                pass
            try:
                c['mesh_collision_profile'] = str(sm.get_editor_property('collision_profile_name'))
            except Exception:
                pass
            bs = sm.get_editor_property('body_setup')
            if bs:
                for p in ('collision_trace_flag', 'collision_profile_name',
                          'collision_response_type', 'collision_width', 'collision_height',
                          'collision_complex', 'force_collision_complex'):
                    try:
                        c['bs_' + p] = str(bs.get_editor_property(p))
                    except Exception:
                        pass
        comps.append(c)
    d['components'] = comps
    try:
        d['actor_hidden'] = actor.is_hidden()
        d['editor_only'] = actor.get_is_editor_only()
    except Exception:
        pass
    d['trace_up'] = centre_trace(actor)
    d['trace_down'] = centre_trace(actor, up=False)
    d['trace_up_r32'] = centre_trace(actor, r=32.0, up=False)
    return d


def finish(reason):
    ST['reason'] = reason
    ST.pop('h', None)
    with open(os.path.join(OUT, 'validate19.json'), 'w') as f:
        json.dump(ST, f, indent=1)
    log('done (%s)' % reason)
    try:
        unreal.unregister_slate_post_tick_callback(ST['h'])
    except Exception:
        pass
    unreal.SystemLibrary.quit_editor()


def run():
    actors = eas.get_all_level_actors()
    by_label = {}
    for a in actors:
        lb = a.get_actor_label()
        if lb in TARGETS and lb not in by_label:
            by_label[lb] = a
    for lb in TARGETS:
        a = by_label.get(lb)
        if a is None:
            ST['actors'].append({'label': lb, 'error': 'not found'})
            continue
        try:
            ST['actors'].append(dump(a))
            log('%s trace_up=%s' % (lb, ST['actors'][-1].get('trace_up')))
        except Exception as ex:
            ST['actors'].append({'label': lb, 'error': repr(ex)})
    finish('dumped')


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
        run()
    elif ST['n'] > 4000:
        ST['done'] = True
        finish('level never loaded')


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
log('watching')