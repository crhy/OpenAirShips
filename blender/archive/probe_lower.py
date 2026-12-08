import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
CX,CY=0.923723,0.925320
print("=== COLLECTIONS ===")
for c in bpy.data.collections:
    print("  ", c.name, len(c.objects))
hull=bpy.data.objects.get('Airship - Complete Exterior')
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def face_r(b,z):
    a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
    hit=bvh.ray_cast(Vector((CX,CY,z))+d*12.0,d,24.0)
    return None if hit[0] is None else 12.0+hit[3]
for z in (-15.3734+0.60, -12.209+0.60):
    print("=== z=%.3f ==="%z)
    for pier in (0,45,90,135,180,225,270,315):
        rs=[face_r(pier+o, z) for o in (-8,-4,0,4,8)]
        print("  pier %3d: "%pier, ["%.2f"%r if r else "None" for r in rs])
