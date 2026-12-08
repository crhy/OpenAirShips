"""oas-u00 validation 4: multi-point sweep retry for missed role actors + ring scan. Read-only.

1. full list of walkable actors whose centre-column sweep missed, with bounds
2. retry each miss with 8 points on a circle (r = 0.7*max(ex,ey)) around the centre -> ring/sparse fix
3. ring scan: vertical sweeps on circles around the ship axis at the sun-deck segment's z, radii 600..1800
4. blocking: centre + 9-point retry stats and keyword histogram of remaining misses
Writes out/validate4.json and quits.
"""
import unreal, json, os, time, collections, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate4.json')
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


def role_of(label):
    low = label.lower()
    if any(k in low for k in WALKABLE):
        return 'walkable'
    if any(k in low for k in BLOCKING):
        return 'blocking'
    return None


def sweep_col(world, apath, px, py, zlo, zhi):
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in (hits or []):
        act = h.to_tuple()[9]
        if act is not None and act.get_path_name() == apath:
            return True
    return False


def run():
    t0 = time.time()
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    sm = []
    for a in actors:
        try:
            if a.get_class().get_name() == 'StaticMeshActor':
                sm.append(a)
        except Exception:
            pass

    # ---- 1. walkable centre-column sweep, full miss list with bounds ----
    walk_miss = []
    walk_hit = 0
    for a in sm:
        label = a.get_actor_label()
        if role_of(label) != 'walkable':
            continue
        comp = a.static_mesh_component
        if not comp:
            continue
        o, e = a.get_actor_bounds(False)
        if sweep_col(world, a.get_path_name(), o.x, o.y, o.z - e.z - 15.0, o.z + e.z + 15.0):
            walk_hit += 1
        else:
            walk_miss.append({'label': label,
                              'c': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                              'e': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]})
    res['walkable_total_hit'] = walk_hit
    res['walkable_miss'] = walk_miss

    # ---- 2. 9-point retry on the misses ----
    by_label = {a.get_actor_label(): a for a in sm}
    retry_res = []
    still_miss = []
    for m in walk_miss:
        a = by_label.get(m['label'])
        if not a:
            continue
        cx, cy, cz = m['c']
        ex, ey, ez = m['e']
        apath = a.get_path_name()
        r = 0.7 * max(ex, ey)
        hit_pts = []
        for k in range(8):
            ang = k * math.pi / 4.0
            px = cx + r * math.cos(ang)
            py = cy + r * math.sin(ang)
            if sweep_col(world, apath, px, py, cz - ez - 15.0, cz + ez + 15.0):
                hit_pts.append(k)
        if hit_pts:
            retry_res.append((m['label'], hit_pts))
        else:
            still_miss.append(m['label'])
    res['retry_resolved'] = len(retry_res)
    res['retry_sample'] = retry_res[:10]
    res['still_miss'] = still_miss

    # ---- 3. ring scan around the ship axis at the sun-deck segment z ----
    axis_x, axis_y = 92.4, -92.5
    seg = by_label.get('Airship_-_Sun_Deck_Core_Segment_1-01')
    ring = {}
    if seg:
        o, e = seg.get_actor_bounds(False)
        zc = o.z
        apath = seg.get_path_name()
        for radius in (600, 800, 1000, 1200, 1300, 1500, 1600, 1800):
            hits_r = 0
            for k in range(16):
                ang = k * math.pi / 8.0
                px = axis_x + radius * math.cos(ang)
                py = axis_y + radius * math.sin(ang)
                if sweep_col(world, apath, px, py, zc - 60.0, zc + 60.0):
                    hits_r += 1
            ring[str(radius)] = hits_r
    res['ring_scan_segment1_01'] = ring

    # ---- 4. blocking retry stats + histogram ----
    b_stats = collections.Counter()
    b_miss_kw = collections.Counter()
    for a in sm:
        label = a.get_actor_label()
        if role_of(label) != 'blocking':
            continue
        comp = a.static_mesh_component
        if not comp:
            continue
        o, e = a.get_actor_bounds(False)
        apath = a.get_path_name()
        if sweep_col(world, apath, o.x, o.y, o.z - e.z - 15.0, o.z + e.z + 15.0):
            b_stats['centre_hit'] += 1
            continue
        b_stats['centre_miss'] += 1
        r = 0.7 * max(e.x, e.y)
        hit = False
        for k in range(8):
            ang = k * math.pi / 4.0
            px = o.x + r * math.cos(ang)
            py = o.y + r * math.sin(ang)
            if sweep_col(world, apath, px, py, o.z - e.z - 15.0, o.z + e.z + 15.0):
                hit = True
                break
        if hit:
            b_stats['retry_hit'] += 1
        else:
            b_stats['still_miss'] += 1
            for word in label.replace('_', ' ').split():
                if len(word) > 3:
                    b_miss_kw[word.lower()] += 1
                    break
    res['blocking_stats'] = dict(b_stats)
    res['blocking_still_miss_words'] = dict(b_miss_kw.most_common(20))

    res['seconds'] = round(time.time() - t0, 1)
    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE4 done -> %s' % OUT)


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
        unreal.log_warning('VALIDATE4 failed: no level')
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)