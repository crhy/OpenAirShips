"""oas-u00 validation 9: confirm walkable ring radius on main + lower decks, and lower-deck hole.
Read-only. Sweeps a ring of capsule probes at several radii on both floor z-levels; reports the
radius band that is continuously supported (floor present) on each deck. Writes out/validate9.json.
"""
import unreal, json, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate9.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira')


def supported(world, x_cm, y_cm, z_cm):
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(x_cm, y_cm, z_cm + 60), unreal.Vector(x_cm, y_cm, z_cm - 120),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        if act is None:
            continue
        lab = act.get_actor_label()
        if any(k in lab for k in FOL):
            continue
        nrm = t[7]
        if hasattr(nrm, 'z') and nrm.z > 0.6:
            return lab
    return None


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    cx, cy = 92.4, -92.5  # atrium centre in UE cm
    decks = {'main': -1221.0, 'lower': -1537.0}
    for deck, z in decks.items():
        band = {}
        for R_m in (8, 10, 12, 14, 16, 18, 20, 22, 24):
            R = R_m * 100.0
            n = 24
            ok = 0
            miss_at = []
            for k in range(n):
                a = 2 * math.pi * k / n
                x = cx + R * math.cos(a)
                y = cy + R * math.sin(a)
                lab = supported(world, x, y, z)
                if lab:
                    ok += 1
                else:
                    miss_at.append(round(math.degrees(a)))
            band[R_m] = {'ok': ok, 'n': n, 'miss_angles': miss_at[:6]}
        res[deck] = band
    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE9 done -> %s' % OUT)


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