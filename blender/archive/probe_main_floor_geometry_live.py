"""Ray-cast probe of main floor envelope: floor/ceiling heights, outer wall, ducts, stair landings."""
import bpy, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = '/media/rhy/data/OpenAirShipsBlender'
CX, CY = 0.923723, 0.925320
dg = bpy.context.evaluated_depsgraph_get()
names = ['Airship - Complete Exterior', 'Central Staircase - Main Spiral', 'Central Staircase - Curved Segment A',
         'Central Staircase - Curved Segment B'] + [o.name for o in bpy.data.objects if 'Glass Window' in o.name]
trees = {}
for n in names:
    ob = bpy.data.objects[n]
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    verts = [ob.matrix_world @ v.co for v in me.vertices]
    trees[n] = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
hull = trees['Airship - Complete Exterior']

def cast(origin, direction, dist=80, which=None):
    best = None
    for n, t in trees.items():
        if which and n not in which:
            continue
        hit = t.ray_cast(Vector(origin), Vector(direction).normalized(), dist)
        if hit[0] is not None and (best is None or hit[3] < best[1]):
            best = (n, hit[3], tuple(round(c, 3) for c in hit[0]))
    return best

out = {'floor': {}, 'ceiling': {}, 'outer_wall': {}, 'core_wall': {}}
for ang in range(0, 360, 15):
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a), 0))
    for r in (10, 14, 20, 26, 29):
        p = Vector((CX, CY, -10.8)) + d * r
        f = cast(p, (0, 0, -1), 5); c = cast(p, (0, 0, 1), 5)
        out['floor'][f'{ang}@{r}'] = f and f[2][2]
        out['ceiling'][f'{ang}@{r}'] = c and c[2][2]
    for z in (-12.0, -11.0, -9.6):
        o = Vector((CX, CY, z)) + d * 12
        w = cast(o, d, 40)
        out['outer_wall'][f'{ang}@{z}'] = w and (w[0][:22], round((Vector(w[2][:2]) - Vector((CX, CY))).length, 2))
        cw = cast(o, -d, 12)
        out['core_wall'][f'{ang}@{z}'] = cw and (cw[0][:22], round((Vector(cw[2][:2]) - Vector((CX, CY))).length, 2))
# Stair extents per segment: min/max z with angle
for n in names[1:4]:
    ob = bpy.data.objects[n]; ev = ob.evaluated_get(dg); me = ev.to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    band = [p for p in pts if -12.6 < p.z < -8.9]
    if band:
        lo = min(band, key=lambda p: p.z); hi = max(band, key=lambda p: p.z)
        angs = sorted({round(math.degrees(math.atan2(p.y - CY, p.x - CX)) / 5) * 5 for p in band})
        out[n] = {'low': [round(math.degrees(math.atan2(lo.y - CY, lo.x - CX)), 1), round(lo.z, 2)],
                  'high': [round(math.degrees(math.atan2(hi.y - CY, hi.x - CX)), 1), round(hi.z, 2)],
                  'angles_present_5deg': angs}
json.dump(out, open(ROOT + '/recovery_review/main_floor/geometry_probe.json', 'w'), indent=1)
