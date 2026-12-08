"""oas-f001 validation 11: exact UE-side walking gaps + stair/pool collision state. Read-only.

Dumps (out/validate11.json):
  1. Every nofloor sample of the 3 helix routes + sun_deck route, using walk_test.py's exact
     floor_support probe (capsule r=32, half-height=94, foot+60 -> foot-120, nz>0.6, FOL skipped).
  2. For the first 10 nofloor samples per route: EVERY hit below (label, normal_z, start_inside).
  3. Staircase + Gym_-_Pool_Steps actors: collision_enabled, triangle count, bounds, the audit's
     32x32 self-sweep result and a wide r=32 self-sweep result.
  4. Landing probes: every hit below the lane top + the 3 sun_deck route points.
"""
import unreal, json, os, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate11.json')
ROUTES = json.load(open(os.path.join(HERE, 'routes.json')))
WL = json.load(open(ROUTES['helix_source']))
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
STEP_M = 0.5
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
       'Meadow_-_Dense', 'Wedding_arbor', 'Pergola', 'bulb', 'Bulb', 'Lamp', 'lamp', 'pendant')
ST = {'n': 0, 'h': None, 'waited': 0}


def is_fol(lab):
    return any(k in lab for k in FOL)


def ue(p, dz=0.0):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0 + dz)


def expand(r):
    if 'helix' in r:
        pts = [list(p) for p in WL[r['helix']][r['lane']]]
        return list(reversed(pts)) if r.get('reverse') else pts
    return [list(p) for p in r['polyline']]


def resample(pts, step=STEP_M):
    out = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        L = math.sqrt(dx * dx + dy * dy)
        k = max(1, int(L / step + 0.999))
        for j in range(1, k + 1):
            t = j / k
            out.append([a[0] + dx * t, a[1] + dy * t, a[2] + dz * t])
    return out


def all_hits_below(world, p):
    v = ue(p)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + 60), unreal.Vector(v.x, v.y, v.z - 120),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    out = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        nrm = t[7]
        out.append({'label': act.get_actor_label() if act else '?',
                    'nz': round(nrm.z, 2) if hasattr(nrm, 'z') else None,
                    'inside': bool(t[1])})
    return out


def floor_support(world, p):
    for h in all_hits_below(world, p):
        if is_fol(h['label']):
            continue
        if h['nz'] is not None and h['nz'] > 0.6:
            return h['label']
    return None


def self_sweep(world, a, radius):
    o, e = a.get_actor_bounds(False)
    apath = a.get_path_name()
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    hits = 0
    cells = 1
    try:
        h = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(o.x, o.y, zlo), unreal.Vector(o.x, o.y, zhi),
            radius, radius, TT, True, [], unreal.DrawDebugTrace.NONE, True)
        for x in (h or []):
            if x.to_tuple()[9] is not None and x.to_tuple()[9].get_path_name() == apath:
                hits += 1
                break
    except Exception:
        pass
    if hits:
        cells += 0  # centre column hit counts as 1 cell in the audit
    n = 32
    for iy in range(n):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
        for ix in range(n):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
            cells += 1
            try:
                h = unreal.SystemLibrary.capsule_trace_multi(
                    world, unreal.Vector(x, y, zlo), unreal.Vector(x, y, zhi),
                    radius, radius, TT, True, [], unreal.DrawDebugTrace.NONE, True)
                for xx in (h or []):
                    t = xx.to_tuple()
                    if t[9] is not None and t[9].get_path_name() == apath:
                        hits += 1
                        break
            except Exception:
                continue
    return hits, cells


def run():
    res = {}
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    # 1+2: walking gaps
    routes_out = {}
    for r in ROUTES['routes']:
        if r['name'] not in ('helix1_up', 'helix2_up', 'helix1_down', 'sun_deck'):
            continue
        pts = resample(expand(r))
        nf = []
        details = []
        for p in pts:
            if floor_support(world, p) is None:
                nf.append([round(p[0], 2), round(p[1], 2), round(p[2], 2)])
                if len(details) < 10:
                    details.append({'xyz_bl': [round(p[0], 2), round(p[1], 2), round(p[2], 2)],
                                    'hits': all_hits_below(world, p)})
        routes_out[r['name']] = {'n_samples': len(pts), 'n_nofloor': len(nf),
                                 'nofloor': nf, 'details': details}
    res['routes'] = routes_out

    # 3: stair + pool actors
    stair = []
    for a in actors:
        try:
            if a.get_class().get_name() != 'StaticMeshActor':
                continue
            lab = a.get_actor_label()
            low = lab.lower()
            if not ('staircase' in low or 'spiral' in low or 'curved_segment' in low
                    or 'pool_steps' in low or 'pool' in low):
                continue
            comp = a.static_mesh_component
            sm = comp.static_mesh if comp else None
            o, e = a.get_actor_bounds(False)
            h5, c5 = self_sweep(world, a, 5.0)
            h32, _ = self_sweep(world, a, 32.0)
            stair.append({'label': lab,
                          'collision_enabled': bool(comp.is_collision_enabled()) if comp else None,
                          'tris': sm.get_num_triangles() if sm else None,
                          'mesh': sm.get_name() if sm else None,
                          'origin_bl': [round(o.x / 100, 2), round(-o.y / 100, 2), round(o.z / 100, 2)],
                          'extents_bl': [round(e.x / 100, 2), round(e.y / 100, 2), round(e.z / 100, 2)],
                          'sweep_r5': '%d/%d' % (h5, c5), 'sweep_r32': h32})
        except Exception as ex:
            stair.append({'error': str(ex)})
    res['stair_actors'] = stair

    # 4: landing probes
    land = {}
    for x, y, z, tag in [(8.667, -3.192, 18.03, 'lane_top'),
                         (7.765, -5.847, 18.395, 'sunroute1'),
                         (8.177, -5.441, 18.395, 'sunroute2'),
                         (7.354, -6.253, 18.395, 'sunroute3')]:
        land[tag] = {'xyz_bl': [x, y, z], 'hits': all_hits_below(world, [x, y, z])}
    res['landing'] = land

    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE11 done -> %s' % OUT)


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