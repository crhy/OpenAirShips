"""oas-f001 diagnostic 23: does the sun-deck landing have real collidable floor?

The oas-u00 facts recorded that the landing had none (ue_validate6/7/8: only the hull underside,
normal_z = -0.0), and the sun_deck route reported `reached` only because its points sit near two
ribbon cells. oas-f001 extends the Main Spiral tread pads up to the deck (z 18.03). This probes the
landing directly - the top sample of each helix route plus every sun_deck route point - with a
capsule that starts clear of the foot, and reports the actor and normal_z of every hit so the floor
can be confirmed as upward-facing rather than assumed from the route result.
Read-only; writes out/validate23.json.
"""
import unreal, json, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
ROUTES = json.load(open(os.path.join(HERE, 'routes.json')))
WL = json.load(open(ROUTES['helix_source']))
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
STEP_M = 0.5
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
       'Meadow_-_Dense', 'Wedding_arbor', 'Pergola', 'bulb', 'Bulb', 'Lamp', 'lamp', 'pendant')


def is_fol(lab):
    return any(k in lab for k in FOL)


def ue(p):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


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


def probe(world, p, start_dz):
    v = ue(p)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + start_dz), unreal.Vector(v.x, v.y, v.z - 120),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    out = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        if act is None:
            continue
        lab = act.get_actor_label()
        nrm = t[7]
        nz = nrm.z if hasattr(nrm, 'z') else 0.0
        out.append({'actor': lab, 'foliage': is_fol(lab), 'normal_z': round(nz, 3)})
    return out


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    routes = {r['name']: r for r in ROUTES['routes']}
    res = {'note': 'sun-deck landing floor probe (capsule starts 126 cm above the foot)'}
    for name in ('helix1_up', 'helix2_up', 'sun_deck'):
        pts = resample(expand(routes[name]))
        last = pts[-1]
        first = pts[0]
        res[name] = {
            'n_samples': len(pts),
            'top_sample_bl': [round(c, 3) for c in last],
            'bottom_sample_bl': [round(c, 3) for c in first],
            'top_hits_from_126': probe(world, last, 126.0),
            'top_hits_from_300': probe(world, last, 300.0),
        }
        if name == 'sun_deck':
            res[name]['all_points'] = [
                {'bl': [round(c, 3) for c in p], 'hits_from_126': probe(world, p, 126.0)}
                for p in pts]
        unreal.log_warning('V23 %s top=%s' % (name, res[name]['top_hits_from_126'][:3]))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'validate23.json'), 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('V23 done -> %s' % os.path.join(OUT, 'validate23.json'))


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
        unreal.log_warning('V23 failed: no level')
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)