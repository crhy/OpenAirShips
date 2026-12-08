"""oas-f001 validation 12: UE ground truth for the fix design. Read-only.

Dumps (out/validate12.json):
  1. Folder census: every actor whose folder starts with AirShip/, grouped by folder, with
     labels of stair/pool/gym/landing/sun-deck actors (decides full-chunk vs surgical reimport).
  2. Target actors (staircase x6, Gym_-_Pool_Steps, pool/gym/landing/sun-deck-ish): bounds,
     collision_enabled, triangle count (lod 0), whether a static mesh exists.
  3. Landing area: every hit below the helix lane top + a radial/azimuth fan at deck height,
     to see what floor exists near the sun-deck landing.
  4. Tread mapping: at 8 nofloor helix samples, a radial fan (r 7.5..10.5 m at the sample's
     azimuth, trace down from sample z+100) -> where the tread top actually is in UE (z + radius).
"""
import unreal, json, os, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out', 'validate12.json')
ROUTES = json.load(open(os.path.join(HERE, 'routes.json')))
WL = json.load(open(ROUTES['helix_source']))
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
CX, CY = 0.923723, 0.925320
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
       'Meadow_-_Dense', 'Wedding_arbor', 'Pergola', 'bulb', 'Bulb', 'Lamp', 'lamp', 'pendant')
ST = {'n': 0, 'h': None, 'waited': 0}


def is_fol(lab):
    return any(k in lab for k in FOL)


def ue(p, dz=0.0):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0 + dz)


def hits_below(world, p, r=32.0, up=60.0, down=120.0):
    v = ue(p)
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(v.x, v.y, v.z + up), unreal.Vector(v.x, v.y, v.z - down),
            r, (up + down) / 2.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return [{'error': str(ex)}]
    out = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        nrm = t[7]
        loc = t[3] if len(t) > 3 else None
        out.append({'label': act.get_actor_label() if act else '?',
                    'nz': round(nrm.z, 2) if hasattr(nrm, 'z') else None,
                    'z_bl': round(loc.z / 100, 2) if loc is not None and hasattr(loc, 'z') else None})
    return out


def tris_of(sm):
    for arg in (0,):
        try:
            return sm.get_num_triangles(arg)
        except Exception:
            pass
    try:
        return sm.get_num_triangles()
    except Exception:
        return None


def run():
    res = {}
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = eas.get_all_level_actors()

    # 1. folder census
    folders = collections.Counter()
    stair_labels = []
    for a in actors:
        fp = str(a.get_folder_path())
        folders[fp] += 1
        low = a.get_actor_label().lower()
        if any(k in low for k in ('staircase', 'spiral', 'curved_segment', 'pool', 'gym',
                                  'landing', 'sun_deck', 'sun deck')):
            stair_labels.append({'label': a.get_actor_label(), 'folder': fp,
                                 'cls': a.get_class().get_name()})
    res['folders'] = dict(folders)
    res['target_actors'] = stair_labels

    # 2. target actor detail
    detail = []
    for a in actors:
        low = a.get_actor_label().lower()
        if not any(k in low for k in ('staircase', 'spiral', 'curved_segment', 'pool_steps',
                                      'gym_-_pool', 'landing')):
            continue
        try:
            comp = a.static_mesh_component
            sm = comp.static_mesh if comp else None
            o, e = a.get_actor_bounds(False)
            detail.append({'label': a.get_actor_label(),
                           'folder': str(a.get_folder_path()),
                           'collision_enabled': bool(comp.is_collision_enabled()) if comp else None,
                           'tris': tris_of(sm) if sm else None,
                           'mesh': sm.get_name() if sm else None,
                           'origin_bl': [round(o.x / 100, 2), round(-o.y / 100, 2), round(o.z / 100, 2)],
                           'extents_bl': [round(e.x / 100, 2), round(e.y / 100, 2), round(e.z / 100, 2)]})
        except Exception as ex:
            detail.append({'label': a.get_actor_label(), 'error': str(ex)})
    res['target_detail'] = detail

    # 3. landing area: lane top + fan at deck height
    land = {}
    land['lane_top_hits'] = hits_below(world, [8.667, -3.192, 18.03])
    fan = []
    for daz in range(-30, 31, 10):
        for rr in (7.0, 8.0, 8.65, 9.5, 10.5):
            ang = math.radians(-28 + daz)
            x = CX + rr * math.cos(ang)
            y = CY + rr * math.sin(ang)
            fan.append({'az': -28 + daz, 'r': rr, 'xyz_bl': [round(x, 2), round(y, 2), 18.03],
                        'hits': hits_below(world, [x, y, 18.03], up=100.0, down=200.0)})
    land['deck_fan'] = fan
    res['landing'] = land

    # 4. tread mapping at nofloor samples (radial fan, trace down)
    tm = {}
    for rname in ('helix1_up', 'helix2_up'):
        helix = 'helix1' if '1' in rname else 'helix2'
        lane0 = WL[helix][0]
        # pick 8 spread samples
        n = len(lane0)
        picks = [lane0[int(i * (n - 1) / 7)] for i in range(8)]
        rows = []
        for p in picks:
            ang = math.degrees(math.atan2(p[1] - CY, p[0] - CX))
            fanr = []
            for rr in (7.5, 8.0, 8.65, 9.25, 10.0):
                a = math.radians(ang)
                x = CX + rr * math.cos(a)
                y = CY + rr * math.sin(a)
                hs = hits_below(world, [x, y, p[2]], up=100.0, down=150.0)
                # first upward hit
                up = next((h for h in hs if h.get('nz') is not None and h['nz'] > 0.6), None)
                fanr.append({'r': rr, 'up_z': up['z_bl'] if up else None,
                             'up_label': up['label'] if up else None,
                             'first': hs[0] if hs else None})
            rows.append({'xyz_bl': [round(p[0], 2), round(p[1], 2), round(p[2], 2)], 'fan': fanr})
        tm[rname] = rows
    res['tread_mapping'] = tm

    with open(OUT, 'w') as f:
        json.dump(res, f, indent=1)
    unreal.log_warning('VALIDATE12 done -> %s' % OUT)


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