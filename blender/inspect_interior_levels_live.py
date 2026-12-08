"""Map the airship's interior floor levels, glazing bands, and ceiling heights (read-only)."""
import bpy, json, math
from collections import defaultdict
from mathutils import Vector
ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
hull = bpy.data.objects['Airship - Complete Exterior']
mw = hull.matrix_world
nm = mw.to_3x3().inverted().transposed()
# Horizontal faces inside the hull, binned by 0.25 m height: area of up (floors) vs down (ceilings)
bins = defaultdict(lambda: {'up_area': 0.0, 'down_area': 0.0, 'r_min': 1e9, 'r_max': 0.0})
s2 = 2.5 ** 2
for p in hull.data.polygons:
    n = (nm @ p.normal).normalized()
    if abs(n.z) < 0.97:
        continue
    c = mw @ p.center
    r = math.hypot(c.x - CX, c.y - CY)
    if r > 34.5:
        continue
    b = bins[round(c.z * 4) / 4]
    b['up_area' if n.z > 0 else 'down_area'] += p.area * s2
    b['r_min'] = min(b['r_min'], r); b['r_max'] = max(b['r_max'], r)
levels = {k: v for k, v in sorted(bins.items()) if v['up_area'] + v['down_area'] > 20}
objs = {}
for ob in bpy.context.scene.objects:
    if ob.type not in ('MESH', 'CURVE', 'LIGHT') or ob.name.startswith(('Pergola - Warm', 'Drink', 'Second Drink', 'Orchard', 'Date palm', 'Botanical')):
        continue
    ws = [ob.matrix_world @ Vector(b) for b in ob.bound_box]
    objs[ob.name] = [round(min(w.z for w in ws), 2), round(max(w.z for w in ws), 2),
                     round(max(math.hypot(w.x - CX, w.y - CY) for w in ws), 1), ob.visible_get()]
views = []
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            rv = area.spaces.active.region_3d
            views.append({'screen': screen.name, 'loc': list(rv.view_location), 'dist': rv.view_distance,
                          'persp': rv.view_perspective, 'lens': area.spaces.active.lens})
json.dump({'levels': levels, 'objects': objs, 'views': views, 'unit': bpy.context.scene.unit_settings.system},
          open(ROOT + '/recovery_review/interior_levels.json', 'w'), indent=1)
