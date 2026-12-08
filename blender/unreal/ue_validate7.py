"""oas-u00 validation 7: gather walk-test waypoint data + re-run the helix sweep (current state). Read-only.

Dumps: PlayerStart positions, room/bay carpet+floor actor centers (Blender metres), Sun_Deck_Path
32x32 hit coordinates, and a re-run of the September floor-support + block check on both helix
lanes. Writes out/validate7.json and quits.
"""
import unreal, json, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate7.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
        'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
        'Meadow_-_Dense')


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    def bl(p):  # UE cm -> Blender metres
        return [round(p[0] / 100.0, 3), round(-p[1] / 100.0, 3), round(p[2] / 100.0, 3)]

    # PlayerStarts
    ps = []
    for a in actors:
        try:
            if a.get_class().get_name() == 'PlayerStart':
                o, _ = a.get_actor_bounds(False)
                ps.append({'label': a.get_actor_label(), 'ue': [round(o.x), round(o.y), round(o.z)],
                           'blender': bl((o.x, o.y, o.z))})
        except Exception:
            pass
    res['playerstarts'] = ps

    # room/bay markers: carpets + circulation floors + decks (centers, Blender metres)
    ROOM_KW = ('carpet', 'circulation', 'marble_deck', 'valley_floor', 'landing_meadow')
    rooms = []
    for a in actors:
        try:
            l = a.get_actor_label()
            if a.get_class().get_name() != 'StaticMeshActor':
                continue
            low = l.lower()
            if any(k in low for k in ROOM_KW):
                o, e = a.get_actor_bounds(False)
                rooms.append({'label': l, 'blender': bl((o.x, o.y, o.z)),
                              'extents_bl': [round(e.x / 100, 1), round(e.y / 100, 1), round(e.z / 100, 1)]})
        except Exception:
            pass
    res['rooms'] = rooms

    # Sun_Deck_Path 32x32 hit coordinates (the walkable ribbon)
    path_actor = None
    for a in actors:
        try:
            if a.get_actor_label() == 'Sun_Deck_Path':
                path_actor = a
                break
        except Exception:
            pass
    if path_actor:
        o, e = path_actor.get_actor_bounds(False)
        apath = path_actor.get_path_name()
        hits_bl = []
        n = 32
        for iy in range(n):
            y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
            for ix in range(n):
                x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
                hits = unreal.SystemLibrary.capsule_trace_multi(
                    world, unreal.Vector(x, y, o.z - e.z - 20), unreal.Vector(x, y, o.z + e.z + 20),
                    5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
                for h in (hits or []):
                    act = h.to_tuple()[9]
                    if act is not None and act.get_path_name() == apath:
                        hits_bl.append(bl((x, y, o.z)))
                        break
        res['sun_deck_path_hits'] = hits_bl
        res['sun_deck_path_hit_count'] = len(hits_bl)

    # re-run September helix floor-support + block check (current state)
    wl = json.load(open('/media/rhy/data/OpenAirShipsUE/Scripts/walk_lines.json'))

    def U(p, dz=0.0):
        return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0 + dz)

    helix_res = {}
    for helix, lanes in wl.items():
        for li, pts in enumerate(lanes):
            issues = []
            for i in range(len(pts) - 1):
                a = U(pts[i], 96 + 2 + 25)
                b = U(pts[i + 1], 96 + 2 + 25)
                hits = unreal.SystemLibrary.capsule_trace_multi(world, a, b, 32.0, 94.0, TT, True,
                                                               [], unreal.DrawDebugTrace.NONE, True)
                dvec = unreal.Vector(b.x - a.x, b.y - a.y, 0.0)
                L_ = max(1e-3, (dvec.x ** 2 + dvec.y ** 2) ** 0.5)
                dx, dy = dvec.x / L_, dvec.y / L_
                for h in (hits or []):
                    t = h.to_tuple()
                    act = t[9]
                    lab = act.get_actor_label() if act else '?'
                    if any(k in lab for k in FOL):
                        continue
                    nrm = t[7]
                    head_on = -(nrm.x * dx + nrm.y * dy)
                    ceiling = nrm.z < -0.6
                    if head_on > 0.6 or ceiling or t[1]:
                        issues.append(('BLOCK', i, round(pts[i][2], 2),
                                       lab[:40] + (' ceil' if ceiling else ' head-on %.2f' % head_on)))
                        break
                f = unreal.SystemLibrary.line_trace_single(world, U(pts[i + 1], 60), U(pts[i + 1], -60),
                                                           TT, True, [], unreal.DrawDebugTrace.NONE, True)
                if not f:
                    issues.append(('NOFLOOR', i, round(pts[i + 1][2], 2), ''))
            agg = {}
            for it in issues:
                agg.setdefault(it[0] + ' | ' + it[3], []).append((it[1], it[2]))
            helix_res['%s lane%d' % (helix, li)] = {k: (len(v), v[:4]) for k, v in agg.items()}
    res['helix_current'] = helix_res

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE7 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE7 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)