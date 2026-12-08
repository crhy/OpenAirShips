"""oas-u00 validation 10: resolve the helix NOFLOOR question. Read-only.

At selected helix sample points (2 nofloor at main-floor level, 1 ok at lower deck, 1 sun-deck top),
dump EVERY hit below the foot (label, normal_z, start_inside) from the floor probe, and the
collision state + bounds of the spiral-staircase actors. Writes out/validate10.json.
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate10.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1

# Blender-metre probe points: (label, x, y, z)
POINTS = [
    ('helix_main_nofloor_a', -2.36, 9.06, -12.66),
    ('helix_main_nofloor_b', -7.82, 0.31, -9.88),
    ('helix_lower_ok', 4.905, 8.739, -15.278),
    ('sun_deck_top', 8.67, -3.19, 18.03),
]


def hits_below(world, x_m, y_m, z_m):
    v = unreal.Vector(x_m * 100.0, -y_m * 100.0, z_m * 100.0)
    out = []
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + 60), unreal.Vector(v.x, v.y, v.z - 120),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        nrm = t[7]
        out.append({'label': act.get_actor_label() if act else '?',
                    'normal_z': round(nrm.z, 2) if hasattr(nrm, 'z') else None,
                    'start_inside': bool(t[1])})
    return out


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    for lab, x, y, z in POINTS:
        res[lab] = {'blender': [x, y, z], 'hits_below': hits_below(world, x, y, z)}

    # spiral-staircase actors: collision state + bounds
    stair = []
    for a in actors:
        try:
            l = a.get_actor_label()
            if a.get_class().get_name() != 'StaticMeshActor':
                continue
            low = l.lower()
            if 'staircase' in low or 'spiral' in low or 'helix' in low or 'curved_segment' in low:
                comp = a.static_mesh_component
                o, e = a.get_actor_bounds(False)
                stair.append({'label': l,
                              'collision_enabled': bool(comp.is_collision_enabled()) if comp else None,
                              'origin_bl': [round(o.x / 100, 2), round(-o.y / 100, 2), round(o.z / 100, 2)],
                              'extents_bl': [round(e.x / 100, 2), round(e.y / 100, 2), round(e.z / 100, 2)]})
        except Exception:
            pass
    res['staircase_actors'] = stair
    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE10 done -> %s' % OUT)


def tick(dt):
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
        unreal.SystemLibrary.quit_editor()
    ST['n'] += 1


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)