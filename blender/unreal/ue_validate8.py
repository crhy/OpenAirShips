"""oas-u00 validation 8: map sun-deck collidable floor + floor support at room centers. Read-only.

1. Sun deck collision map: grid over the deck footprint at z=18.05m and z=20.5m, collecting which
   actors have collision per cell (capsule r=5).
2. Floor support at main-floor + lower-floor room centers and spawn: capsule trace down, report the
   hit actor(s) -> is there a walkable floor under each room?
Writes out/validate8.json and quits.
"""
import unreal, json, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate8.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    axis_x, axis_y = 92.4, -92.5

    # 1. sun deck collision map at two heights
    def deck_map(z_cm, rad_cm, step_cm):
        cells = {}
        n = int(2 * rad_cm / step_cm)
        for iy in range(n):
            y = axis_y - rad_cm + step_cm * (iy + 0.5)
            row_hits = {}
            for ix in range(n):
                x = axis_x - rad_cm + step_cm * (ix + 0.5)
                hits = unreal.SystemLibrary.capsule_trace_multi(
                    world, unreal.Vector(x, y, z_cm - 30), unreal.Vector(x, y, z_cm + 30),
                    5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
                labs = sorted({h.to_tuple()[9].get_actor_label() for h in (hits or [])
                               if h.to_tuple()[9]})
                if labs:
                    row_hits[(ix, iy)] = labs
            cells[iy] = row_hits
        return cells

    # coarser grid (200cm cells over +-1600cm) to keep output small; collect union of labels per height
    for z_cm, tag in ((1805, 'z1805'), (2050, 'z2050')):
        agg = {}
        step = 200
        n = int(2 * 1600 / step)
        total = 0
        for iy in range(n):
            y = axis_y - 1600 + step * (iy + 0.5)
            for ix in range(n):
                x = axis_x - 1600 + step * (ix + 0.5)
                hits = unreal.SystemLibrary.capsule_trace_multi(
                    world, unreal.Vector(x, y, z_cm - 40), unreal.Vector(x, y, z_cm + 40),
                    5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
                labs = [h.to_tuple()[9].get_actor_label() for h in (hits or []) if h.to_tuple()[9]]
                total += 1
                for l in labs:
                    agg[l] = agg.get(l, 0) + 1
        res['deck_%s' % tag] = {'cells': total, 'label_counts': dict(sorted(agg.items(), key=lambda t: -t[1]))}

    # 2. floor support at room centers + spawn
    def support(x_cm, y_cm, z_cm):
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(x_cm, y_cm, z_cm + 60), unreal.Vector(x_cm, y_cm, z_cm - 120),
            32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
        out = []
        for h in (hits or []):
            t = h.to_tuple()
            act = t[9]
            if act is None:
                continue
            nrm = t[7]
            nz = round(nrm.z, 2) if hasattr(nrm, 'z') else None
            out.append({'label': act.get_actor_label(), 'normal_z': nz,
                        'start_inside': bool(t[1])})
        return out

    rooms = [
        ('spawn_Salon_Start', -719, -2040, -1221),
        ('main_Arrival', -879, -2439, -1221),
        ('main_Bar_Lounge', -811, -2088, -1221),
        ('main_Master_Suite', 2401, -1049, -1221),
        ('main_Media_Lounge', 1026, -2161, -1221),
        ('main_Quiet_Lounge', 2402, -864, -1221),
        ('main_Marble_Centre', 92, -92, -1221),
        ('lower_Library', 842, -1718, -1537),
        ('lower_Lounge', -619, -1811, -1537),
        ('lower_Bedroom_One', 849, -1921, -1537),
        ('lower_Bedroom_Two', -664, -1736, -1537),
        ('lower_Circulation', 92, -92, -1537),
    ]
    sup = {}
    for name, x, y, z in rooms:
        sup[name] = support(x, y, z)
    res['room_support'] = sup

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE8 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE8 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)