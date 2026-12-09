"""READ-ONLY walk diagnosis for oas-f009: why helix1_up/helix1_down lost floor support at
(-4.36, 7.7, -12.22) Blender metres after the f009 hull re-import. Does NOT save. Run via
commandlet: UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_probe_walk_f009.py"
-nullrhi -unattended -nosplash -log

Traces the walk_test floor_support capsule at the no-floor point and its lane neighbours in
BOTH the current level (f009 import) and the pre-import backup (f008 state,
/Game/AirShip/Lvl_AirShip_pre_f009), waiting 30 ticks per load exactly like walk_test, so the
collision scene is settled. The hit diff names the actor whose collision changed.
"""
import json
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
FOL = ('palm', 'Palm', 'Orchard', 'Jungle', 'Sun_Deck_Tree', 'Sun_Deck_Palm', 'grass', 'Grass',
       'Plant', 'plant', 'Potted', 'vine', 'Vine', 'arbor', 'Strawberr', 'Calathea', 'Pachira',
       'Meadow_-_Dense', 'Wedding_arbor', 'Pergola', 'bulb', 'Bulb', 'Lamp', 'lamp', 'pendant')

log = lambda *a: unreal.log_warning('OAS_F009_WALKPROBE ' + ' '.join(str(x) for x in a))
ST = {'n': 0, 'h': None, 'waited': 0, 'stage': 0}


def ue(p, dz=0.0):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0 + dz)


def is_fol(lab):
    return any(k in lab for k in FOL)


def dump_trace(world, name, p):
    v = ue(p)
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(v.x, v.y, v.z + 126), unreal.Vector(v.x, v.y, v.z - 120),
        32.0, 94.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    rows = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        lab = act.get_actor_label() if act else None
        nrm = t[7]
        nz = nrm.z if hasattr(nrm, 'z') else None
        rows.append({'actor': lab, 'nz': round(nz, 3) if nz is not None else None,
                     'foliage': is_fol(lab) if lab else None})
    log('%s | %s at %s: %d hits' % (ST['stage'], name, p, len(rows)))
    for r in rows:
        log('   %s' % json.dumps(r))
    return rows


def probe_points():
    a = [-3.33, 8.6, -12.28]
    b = [-6.08, 6.2, -12.13]
    pts = {'nofloor_sample': [-4.36, 7.7, -12.22], 'lane22': [-3.06, 8.74, -12.4],
           'lane23': a, 'lane24': b}
    for t in (0.25, 0.5, 0.75):
        pts['seg_%.2f' % t] = [round(a[i] + (b[i] - a[i]) * t, 3) for i in range(3)]
    return pts


def run_stage(map_path, report):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = len(eas.get_all_level_actors())
    log('stage %d (%s): %d actors' % (ST['stage'], map_path, n))
    report['stage%d_actors' % ST['stage']] = n
    for name, p in probe_points().items():
        report['stage%d_%s' % (ST['stage'], name)] = dump_trace(world, name, p)


def tick(dt):
    ST['n'] += 1
    if ST['waited'] < 30:
        ST['waited'] += 1
        return
    ST['waited'] = 0
    if ST['stage'] == 0:
        ST['stage'] = 1
        run_stage('/Game/AirShip/Lvl_AirShip', report)
        unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip_pre_f009')
        return
    if ST['stage'] == 1:
        ST['stage'] = 2
        run_stage('/Game/AirShip/Lvl_AirShip_pre_f009', report)
        with open(os.path.join(OUT, 'walk_probe_f009.json'), 'w') as f:
            json.dump(report, f, indent=1)
        log('PROBE DONE (no save)')
        try:
            unreal.unregister_slate_post_tick_callback(ST['h'])
        except Exception:
            pass
        unreal.SystemLibrary.quit_editor()
    if ST['n'] > 1800:
        log('FAILED: timeout')
        unreal.SystemLibrary.quit_editor()


report = {}
unreal.EditorLoadingAndSavingUtils.load_map('/Game/AirShip/Lvl_AirShip')
ST['h'] = unreal.register_slate_post_tick_callback(tick)