"""oas-u00 validation 5: grid-map where collision actually is, on the disputed actors. Read-only.

1. Main_Floor_-_Marble_Deck: 12x12 grid, short sweep (audit-style) AND long sweep (sanity-style)
2. Main_Floor_-_Arrival_Carpet: 8x8 grid short sweep
3. Central_Staircase_-_Main_Spiral: 12x12 grid full-height sweep + known helix-lane points
4. Central_Stairway_Tunnel: 8x8 grid
5. length sensitivity at the known-good point (2100,-100)
Writes out/validate5.json and quits.
"""
import unreal, json, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate5.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def sweep_col(world, apath, px, py, zlo, zhi):
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        act = h.to_tuple()[9]
        if act is not None and act.get_path_name() == apath:
            return True
    return False


def grid_map(world, a, nx, ny, zlo_pad, zhi_pad, zfix=None):
    o, e = a.get_actor_bounds(False)
    apath = a.get_path_name()
    zlo = (zfix[0] if zfix else o.z - e.z) - zlo_pad
    zhi = (zfix[1] if zfix else o.z + e.z) + zhi_pad
    rows = []
    n_hit = 0
    for iy in range(ny):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / ny
        row = ''
        for ix in range(nx):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / nx
            hit = sweep_col(world, apath, x, y, zlo, zhi)
            row += '#' if hit else '.'
            n_hit += 1 if hit else 0
        rows.append(row)
    return {'grid': rows, 'hits': n_hit, 'cells': nx * ny,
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

    marble = by_label.get('Main_Floor_-_Marble_Deck')
    if marble:
        res['marble_short'] = grid_map(world, marble, 12, 12, 15.0, 15.0)
        res['marble_long'] = grid_map(world, marble, 12, 12, 0.0, 0.0,
                                      zfix=(-1050.0, -1350.0))

    carpet = by_label.get('Main_Floor_-_Arrival_Carpet')
    if carpet:
        res['arrival_carpet'] = grid_map(world, carpet, 8, 8, 15.0, 15.0)

    spiral = by_label.get('Central_Staircase_-_Main_Spiral')
    if spiral:
        res['main_spiral'] = grid_map(world, spiral, 12, 12, 15.0, 15.0)

    tunnel = by_label.get('Central_Stairway_Tunnel')
    if tunnel:
        res['stairway_tunnel'] = grid_map(world, tunnel, 8, 8, 15.0, 15.0)

    # helix-lane points from walk_lines.json (proven walkable in Sept): map their z
    import json as _json
    wl_path = '/media/rhy/data/OpenAirShipsUE/Scripts/walk_lines.json'
    if spiral and os.path.exists(wl_path):
        lines = _json.load(open(wl_path))
        o, e = spiral.get_actor_bounds(False)
        apath = spiral.get_path_name()
        lane = {}
        for helix, lanes in lines.items():
            for li, pts in enumerate(lanes):
                hit_zs = []
                for p in pts[::25]:
                    x, y, z = p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0
                    if sweep_col(world, apath, x, y, z - 60.0, z + 60.0):
                        hit_zs.append(round(z, 0))
                lane['%s lane%d' % (helix, li)] = {'n_pts': len(pts), 'n_hit': len(hit_zs),
                                                  'z_range': [min(hit_zs), max(hit_zs)] if hit_zs else None}
        res['spiral_helix_lanes'] = lane

    # length sensitivity at the known-good sanity point
    sens = {}
    for name, (zlo, zhi) in (('short30', (-1237.9, -1205.9)), ('med120', (-1160, -1280)),
                             ('sanity300', (-1050, -1350))):
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(2100, -100, zlo), unreal.Vector(2100, -100, zhi),
            5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
        sens[name] = [h.to_tuple()[9].get_actor_label() for h in (hits or [])]
    res['length_sensitivity_2100'] = sens

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE5 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE5 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)