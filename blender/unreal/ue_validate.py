"""oas-u00 validation: is the audit's capsule-trace collision test correct? Read-only."""
import unreal, json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}

TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1

def hit_label(h):
    t = h.to_tuple()
    act = t[9]
    return act.get_actor_label() if act else None

def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    res['actor_count'] = len(actors)

    # 1. sanity floor trace (ue_walk_test's known-good point)
    f = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(2100, -100, -1100), unreal.Vector(2100, -100, -1400),
        TT, True, [], unreal.DrawDebugTrace.NONE, True)
    try:
        res['sanity_floor_hit'] = hit_label(f) if f else None
    except Exception as e:
        res['sanity_err'] = str(e)

    # 2. hull labels (any class)
    res['hull_labels'] = [a.get_actor_label() for a in actors
                          if 'hull' in a.get_actor_label().lower()][:20]

    # 3. label sample
    res['labels_sample'] = [a.get_actor_label() for a in actors[:40]]

    # 4. capsule-trace semantics on one flagged sun-deck segment
    target = None
    for a in actors:
        if a.get_actor_label() == 'Airship_-_Sun_Deck_Core_Segment_1-01':
            target = a
            break
    if target:
        comp = target.static_mesh_component
        o, e = target.get_actor_bounds(False)
        res['sd'] = {'bounds_o': [o.x, o.y, o.z], 'bounds_e': [e.x, e.y, e.z],
                     'collision_enabled': comp.is_collision_enabled() if comp else None,
                     'mesh': comp.static_mesh.get_name() if comp and comp.static_mesh else None}
        top = unreal.Vector(o.x, o.y, o.z + e.z + 20.0)
        bot = unreal.Vector(o.x, o.y, o.z - e.z - 20.0)
        for tag, complex_arg in (('true', True), ('false', False)):
            try:
                hits = unreal.SystemLibrary.capsule_trace_multi(
                    world, top, bot, 2.0, 2.0, TT, complex_arg, [],
                    unreal.DrawDebugTrace.NONE, True)
                res['sd_capsule_' + tag] = [hit_label(h) for h in (hits or [])][:8]
                res['sd_capsule_' + tag + '_count'] = len(hits or [])
            except Exception as ex:
                res['sd_capsule_' + tag + '_err'] = str(ex)
        # 5. line trace down through the same actor
        try:
            h = unreal.SystemLibrary.line_trace_single(
                world, top, bot, TT, True, [], unreal.DrawDebugTrace.NONE, True)
            res['sd_line_trace'] = hit_label(h) if h else None
        except Exception as ex:
            res['sd_line_err'] = str(ex)

    # 6. same tests on the sanity-floor actor (find actor under the sanity point)
    try:
        h = unreal.SystemLibrary.line_trace_single(
            world, unreal.Vector(2100, -100, -1100), unreal.Vector(2100, -100, -1400),
            TT, True, [], unreal.DrawDebugTrace.NONE, True)
        if h:
            act = h.to_tuple()[9]
            if act:
                o2, e2 = act.get_actor_bounds(False)
                comp2 = act.static_mesh_component if act.is_a and False else None
                top2 = unreal.Vector(o2.x, o2.y, o2.z + e2.z + 20.0)
                bot2 = unreal.Vector(o2.x, o2.y, o2.z - e2.z - 20.0)
                hits2 = unreal.SystemLibrary.capsule_trace_multi(
                    world, top2, bot2, 2.0, 2.0, TT, True, [],
                    unreal.DrawDebugTrace.NONE, True)
                res['floor_actor'] = {'label': act.get_actor_label(),
                                      'capsule_hits': [hit_label(x) for x in (hits2 or [])][:8]}
    except Exception as ex:
        res['floor_err'] = str(ex)

    with open(OUT, 'w') as fh:
        json.dump(res, fh, indent=1)
    unreal.log_warning('VALIDATE done -> %s' % OUT)

def tick(dt):
    ST['n'] += 1
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n > 0:
        ST['waited'] += 1
        if ST['waited'] >= 30:
            try:
                run()
            finally:
                try:
                    unreal.unregister_slate_post_tick_callback(ST['h'])
                except Exception:
                    pass
                unreal.SystemLibrary.quit_editor()
    elif ST['n'] > 900:
        unreal.log_warning('VALIDATE failed: no level')
        unreal.SystemLibrary.quit_editor()

unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
