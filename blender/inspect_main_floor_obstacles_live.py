"""Locate stair openings and duct penetrations on the main floor (read-only)."""
import bpy, json, math
from collections import defaultdict
from mathutils import Vector
CX, CY = 0.923723, 0.925320
FLOOR = -12.25
out = {}
# Stair geometry within 2.2 m above the main floor: angle/radius spans.
for name in ('Central Staircase - Main Spiral', 'Central Staircase - Curved Segment A', 'Central Staircase - Curved Segment B'):
    ob = bpy.data.objects[name]
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    angs, rads, zs = [], [], []
    for v in me.vertices:
        w = ob.matrix_world @ v.co
        if FLOOR - 3.2 < w.z < FLOOR + 3.0:
            angs.append(math.degrees(math.atan2(w.y - CY, w.x - CX))); rads.append(math.hypot(w.x - CX, w.y - CY)); zs.append(w.z)
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    if angs:
        out[name] = {'angle_min': min(angs), 'angle_max': max(angs), 'r': [min(rads), max(rads)], 'z': [min(zs), max(zs)], 'n': len(angs)}
# Duct cross-sections on the hull at eye height: cluster vertices by angle.
hull = bpy.data.objects['Airship - Complete Exterior']
mw = hull.matrix_world
bins = defaultdict(list)
for v in hull.data.vertices:
    w = mw @ v.co
    if abs(w.z - (FLOOR + 1.5)) < 0.15:
        r = math.hypot(w.x - CX, w.y - CY)
        if 9.0 < r < 29.0:
            bins[round(math.degrees(math.atan2(w.y - CY, w.x - CX)) / 5) * 5].append(r)
out['hull_verts_at_eye_height_by_angle'] = {k: [round(min(v), 1), round(max(v), 1), len(v)] for k, v in sorted(bins.items())}
# Core wall radius at eye height
core = [math.hypot((mw @ v.co).x - CX, (mw @ v.co).y - CY) for v in hull.data.vertices
        if abs((mw @ v.co).z - (FLOOR + 1.5)) < 0.3 and math.hypot((mw @ v.co).x - CX, (mw @ v.co).y - CY) < 9.0]
out['core_radius_range'] = [min(core), max(core)] if core else None
json.dump(out, open('/media/rhy/data/OpenAirShipsBlender/recovery_review/main_floor/obstacles.json', 'w'), indent=1)
