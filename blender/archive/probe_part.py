import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
for o in bpy.data.objects:
    if o.type!='MESH' or o.parent: continue
    n=o.name
    if not any(k in n for k in ('Pipe Partition','Pier','Duct','Bulkhead','Pipe Wall')): continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in bb]
    bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in bb]
    zs=[p.z for p in bb]
    print("%-34s r %6.2f..%6.2f  z %7.2f..%7.2f  bearings %s  faces=%d"%(
        n, min(rs),max(rs), min(zs),max(zs),
        " ".join("%.1f"%b for b in sorted(set(round(x,1) for x in bs))[:4]), len(o.data.polygons)))
