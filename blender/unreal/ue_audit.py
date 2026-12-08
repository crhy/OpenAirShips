"""oas-u00 Unreal-side audit of Lvl_AirShip. Read-only; runs headless.

Run (commandlet-style, no GPU):
  UnrealEditor-Cmd /media/rhy/data/OpenAirShipsUE/OpenAirShips.uproject \
      -ExecCmds="py <this file>" -nullrhi -unattended -nosplash -log
  (fallback if -Cmd exits before the map loads: same command with UnrealEditor instead)

Checks every static mesh actor in the level: missing/default materials, no collision on
walkable or blocking things, Nanite off on >100k-tri meshes, actors below the world kill-Z
(or outside the hull bounds), duplicate overlapping actors, missing PlayerStart.
Stable ids `<check>:<actor label>`; severity critical/major/minor as in blender/audit
(critical = breaks walking/collision, major = visibly wrong, minor = polish).
Writes out/ue_audit.json + out/ue_audit.md, then quits the editor.
"""
import unreal, json, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
FINDINGS = []
ST = {'n': 0, 'h': None, 'waited': 0}

# Blender-metres keywords -> role. Only labels matching these get a collision check.
WALKABLE = ('floor', 'stair', 'staircase', 'step', 'tread', 'deck', 'ramp', 'landing',
            'platform', 'walkway', 'path', 'sidewalk', 'pavement', 'escalator', 'ground')
BLOCKING = ('wall', 'railing', 'rail', 'balustrade', 'fence', 'door', 'window', 'glass',
            'counter', 'bar', 'desk', 'table', 'chair', 'stool', 'bench', 'bed', 'bunk',
            'couch', 'sofa', 'shelf', 'bookcase', 'bookshelf', 'armoire', 'wardrobe',
            'cabinet', 'drawer', 'fridge', 'oven', 'stove', 'sink', 'toilet', 'shower',
            'tub', 'jacuzzi', 'locker', 'vending', 'machine', 'pillar', 'column', 'pipe',
            'speaker', 'monitor', 'computer', 'piano', 'box', 'crate', 'barrel', 'plant',
            'pot', 'tree', 'sculpture', 'statue', 'mirror', 'painting', 'picture', 'lamp')
# scenery that legitimately lives outside the hull
OUTSIDE_OK = ('valley', 'terrain', 'cloud', 'sky', 'water', 'ocean', 'sea', 'landscape',
              'foliage_field', 'atmosphere', 'sun', 'skymap', 'ground_plane_ext',
              'jungle', 'wailau')
# external propulsion: engines/thrusters mount outside the hull envelope by design
# (AGENTS.md: thrusters on the equator), so they legitimately exceed the hull bounds box.
HULL_EXCLUDE = ('propulsion', 'duct', 'thruster', 'engine', 'fan', 'impeller', 'nacelle')

# structural floors/decks get an 8x8 grid-sweep collision check; stairs/ramps/steps/treads
# get a finer 16x16 sweep. Everything else matching a walkable keyword (carpets, ceilings,
# furniture on a "Main_Floor_*"/"Lower_Deck_*" label, vines, trees) is skipped: keyword role
# matching mislabels them and thin/ring geometry gives sweep false negatives (measured in
# out/validate3..5.json). DECOR_DENY keeps those out of the structural check.
STRUCTURAL = ('floor', 'deck', 'platform', 'landing')
STAIRY = ('stair', 'ramp', 'step', 'tread')
DECOR_DENY = ('carpet', 'ceiling', 'underlay', 'reveal', 'lawn', 'meadow', 'valley',
              'vine', 'tree', 'palm', 'grass', 'soundbar', 'television', 'bookcase',
              'fittings', 'wall', 'lining', 'balustrade', 'window', 'glass', 'tunnel',
              'pipe', 'partition', 'infill')

DEFAULT_MAT = ('DefaultMaterial', 'None')
COLL_CENSUS = {'walkable': {'total': 0, 'disabled': 0, 'swept': 0, 'cov_sum': 0, 'zero': 0},
               'blocking': {'total': 0, 'disabled': 0},
               'stair_swept': 0, 'stair_zero': 0}


def is_structural(label):
    low = label.lower()
    return any(k in low for k in STRUCTURAL) and not any(k in low for k in DECOR_DENY)


def is_stairy(label):
    low = label.lower()
    return any(k in low for k in STAIRY)


def self_hit(world, apath, px, py, zlo, zhi):
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
            5.0, 5.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
            True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception:
        return None
    for h in (hits or []):
        try:
            act = h.to_tuple()[9]
            if act is not None and act.get_path_name() == apath:
                return True
        except Exception:
            continue
    return False


def grid_coverage(world, a, n):
    """(hits, cells): centre column + n x n vertical capsule sweeps over the actor's bbox.

    Each cell is swept from both ends. An object that rests on a floor is invisible to a sweep that
    starts below it, because the floor blocks every cell - measured for Gym_-_Pool_Steps in
    out/validate21.json: 0 hits sweeping up, 918 sweeping down over the same 32x32 grid. Counting a
    cell as covered when either direction hits is a superset of the old one-direction test, so it
    cannot hide an actor that genuinely has no collision surface.
    """
    o, e = a.get_actor_bounds(False)
    apath = a.get_path_name()
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    hits = 0
    cells = 1
    if self_hit(world, apath, o.x, o.y, zlo, zhi) or self_hit(world, apath, o.x, o.y, zhi, zlo):
        hits += 1
    for iy in range(n):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
        for ix in range(n):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
            cells += 1
            if (self_hit(world, apath, x, y, zlo, zhi)
                    or self_hit(world, apath, x, y, zhi, zlo)):
                hits += 1
    return hits, cells


def add(check, label, severity, detail):
    FINDINGS.append({'id': '%s:%s' % (check, label), 'check': check,
                     'severity': severity, 'actor': label, 'detail': detail})


def role_of(label):
    low = label.lower()
    if any(k in low for k in WALKABLE):
        return 'walkable'
    if any(k in low for k in BLOCKING):
        return 'blocking'
    return None


def run_audit():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    unreal.log_warning('UEAUDIT level loaded: %d actors' % len(actors))

    # ---- kill-Z (world settings; the map does not override it, verified on the .umap) ----
    kill_z = None
    try:
        kill_z = unreal.get_default_object(unreal.WorldSettings).kill_z
    except Exception as e:
        unreal.log_warning('UEAUDIT kill_z unavailable: %s' % e)

    # ---- census ----
    sm_actors = []
    playerstarts = 0
    static_lights = 0
    lights_seen = 0
    mobility_queryable = True

    def light_is_static(a):
        try:
            rc = a.root_component
        except Exception:
            return None
        try:
            return rc.get_mobility()
        except Exception:
            pass
        try:
            return rc.get_editor_property('mobility')
        except Exception:
            return None

    mob_enum = getattr(unreal, 'MobilityEnum', None)
    if mob_enum is None:
        try:
            mob_enum = unreal.EnumBase.MobilityEnum
        except Exception:
            mob_enum = None
    static_enum = getattr(mob_enum, 'STATIC', None) if mob_enum else None

    def is_light(a):
        try:
            if isinstance(a, unreal.Light):
                return True
        except Exception:
            pass
        return a.get_class().get_name().endswith('Light')

    def is_sm_actor(a):
        try:
            if isinstance(a, unreal.StaticMeshActor):
                return True
        except Exception:
            pass
        return a.get_class().get_name() == 'StaticMeshActor'

    for a in actors:
        cls = a.get_class().get_name()
        if cls == 'PlayerStart':
            playerstarts += 1
        if is_light(a):
            lights_seen += 1
            m = light_is_static(a)
            if m is None or static_enum is None:
                mobility_queryable = False
            elif m == static_enum:
                static_lights += 1
        if is_sm_actor(a):
            sm_actors.append(a)

    # ---- hull bounds reference: the biggest mesh whose name says hull/exterior/shell ----
    hull_box = None
    hull_src = None
    hull_candidates = []
    for a in sm_actors:
        comp = a.static_mesh_component
        mn = (comp.static_mesh.get_name() if comp and comp.static_mesh else '') or ''
        low = mn.lower()
        if 'hull' in low or 'exterior' in low or 'shell' in low:
            o, e = a.get_actor_bounds(False)
            hull_candidates.append((e.x * e.y * e.z, a, mn))
    if hull_candidates:
        hull_candidates.sort(key=lambda t: -t[0])
        _vol, hull_actor, hull_mesh = hull_candidates[0]
        hull_src = (hull_actor.get_actor_label(), hull_mesh)
        o, e = hull_actor.get_actor_bounds(False)
        hull_box = (o, e)
    hull_lo = None
    if hull_box:
        o, e = hull_box
        hull_lo = (o.x - e.x, o.y - e.y, o.z - e.z)
        hull_hi = (o.x + e.x, o.y + e.y, o.z + e.z)

    # ---- duplicates: same mesh + same transform ----
    groups = collections.defaultdict(list)
    actor_key = {}
    for a in sm_actors:
        comp = a.static_mesh_component
        sm = comp.static_mesh if comp else None
        if not sm:
            continue
        o, _ = a.get_actor_bounds(False)
        s = a.get_actor_scale3d()
        r = a.get_actor_rotation()
        key = (sm.get_path_name(),
               round(o.x, 1), round(o.y, 1), round(o.z, 1),
               round(s.x, 3), round(s.y, 3), round(s.z, 3),
               round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1))
        groups[key].append(a)

    zero_slot_actors = 0
    for a in sm_actors:
        label = a.get_actor_label()
        comp = a.static_mesh_component
        if not comp:
            continue
        sm = comp.static_mesh
        if not sm:
            continue

        # 1. materials
        n_mat = comp.get_num_materials()
        bad_slots = []
        for i in range(n_mat):
            m = comp.get_material(i)
            if m is None or m.get_name() in DEFAULT_MAT:
                bad_slots.append(i)
        if n_mat == 0:
            zero_slot_actors += 1
            add('missing_material', label, 'major', 'no material slots')
        elif bad_slots:
            add('missing_material', label, 'major',
                'slots %s default/empty of %d' % (bad_slots, n_mat))

        # 2. collision on walkable / blocking things.
        #    is_collision_enabled() is the reliable per-actor signal. Sweep verification runs
        #    only for structural floors/decks (8x8) and stairy actors (16x16): keyword role
        #    matching also catches furniture and thin decor on "Main_Floor_*"/"Lower_Deck_*"
        #    labels, and thin/ring geometry gives sweep false negatives (measured in
        #    out/validate3..5.json), so other walkable-labelled actors are not swept.
        role = role_of(label)
        if role:
            enabled = True
            try:
                enabled = comp.is_collision_enabled()
            except Exception:
                pass
            COLL_CENSUS[role]['total'] += 1
            if not enabled:
                COLL_CENSUS[role]['disabled'] += 1
                sev = 'critical' if role == 'walkable' else 'major'
                add('no_collision_%s' % role, label, sev, 'collision disabled on component')
            elif role == 'walkable':
                low = label.lower()
                deny = any(k in low for k in DECOR_DENY)
                if is_structural(label):
                    hits, cells = grid_coverage(world, a, 32)
                    COLL_CENSUS['walkable']['swept'] += 1
                    COLL_CENSUS['walkable']['cov_sum'] += hits
                    if hits == 0:
                        COLL_CENSUS['walkable']['zero'] += 1
                        add('no_collision_walkable', label, 'critical',
                            'no collision surface: centre column + 32x32 grid sweep all miss')
                elif is_stairy(label) and not deny:
                    hits, cells = grid_coverage(world, a, 32)
                    COLL_CENSUS['stair_swept'] += 1
                    if hits == 0:
                        COLL_CENSUS['stair_zero'] += 1
                        add('no_collision_walkable', label, 'major',
                            'no collision surface: centre column + 32x32 grid sweep all miss')

        # 3. Nanite off on heavy meshes
        try:
            tris = sm.get_num_triangles()
            nanite_tris = sm.get_num_nanite_triangles()
            if tris > 100000 and nanite_tris == 0:
                add('nanite_off', label, 'minor', '%d triangles, Nanite off' % tris)
        except Exception:
            pass

        # 4. below kill-Z
        if kill_z is not None:
            try:
                o, e = a.get_actor_bounds(False)
                if o.z + e.z < kill_z:
                    add('below_killz', label, 'major',
                        'top %.0f cm below kill-Z %.0f cm' % (o.z + e.z, kill_z))
            except Exception:
                pass

        # 5. outside hull bounds (scenery and external propulsion excluded)
        if hull_lo:
            low = label.lower()
            if not any(k in low for k in OUTSIDE_OK) and not any(k in low for k in HULL_EXCLUDE):
                try:
                    o, e = a.get_actor_bounds(False)
                    c = (o.x, o.y, o.z)
                    if not (hull_lo[0] <= c[0] <= hull_hi[0] and hull_lo[1] <= c[1] <= hull_hi[1]
                            and hull_lo[2] <= c[2] <= hull_hi[2]):
                        add('outside_hull_bounds', label, 'major',
                            'centre (%.0f, %.0f, %.0f) outside hull box' % c)
                except Exception:
                    pass

        # 6. duplicate overlapping actors (flagged in a second pass below)

    for key, members in groups.items():
        if len(members) > 1:
            for a in members:
                others = [x.get_actor_label() for x in members if x is not a]
                add('duplicate_actor', a.get_actor_label(), 'major',
                    'same mesh+transform as %s' % ', '.join(others[:3]))

    # 7. missing PlayerStart
    if playerstarts == 0:
        add('missing_playerstart', 'Lvl_AirShip', 'critical', 'no PlayerStart actor in the level')

    # lightmap note: UE5.8 Python exposes no lightmap-UV query on StaticMesh (verified via
    # dir()); the Blender-side audit (blender/audit/out/audit.json, check lightmap_uv) covers it.
    if not mobility_queryable:
        lightmap_note = ('lighting: %d light(s), mobility not queryable from Python - '
                         'lightmap-UV check delegated to the Blender audit (check lightmap_uv)'
                         % lights_seen)
    elif static_lights:
        lightmap_note = ('static lighting in use (%d static light(s)); lightmap-UV presence is not '
                         'queryable from UE5.8 Python - see the Blender audit check lightmap_uv'
                         % static_lights)
    else:
        lightmap_note = ('level uses dynamic lighting (%d light(s), none static) - '
                         'lightmap-UV check not applicable' % lights_seen)

    write_outputs(len(actors), len(sm_actors), playerstarts, kill_z, hull_lo, hull_src,
                  zero_slot_actors, lightmap_note)


def write_outputs(n_actors, n_sm, n_ps, kill_z, hull_lo, hull_src, zero_slot_actors, lightmap_note):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'ue_audit.json'), 'w') as f:
        json.dump(FINDINGS, f, indent=1)
    counts = collections.defaultdict(lambda: collections.Counter())
    for fd in FINDINGS:
        counts[fd['check']][fd['severity']] += 1
    lines = ['# ue_audit.md - Lvl_AirShip Unreal-side audit (oas-u00)', '']
    lines.append('Actors: %d (%d static meshes, %d with zero material slots), PlayerStarts: %d, '
                 'kill-Z: %s cm.' % (n_actors, n_sm, zero_slot_actors, n_ps, kill_z))
    lines.append('Hull bounds reference: %s' % (
        ('%s (mesh %s)' % (hull_src[0], hull_src[1])) if hull_src else 'NOT FOUND - check skipped'))
    lines.append(lightmap_note)
    wc = COLL_CENSUS['walkable']
    bc = COLL_CENSUS['blocking']
    avg = (wc['cov_sum'] / wc['swept']) if wc['swept'] else 0
    lines.append('Collision census: %d walkable + %d blocking actors, %d with collision disabled. '
                 'Structural floors/decks 32x32-swept: %d (%d zero-coverage); stairy 32x32-swept: %d '
                 '(%d zero-coverage). Avg structural coverage %.0f/%d cells.' % (
                     wc['total'], bc['total'], wc['disabled'] + bc['disabled'],
                     wc['swept'], wc['zero'], COLL_CENSUS['stair_swept'], COLL_CENSUS['stair_zero'],
                     avg, wc['swept'] * 1025))
    lines.append('Collision method: is_collision_enabled() for every walkable/blocking actor, plus '
                 'capsule-sweep coverage (r=5, half-height=5, complex) on structural floors/decks and '
                 'stairy actors (32x32 grid + centre column, swept from both ends). Keyword role '
                 'matching also catches furniture/decor, and thin or ring geometry gives '
                 'coarse-grid false negatives '
                 '(measured in out/validate3..6.json: Sun_Deck_Path is a thin ribbon the 8x8 grid '
                 'missed), so 32x32 is used and other walkable-labelled actors are not swept; '
                 'per-actor blocking collision is verified by the walk-test route sweeps '
                 '(out/walk.json), not per-actor here.')
    lines.append('')
    lines.append('| check | critical | major | minor | total |')
    lines.append('|-------|----------|-------|-------|-------|')
    sev_order = ['critical', 'major', 'minor']
    for chk in sorted(counts):
        row = counts[chk]
        lines.append('| %s | %d | %d | %d | %d |' % (
            chk, row.get('critical', 0), row.get('major', 0), row.get('minor', 0), sum(row.values())))
    lines.append('')
    lines.append('Severity: critical = breaks walking/collision, major = visibly wrong, minor = polish.')
    lines.append('')
    lines.append('## Worst findings')
    rank = {'critical': 0, 'major': 1, 'minor': 2}
    worst = sorted(FINDINGS, key=lambda fd: (rank[fd['severity']], fd['id']))[:10]
    for fd in worst:
        lines.append('- [%s] %s - %s' % (fd['severity'], fd['id'], fd['detail']))
    with open(os.path.join(OUT, 'ue_audit.md'), 'w') as f:
        f.write('\n'.join(lines) + '\n')
    unreal.log_warning('UEAUDIT done: %d findings -> %s' % (len(FINDINGS), OUT))


def tick(dt):
    ST['n'] += 1
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    try:
        n = len(eas.get_all_level_actors())
    except Exception:
        n = 0
    if n > 0:
        ST['waited'] += 1
        if ST['waited'] >= 60:          # let streaming/shaders settle after the map appears
            try:
                run_audit()
            finally:
                try:
                    unreal.unregister_slate_post_tick_callback(ST['h'])
                except Exception:
                    pass
                unreal.SystemLibrary.quit_editor()
    elif ST['n'] > 900:
        unreal.log_warning('UEAUDIT FAILED: level never loaded (%d ticks)' % ST['n'])
        with open(os.path.join(OUT, 'ue_audit_error.txt'), 'w') as f:
            f.write('level never loaded in 900 ticks\n')
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()


unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)