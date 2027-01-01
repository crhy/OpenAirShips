"""oas-u00 automated walk test (collision-only mode). Read-only; runs headless in a commandlet.

In-game Python driving is not reachable from the editor commandlet (probe_game.json: world=None, no
controller/pawn), and the task permits the fallback: drive the routes with capsule sweeps in the
commandlet. For every route in routes.json the walker's foot is stepped along the path at ~0.5 m
intervals; at each sample we run (a) a floor-support probe (is there an upward surface within ~1.2 m
below the foot, i.e. will the walker fall?) and (b) a body-height capsule sweep along the next step
(head-on wall/furniture or ceiling = blocked). Per route we report reached / nofloor / fell / blocked.

Route z is the walker's foot level. Blender metres -> UE cm: (x*100, -y*100, z*100). Helix lanes are
loaded from routes.json's helix_source. Writes out/walk.json + out/walk.md, then quits.
"""
import unreal, json, os, time, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
ROUTES = json.load(open(os.path.join(HERE, 'routes.json')))
_WL = None
ST = {'n': 0, 'h': None, 'waited': 0}


def walk_lines():
    """Helix lanes, loaded lazily and repo-first (jordanchua07-glitch, issue #8): the old
    import-time open of routes.json's absolute helix_source killed the whole run on any machine
    without that external file, though only the 3 helix routes need it. A vendored copy next to
    this script is preferred; helix_source is the fallback."""
    global _WL
    if _WL is None:
        cands = [os.path.join(HERE, 'walk_lines.json'), ROUTES.get('helix_source')]
        for p in cands:
            if p and os.path.exists(p):
                _WL = json.load(open(p))
                break
        else:
            raise FileNotFoundError('walk_lines.json not found; looked in: %s' % cands)
    return _WL
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
STEP_M = 0.5           # sample spacing along a route (Blender metres)
FALL_M = 1.0           # z drop that counts as a fall on a non-stair route
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
       'Meadow_-_Dense', 'Wedding_arbor', 'Pergola', 'bulb', 'Bulb', 'Lamp', 'lamp', 'pendant')


def is_fol(lab):
    return any(k in lab for k in FOL)


def ue(p, dz=0.0):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0 + dz)


def expand(r):
    """Route -> list of [x,y,z] Blender metres (foot path)."""
    if 'helix' in r:
        pts = [list(p) for p in walk_lines()[r['helix']][r['lane']]]
        return list(reversed(pts)) if r.get('reverse') else pts
    if 'ring' in r:
        rg = r['ring']
        cx, cy = rg['centre']
        R, z, n = rg['radius'], rg['z'], rg['n']
        pts = [[round(cx + R * math.cos(2 * math.pi * k / n), 3),
                round(cy + R * math.sin(2 * math.pi * k / n), 3), z] for k in range(n)]
        if rg.get('closed'):
            pts.append(list(pts[0]))
        return pts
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


def foliage_actors(world):
    """Foliage actors for the trace ignore list (016-ops, issue #8): filtering hits AFTER the
    sweep leaves the sweep terminated on the prop, so a wall/deck behind a plant is never seen.
    Ignoring them in the trace lets hits continue to the real surface."""
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    try:
        return [a for a in eas.get_all_level_actors() if is_fol(a.get_actor_label())]
    except Exception:
        return []


def floor_support(world, p, fol):
    """Upward surface within ~1.2 m below the foot? Returns actor label or None.

    The capsule is 94 + 32 = 126 cm tall below its centre, so the start must sit 126 cm above the
    foot for its lowest point to land exactly on the foot plane. Starting lower (the old +60) puts
    the start volume 66 cm *below* the foot, so on any collidable tread the capsule begins embedded
    in it: the sweep then returns only that tread's vertical side face (normal_z 0.0), which the
    nz > 0.6 test rejects, and the tread top is never reached. out/validate22.json measured this on
    the oas-f001 stairs: 126/127/126 of 260 helix samples read as no-floor from +60 and 0 from +126,
    every recovery landing on the new tread pads with normal_z 1.0.
    """
    v = ue(p)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + 126), unreal.Vector(v.x, v.y, v.z - 120),
        32.0, 94.0, TT, True, fol, unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        if act is None:
            continue
        lab = act.get_actor_label()
        if is_fol(lab):
            continue
        nrm = t[7]
        if hasattr(nrm, 'z') and nrm.z > 0.6:
            return lab
    return None


def step_block(world, a, b, fol):
    """Body-height capsule sweep a->b: head-on wall/furniture or ceiling? Returns label or None."""
    va, vb = ue(a, 123.0), ue(b, 123.0)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, va, vb, 32.0, 94.0, TT, True, fol, unreal.DrawDebugTrace.NONE, True)
    dx, dy = vb.x - va.x, vb.y - va.y
    L = max(1e-3, math.sqrt(dx * dx + dy * dy))
    dx, dy = dx / L, dy / L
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
        if nz > 0.6:                      # upward surface = floor, not a block
            continue
        head_on = -(nrm.x * dx + nrm.y * dy) if hasattr(nrm, 'x') else 0.0
        if head_on > 0.6 or nz < -0.6 or t[1]:
            return lab
    return None


def walk_route(world, r, fol):
    if 'helix' in r:
        try:
            walk_lines()
        except FileNotFoundError as e:
            return {'route': r['name'], 'result': 'missing-lanes', 'desc': r.get('desc', ''),
                    'mode': 'collision-sweep', 'n_samples': 0, 'n_nofloor': 0,
                    'nofloor_sample_xyz_bl': [], 'n_block': 0, 'block_actors': {},
                    'max_z_drop_m': 0.0, 'fell': False, 'stair': True, 'error': str(e)}
    pts = resample(expand(r))
    n_nofloor, n_block, max_drop = 0, 0, 0.0
    block_actors = collections.Counter()
    nofloor_z = []
    stair = 'helix' in r
    for i, p in enumerate(pts):
        if floor_support(world, p, fol) is None:
            n_nofloor += 1
            if len(nofloor_z) < 5:
                nofloor_z.append([round(p[0], 2), round(p[1], 2), round(p[2], 2)])
        if i + 1 < len(pts):
            lab = step_block(world, p, pts[i + 1], fol)
            if lab:
                n_block += 1
                block_actors[lab] += 1
        if i + 1 < len(pts):
            max_drop = max(max_drop, pts[i][2] - pts[i + 1][2])
    fell = (not stair) and max_drop > FALL_M
    if n_nofloor:
        result = 'nofloor'
    elif fell:
        result = 'fell'
    elif n_block and n_block >= len(pts) - 1:
        result = 'blocked'
    else:
        result = 'reached'
    return {
        'route': r['name'], 'result': result, 'desc': r.get('desc', ''),
        'mode': 'collision-sweep', 'n_samples': len(pts),
        'n_nofloor': n_nofloor, 'nofloor_sample_xyz_bl': nofloor_z,
        'n_block': n_block, 'block_actors': dict(block_actors.most_common(5)),
        'max_z_drop_m': round(max_drop, 2), 'fell': fell, 'stair': stair,
    }


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    fol = foliage_actors(world)
    results = [walk_route(world, r, fol) for r in ROUTES['routes']]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'walk.json'), 'w') as f:
        json.dump(results, f, indent=1)

    lines = ['# walk.md - Lvl_AirShip automated walk test (oas-u00)', '']
    lines.append('Mode: collision-only capsule sweep in the commandlet. In-game Python driving is '
                 'not reachable from the editor commandlet (world=None, no controller/pawn), so the '
                 'task-permitted fallback is used: the foot is stepped along each route at ~0.5 m and '
                 'each sample is probed for floor support (fall?) and for a head-on/ceiling block. '
                 'A route is `reached` when every sample has floor and it does not fall; `nofloor` '
                 'when any sample lacks floor; `fell` on a >1 m z-drop off a stair; `blocked` when '
                 'every step is blocked.')
    lines.append('')
    lines.append('| route | result | samples | nofloor | block | max z-drop | stair |')
    lines.append('|-------|--------|---------|---------|-------|------------|-------|')
    for r in results:
        lines.append('| %s | %s | %d | %d | %d | %.2f m | %s |' % (
            r['route'], r['result'], r['n_samples'], r['n_nofloor'], r['n_block'],
            r['max_z_drop_m'], 'yes' if r['stair'] else 'no'))
    lines.append('')
    lines.append('## Per-route detail')
    for r in results:
        lines.append('- **%s** - %s' % (r['route'], r['result']))
        if r['desc']:
            lines.append('  - %s' % r['desc'])
        if r['n_nofloor']:
            lines.append('  - no floor at %d/%d samples, e.g. %s' % (
                r['n_nofloor'], r['n_samples'], r['nofloor_sample_xyz_bl']))
        if r['block_actors']:
            lines.append('  - blocked by %s' % r['block_actors'])
    n_reached = sum(1 for r in results if r['result'] == 'reached')
    lines.append('')
    lines.append('%d/%d routes reached. %s' % (
        n_reached, len(results),
        'All walk routes reached.' if n_reached == len(results)
        else 'Not all routes reached - see nofloor/blocked rows above.'))
    lines.append('Run time: %.1f s.' % (time.time() - t0))
    with open(os.path.join(OUT, 'walk.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    unreal.log_warning('WALKTEST done: %d routes, %d reached -> %s' % (
        len(results), n_reached, OUT))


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
        unreal.log_warning('WALKTEST failed: no level')
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)