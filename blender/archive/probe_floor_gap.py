"""Probe what is actually at the r~24 'miss' ring on the main floor (and lower)."""
import bpy, json, math
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()

report = {'main': [], 'lower': []}
for tag, z_fine, r_probe, ang_probe in (
    ('main', -12.209, 24.0, 15.0),
    ('main', -12.209, 24.0, 90.0),
    ('lower', -15.3734, 16.0, 15.0),
    ('lower', -15.3734, 16.0, 90.0),
):
    a = math.radians(ang_probe)
    x = CX + r_probe * math.cos(a)
    y = CY + r_probe * math.sin(a)
    info = []
    # downward ray, generous distance, list first 4 hits
    res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, Vector((x, y, z_fine + 1.0)), Vector((0, 0, -1)), distance=2.0)
    while res and len(info) < 4:
        info.append({'z': round(loc.z, 4), 'obj': ob.name})
        # step ray origin just below the hit and continue
        res, loc, nrm, idx, ob, mat = scn.ray_cast(dg, loc + Vector((0, 0, 1e-4)), Vector((0, 0, -1)), distance=1.5)
    report[tag].append({'at': [ang_probe, r_probe], 'down_hits': info,
                        'z_fine': z_fine})
    print(tag, ang_probe, r_probe, '->', info)

# objects whose world bounding box overlaps r 22.5..26 at z -12.3..-12.1 (main)
def objs_in_ring(z_lo, z_hi, r_lo, r_hi):
    out = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.data is None or len(o.data.vertices) == 0:
            continue
        corners = [o.matrix_world @ Vector(corner) for corner in o.bound_box]
        rs = [( (cx - CX)**2 + (cy - CY)**2 )**0.5 for cx, cy, cz in corners]
        if max(rs) < r_lo - 0.5:
            continue
        zs = [cz for cx, cy, cz in corners]
        if max(zs) < z_lo or min(zs) > z_hi:
            continue
        out.append({'name': o.name, 'r': [round(min(rs),2), round(max(rs),2)],
                    'z': [round(min(zs),2), round(max(zs),2)],
                    'hidden': not o.visible_get()})
    return out

for tag, (z_lo, z_hi, r_lo, r_hi) in {
    'main_ring': (-12.45, -12.05, 22.5, 26.0),
    'lower_ring': (-15.65, -15.25, 14.5, 17.5),
}.items():
    rows = objs_in_ring(z_lo, z_hi, r_lo, r_hi)
    rows.sort(key=lambda r: r['name'])
    print('RING', tag, len(rows))
    for r in rows[:40]:
        print('  ', r['name'], r['r'], r['z'], 'hidden' if r['hidden'] else '')

with open(ROOT + '/recovery_review/floor_probe.json', 'w') as f:
    json.dump(report, f, indent=1)
print('PROBE DONE')
