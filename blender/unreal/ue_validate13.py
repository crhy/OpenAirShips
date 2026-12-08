"""Diagnose why Gym_-_Pool_Steps fails the ue_audit grid sweep after the oas-f001 re-import.

Checks: candidate actors (label/path/bounds/mesh/tris/collision flag), a vertical self-trace at the
steps centre (r=5 and r=32) listing every hit, and a horizontal trace through the block. Read-only.
Run: UnrealEditor-Cmd <uproject> -ExecCmds="py <abs>/ue_validate13.py" -nullrhi -unattended -nosplash -log
"""
import unreal, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
TT = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
log = lambda *a: unreal.log_warning('V13 ' + ' '.join(str(x) for x in a))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}


def tris_of(sm):
    try:
        return sm.get_num_triangles(0)
    except Exception:
        return -1


cands = [a for a in eas.get_all_level_actors()
         if 'Pool_Steps' in a.get_actor_label() or 'Pool_Rails' in a.get_actor_label()]
res['candidates'] = []
for a in cands:
    o, e = a.get_actor_bounds(False)
    info = {'label': a.get_actor_label(), 'path': a.get_path_name(),
            'centre': [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
            'extents': [round(e.x, 1), round(e.y, 1), round(e.z, 1)]}
    for comp in a.get_components_by_class(unreal.StaticMeshComponent):
        sm = comp.get_editor_property('static_mesh')
        if sm:
            info['mesh'] = sm.get_name()
            info['tris'] = tris_of(sm)
            bs = sm.get_editor_property('body_setup')
            info['trace_flag'] = str(bs.get_editor_property('collision_trace_flag')) if bs else None
            try:
                info['comp_collision_enabled'] = comp.is_collision_enabled()
            except Exception:
                info['comp_collision_enabled'] = None
    res['candidates'].append(info)
    log('candidate %r mesh=%s tris=%s flag=%s col=%s' % (
        info['label'], info.get('mesh'), info.get('tris'), info.get('trace_flag'),
        info.get('comp_collision_enabled')))

steps = [a for a in cands if a.get_actor_label() == 'Gym_-_Pool_Steps']
if steps:
    a = steps[0]
    o, e = a.get_actor_bounds(False)
    zlo, zhi = o.z - e.z - 15.0, o.z + e.z + 15.0
    res['zlo_zhi'] = [round(zlo, 1), round(zhi, 1)]
    for r in (5.0, 32.0):
        hits = unreal.SystemLibrary.capsule_trace_multi(
            world, unreal.Vector(o.x, o.y, zlo), unreal.Vector(o.x, o.y, zhi),
            r, r, TT, True, [], unreal.DrawDebugTrace.NONE, True)
        hl = []
        for h in (hits or []):
            t = h.to_tuple()
            act = t[9]
            hl.append({'actor': act.get_actor_label() if act else None,
                       'z': round(t[2], 1),
                       'nz': round(t[7].z, 2) if hasattr(t[7], 'z') else None})
        res['vert_trace_r%d' % int(r)] = hl
        log('vert trace r=%d hits=%d %s' % (r, len(hl), hl[:8]))
    # horizontal trace through the block at mid height, along +x, to see the cross-section
    zm = o.z
    hits = unreal.SystemLibrary.capsule_trace_multi(
        world, unreal.Vector(o.x - 150, o.y, zm), unreal.Vector(o.x + 150, o.y, zm),
        5.0, 5.0, TT, True, [], unreal.DrawDebugTrace.NONE, True)
    hl = []
    for h in (hits or []):
        t = h.to_tuple()
        act = t[9]
        hl.append({'actor': act.get_actor_label() if act else None, 'x': round(t[0], 1), 'z': round(t[2], 1)})
    res['horiz_trace'] = hl
    log('horiz trace hits=%d %s' % (len(hl), hl[:8]))
else:
    res['error'] = 'no Gym_-_Pool_Steps actor found'
    log('ERROR: no Gym_-_Pool_Steps actor')

with open(os.path.join(OUT, 'validate13.json'), 'w') as f:
    json.dump(res, f, indent=1)
log('done -> validate13.json')