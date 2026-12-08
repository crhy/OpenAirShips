"""oas-f001 diagnostic 22: why did the helix floor probe regress after the pads were added?

walk_test.floor_support sweeps a fat capsule (r=32, half-height=94) from foot+60 down to foot-120.
Its START volume already reaches ~66 cm below the foot, so once the new tread pads carry collision
the capsule begins inside/overlapping them and the sweep stops returning the tread below. This
re-runs the same three helix routes with the baseline start and with a raised start, and reports
how many samples recover floor support when the capsule starts clear of the geometry.
Read-only; writes out/validate22.json.
"""
import unreal, json, os, math, collections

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
HELIXES = ['helix1_up', 'helix2_up', 'helix1_down']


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


def probe(world, p, start_dz, end_dz=-120.0):
    v = ue(p)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + start_dz), unreal.Vector(v.x, v.y, v.z + end_dz),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    out = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        if act is None:
            continue
        lab = act.get_actor_label()
        if is_fol(lab):
            continue
        nrm = t[7]
        nz = nrm.z if hasattr(nrm, 'z') else 0.0
        out.append((lab, round(nz, 3)))
    return out


def first_floor(hits):
    for lab, nz in hits:
        if nz > 0.6:
            return lab
    return None


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    routes = {r['name']: r for r in ROUTES['routes']}
    res = {'note': 'helix floor probe: baseline capsule start (foot+60) vs raised start (foot+300)'}
    for name in HELIXES:
        pts = resample(expand(routes[name]))
        base_nf, raised_nf, recovered = 0, 0, 0
        rec_labels = collections.Counter()
        examples = []
        for i, p in enumerate(pts):
            bh = probe(world, p, 60.0)
            rh = probe(world, p, 300.0)
            bf, rf = first_floor(bh), first_floor(rh)
            if bf is None:
                base_nf += 1
            if rf is None:
                raised_nf += 1
            if bf is None and rf is not None:
                recovered += 1
                rec_labels[rf] += 1
                if len(examples) < 4:
                    examples.append({
                        'i': i, 'xyz_bl': [round(c, 2) for c in p],
                        'base_hits': bh[:6], 'raised_hits': rh[:6],
                        'base_floor': bf, 'raised_floor': rf,
                    })
        res[name] = {
            'n_samples': len(pts), 'base_nofloor': base_nf, 'raised_nofloor': raised_nf,
            'recovered_by_raising_start': recovered,
            'recovered_floor_labels': dict(rec_labels.most_common(6)),
            'examples': examples,
        }
        unreal.log_warning('V22 %s base=%d raised=%d recovered=%d' % (
            name, base_nf, raised_nf, recovered))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'validate22.json'), 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('V22 done -> %s' % os.path.join(OUT, 'validate22.json'))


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
        unreal.log_warning('V22 failed: no level')
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)