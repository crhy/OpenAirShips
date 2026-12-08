"""oas-u00 validation 6: fine-grid re-check of the 4 zero-coverage collision findings + duct bounds. Read-only.

32x32 grid on Sun_Deck_Path, both Curved_Segment_A, Gym_-_Pool_Steps; plus a sun-deck ring sweep
and a pool-area sweep. Confirms whether the zero-coverage findings are real (no collision) or
thin-geometry false negatives. Writes out/validate6.json and quits.
"""
import unreal, json, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate6.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def sweep(world, apath, px, py, zlo, zhi):
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        act = h.to_tuple()[9]
        if act is not None and act.get_path_name() == apath:
            return True
    return False


def fine_grid(world, a, n, zpad=20.0):
    o, e = a.get_actor_bounds(False)
    apath = a.get_path_name()
    zlo, zhi = o.z - e.z - zpad, o.z + e.z + zpad
    hits = 0
    rows = []
    for iy in range(n):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
        row = ''
        for ix in range(n):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
            h = sweep(world, apath, x, y, zlo, zhi)
            row += '#' if h else '.'
            hits += 1 if h else 0
        rows.append(row)
    return {'hits': hits, 'cells': n * n, 'grid': rows,
            'bounds_c': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
            'bounds_e': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    by_label = {}
    for a in actors:
        try:
            if a.get_class().get_name() == 'StaticMeshActor':
                by_label.setdefault(a.get_actor_label(), a)
        except Exception:
            pass

    for label in ('Sun_Deck_Path', 'Central_Staircase_-_Curved_Segment_A',
                  'Central_Staircase_02_-_Curved_Segment_A', 'Gym_-_Pool_Steps'):
        a = by_label.get(label)
        if a:
            res[label] = fine_grid(world, a, 32)

    # sun-deck ring sweep at deck height (z=1805): is there ANY collidable floor on the ring?
    axis_x, axis_y = 92.4, -92.5
    ring = {}
    for radius in (900, 1100, 1300, 1500):
        n_hit = 0
        for k in range(24):
            ang = k * math.pi / 12.0
            px = axis_x + radius * math.cos(ang)
            py = axis_y + radius * math.sin(ang)
            # any walkable actor hit? use a broad check: sweep and collect labels
            hits = unreal.SystemLibrary.capsule_trace_multi(
                world, unreal.Vector(px, py, 1805 - 40), unreal.Vector(px, py, 1805 + 40),
                5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
            labs = sorted({h.to_tuple()[9].get_actor_label() for h in (hits or []) if h.to_tuple()[9]})
            if labs:
                n_hit += 1
                ring.setdefault(str(radius), set()).update(labs)
        res.setdefault('ring_labels', {})
    ring_clean = {k: sorted(v) for k, v in ring.items()}
    res['ring_labels'] = ring_clean

    # propulsion duct bounds vs hull box (confirm they are external engines)
    ducts = {}
    for a in actors:
        try:
            l = a.get_actor_label()
            if l.startswith('Airship_-_Propulsion_Duct'):
                o, e = a.get_actor_bounds(False)
                ducts[l] = {'c': [round(o.x), round(o.y), round(o.z)],
                            'e': [round(e.x), round(e.y), round(e.z)]}
        except Exception:
            pass
    res['propulsion_ducts'] = ducts

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE6 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE6 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)