import bpy, json, math
from collections import Counter, defaultdict
ROOT = '/media/rhy/data/OpenAirShipsBlender'
hull = bpy.data.objects['Airship - Complete Exterior']
me = hull.data
CX, CY = 0.923723, 0.925320
out = {'material_slots': [(s.name, s.link) for s in hull.material_slots],
       'mesh_materials': [m.name if m else None for m in me.materials],
       'modifiers': [(m.name, m.type, m.show_viewport, m.show_render) for m in hull.modifiers],
       'matrix_world': [list(r) for r in hull.matrix_world],
       'faces': len(me.polygons), 'index_counts': Counter(p.material_index for p in me.polygons)}
nm = hull.matrix_world.to_3x3().inverted().transposed()
# Profile of material-1 upper faces: per 1 m radius bin, z range and outward/upward normals, area
prof = defaultdict(lambda: {'n': 0, 'area': 0.0, 'zmin': 1e9, 'zmax': -1e9, 'up': 0, 'outward': 0})
for p in me.polygons:
    c = hull.matrix_world @ p.center
    if c.z < -6: continue
    r = math.hypot(c.x - CX, c.y - CY)
    if r < 14: continue
    n = (nm @ p.normal).normalized()
    radial = ((c.x - CX) * n.x + (c.y - CY) * n.y) / max(r, 1e-6)
    key = f"{int(r)}|{p.material_index}|z{int(math.floor(c.z / 2) * 2)}"
    b = prof[key]
    b['n'] += 1; b['area'] += p.area
    b['zmin'] = min(b['zmin'], c.z); b['zmax'] = max(b['zmax'], c.z)
    b['up'] += n.z > 0.035; b['outward'] += (radial * r + n.z * (c.z + 2.52)) > 0
out['profile'] = dict(sorted(prof.items(), key=lambda kv: (int(kv[0].split('|')[0]), kv[0])))
with open(ROOT + '/recovery_review/solar_assignment_inspection.json', 'w') as f:
    json.dump(out, f, indent=1)
