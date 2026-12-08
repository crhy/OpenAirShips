"""oas-u00 validation 3: measure before fixing the audit. Read-only.

1. sanity capsule sweep at the known floor column (must hit Main_Floor_-_Marble_Deck)
2. capsule sweep through every walkable/blocking role actor's bbox column:
   does it hit itself? (collision-disabled vs no-collision-geometry vs sparse-geometry miss)
3. hull bounds numbers + sample of actors flagged outside the hull box
4. does line_trace_multi exist?
Writes out/validate3.json and quits.
"""
import unreal, json, os, time, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate3.json')
res = {}
ST = {'n': 0, 'h': None, 'waited': 0}
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1

WALKABLE = ('floor', 'stair', 'staircase', 'step', 'tread', 'deck', 'ramp', 'landing',
            'platform', 'walkway', 'path', 'sidewalk', 'pavement', 'escalator', 'ground')
BLOCKING = ('wall', 'railing', 'rail', 'balustrade', 'fence', 'door', 'window', 'glass',
            'counter', 'bar', 'desk', 'table', 'chair', 'stool', 'bench', 'bed', 'bunk',
            'couch', 'sofa', 'shelf', 'bookcase', 'bookshelf', 'armoire', 'wardrobe',
            'cabinet', 'drawer', 'fridge', 'oven', 'stove', 'sink', 'toilet', 'shower',
            'tub', 'jacuzzi', 'locker', 'vending', 'machine', 'pillar', 'column', 'pipe',
            'speaker', 'monitor', 'computer', 'piano', 'box', 'crate', 'barrel', 'plant',
            'pot', 'tree', 'sculpture', 'statue', 'mirror', 'painting', 'picture', 'lamp')
OUTSIDE_OK = ('valley', 'terrain', 'cloud', 'sky', 'water', 'ocean', 'sea', 'landscape',
              'foliage_field', 'atmosphere', 'sun', 'skymap', 'ground_plane_ext')


def role_of(label):
    low = label.lower()
    if any(k in low for k in WALKABLE):
        return 'walkable'
    if any(k in low for k in BLOCKING):
        return 'blocking'
    return None


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    res['n_actors'] = len(actors)
    res['line_trace_multi_exists'] = hasattr(unreal.SystemLibrary, 'line_trace_multi')

    # 1. sanity capsule sweep at the known floor column
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(2100, -100, -1050), unreal.Vector(2100, -100, -1350),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    res['sanity_sweep'] = [h.to_tuple()[9].get_actor_label() for h in (hits or [])]

    # 2. role-actor sweeps
    sm = []
    for a in actors:
        try:
            if a.get_class().get_name() == 'StaticMeshActor':
                sm.append(a)
        except Exception:
            pass
    res['n_sm'] = len(sm)

    stats = {'walkable': collections.Counter(), 'blocking': collections.Counter()}
    miss_labels = {'walkable': [], 'blocking': []}
    disabled_labels = {'walkable': [], 'blocking': []}
    n_swept = 0
    for a in sm:
        label = a.get_actor_label()
        role = role_of(label)
        if not role:
            continue
        comp = a.static_mesh_component
        if not comp:
            continue
        enabled = True
        try:
            enabled = comp.is_collision_enabled()
        except Exception:
            pass
        stats[role]['total'] += 1
        if not enabled:
            stats[role]['disabled'] += 1
            disabled_labels[role].append(label)
            continue
        try:
            o, e = a.get_actor_bounds(False)
            apath = a.get_path_name()
            hits = unreal.SystemLibrary.capsule_trace_multi(
                world,
                unreal.Vector(o.x, o.y, o.z - e.z - 15.0),
                unreal.Vector(o.x, o.y, o.z + e.z + 15.0),
                5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
            n_swept += 1
            self_hit = False
            others = []
            for h in (hits or []):
                t = h.to_tuple()
                act = t[9]
                if act is not None:
                    if act.get_path_name() == apath:
                        self_hit = True
                    elif len(others) < 3:
                        others.append(act.get_actor_label()[:40])
            if self_hit:
                stats[role]['self_hit'] += 1
            else:
                stats[role]['miss'] += 1
                miss_labels[role].append((label, others))
        except Exception as ex:
            stats[role]['error'] += 1
            miss_labels[role].append((label, ['EXC: %s' % str(ex)[:80]]))

    res['sweep_stats'] = {k: dict(v) for k, v in stats.items()}
    res['sweep_miss_sample'] = {k: v[:15] for k, v in miss_labels.items()}
    res['disabled_sample'] = {k: v[:15] for k, v in disabled_labels.items()}
    res['n_swept'] = n_swept

    # 3. hull bounds + outside sample
    hull_candidates = []
    for a in sm:
        comp = a.static_mesh_component
        mn = (comp.static_mesh.get_name() if comp and comp.static_mesh else '') or ''
        low = mn.lower()
        if 'hull' in low or 'exterior' in low or 'shell' in low:
            o, e = a.get_actor_bounds(False)
            hull_candidates.append((e.x * e.y * e.z, a, mn))
    hull_candidates.sort(key=lambda t: -t[0])
    if hull_candidates:
        _v, ha, hmn = hull_candidates[0]
        o, e = ha.get_actor_bounds(False)
        res['hull'] = {'label': ha.get_actor_label(), 'mesh': hmn,
                       'origin': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                       'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
        lo = (o.x - e.x, o.y - e.y, o.z - e.z)
        hi = (o.x + e.x, o.y + e.y, o.z + e.z)
        outside = []
        first_words = collections.Counter()
        for a in sm:
            label = a.get_actor_label()
            low = label.lower()
            if any(k in low for k in OUTSIDE_OK):
                continue
            comp = a.static_mesh_component
            if not comp:
                continue
            try:
                o2, _ = a.get_actor_bounds(False)
            except Exception:
                continue
            c = (o2.x, o2.y, o2.z)
            if not (lo[0] <= c[0] <= hi[0] and lo[1] <= c[1] <= hi[1] and lo[2] <= c[2] <= hi[2]):
                outside.append(label)
                first_words[label.split('_')[0][:20] or label[:20]] += 1
        res['outside_count'] = len(outside)
        res['outside_sample'] = outside[:30]
        res['outside_first_words'] = dict(first_words.most_common(20))

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE3 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE3 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)