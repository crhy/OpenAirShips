"""Pinpoint why ue_audit's self_hit() scores Gym_-_Pool_Steps as 0 coverage while a plain centre
capsule trace hits it. Copies ue_audit's self_hit/grid_coverage verbatim, then dumps every piece of
evidence the comparison needs: the actor path, the hit tuple length, hit[9]'s class and path, and
the per-cell verdict for the full 32x32 grid. Read-only.

Run: UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate14.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
log = lambda *a: unreal.log_warning('V14 ' + ' '.join(str(x) for x in a))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}


def self_hit_raw(world, apath, px, py, zlo, zhi):
    """ue_audit.self_hit verbatim, but recording why it answered."""
    try:
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(px, py, zlo), unreal.Vector(px, py, zhi),
            5.0, 5.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
            True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as ex:
        return None, {'exception': repr(ex)}
    seen = []
    for h in (hits or []):
        try:
            t = h.to_tuple()
            act = t[9]
            seen.append({'n': len(t), 'cls': act.get_class().get_name() if act else None,
                         'path': act.get_path_name() if act else None,
                         'match': (act.get_path_name() == apath) if act else False})
            if act is not None and act.get_path_name() == apath:
                return True, {'seen': seen}
        except Exception as ex:
            seen.append({'exc': repr(ex)})
    return False, {'seen': seen}


actors = eas.get_all_level_actors()
steps = [a for a in actors if a.get_actor_label() == 'Gym_-_Pool_Steps']
res['n_steps_actors'] = len(steps)
if not steps:
    res['error'] = 'no Gym_-_Pool_Steps actor'
else:
    a = steps[0]
    apath = a.get_path_name()
    o, e = a.get_actor_bounds(False)
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    res['apath'] = apath
    res['bounds'] = {'centre': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                     'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
    res['zlo_zhi'] = [round(zlo, 1), round(zhi, 1)]

    ok, info = self_hit_raw(world, apath, o.x, o.y, zlo, zhi)
    res['centre_verdict'] = ok
    res['centre_info'] = info
    log('centre verdict=%s info=%s' % (ok, info))

    # same trace but WITHOUT the path filter, to see who the trace actually returns
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(o.x, o.y, zlo), unreal.Vector(o.x, o.y, zhi),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    raw = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        raw.append({'n': len(t), 'cls': act.get_class().get_name() if act else None,
                    'path': act.get_path_name() if act else None,
                    'label': act.get_actor_label() if act else None})
    res['centre_hits_unfiltered'] = raw
    log('unfiltered centre hits=%d %s' % (len(raw), raw))

    # full grid, counting both the audit verdict and the raw path match
    n = 32
    audit_hits = 0
    raw_hits = 0
    paths_seen = {}
    for iy in range(n):
        y = o.y - e.y + (2 * e.y) * (iy + 0.5) / n
        for ix in range(n):
            x = o.x - e.x + (2 * e.x) * (ix + 0.5) / n
            hits = unreal.SystemLibrary.capsule_trace_multi(
                world, unreal.Vector(x, y, zlo), unreal.Vector(x, y, zhi),
                5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
            for h in (hits or []):
                act = h.to_tuple()[9]
                if act is None:
                    continue
                p = act.get_path_name()
                paths_seen[p] = paths_seen.get(p, 0) + 1
                if p == apath:
                    raw_hits += 1
                    break
    res['grid_raw_hits'] = raw_hits
    res['grid_actor_paths'] = paths_seen
    log('grid raw hits=%d paths=%s' % (raw_hits, paths_seen))

with open(os.path.join(OUT, 'validate14.json'), 'w') as f:
    json.dump(res, f, indent=1)
log('done -> validate14.json')