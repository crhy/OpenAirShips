"""oas-u00 validation 2: does the sun-deck segment have collision at all? Read-only."""
import unreal, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate2.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1

def probe_actor(a, res, tag):
    comp = a.static_mesh_component
    o, e = a.get_actor_bounds(False)
    cx, cy, cz = o.x, o.y, o.z
    top = unreal.Vector(cx, cy, cz + e.z + 20.0)
    bot = unreal.Vector(cx, cy, cz - e.z - 20.0)
    r = {'bounds': [cz - e.z, cz + e.z], 'collision_enabled': comp.is_collision_enabled()}
    # 1. restricted trace attempt A (objects list)
    for sig, args in (
        ('A', (world_ref[0], top, bot, [comp], TT, True, [], unreal.DrawDebugTrace.NONE, True)),
        ('B', (world_ref[0], top, bot, [comp])),
        ('C', (world_ref[0], top, bot, TT, [comp], True, [], unreal.DrawDebugTrace.NONE, True)),
    ):
        try:
            h = unreal.SystemLibrary.line_trace_single_for_objects(*args)
            t = h.to_tuple() if h else None
            r['restricted_' + sig] = (t[9].get_actor_label() if t and t[9] else None,
                                      round(t[1].z, 1) if t else None)
        except Exception as ex:
            r['restricted_' + sig + '_err'] = str(ex)[:120]
    # 2. unrestricted down from above
    try:
        h = unreal.SystemLibrary.line_trace_single(world_ref[0], top, bot, TT, True, [],
                                                  unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        r['down_from_above'] = (t[9].get_actor_label() if t and t[9] else None,
                                round(t[1].z, 1) if t else None)
    except Exception as ex:
        r['down_err'] = str(ex)[:120]
    # 3. unrestricted up from centre
    try:
        h = unreal.SystemLibrary.line_trace_single(world_ref[0], unreal.Vector(cx, cy, cz), top,
                                                  TT, True, [], unreal.DrawDebugTrace.NONE, True)
        t = h.to_tuple() if h else None
        r['up_from_centre'] = (t[9].get_actor_label() if t and t[9] else None,
                               round(t[1].z, 1) if t else None)
    except Exception as ex:
        r['up_err'] = str(ex)[:120]
    res[tag] = r

world_ref = [None]

def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world_ref[0] = world
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    for a in actors:
        l = a.get_actor_label()
        if l == 'Airship_-_Sun_Deck_Core_Segment_1-01':
            probe_actor(a, res, 'sun_deck_segment')
        if l == 'Main_Floor_-_Marble_Deck':
            probe_actor(a, res, 'marble_deck')
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE2 done -> %s' % OUT)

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
        unreal.log_warning('VALIDATE2 failed: no level')
        unreal.SystemLibrary.quit_editor()

unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)
