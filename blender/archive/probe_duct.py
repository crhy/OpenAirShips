import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
LD=-15.3934+0.020
dg=bpy.context.evaluated_depsgraph_get()
def march(bear, z, r0=13.9, r1=30.0):
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0))
    out=[]; r=r0
    while r<r1:
        o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        hit,loc,nrm,idx,obj,mw = bpy.context.scene.ray_cast(dg,o,d,distance=r1-r)
        if not hit: break
        rr=math.hypot(loc.x-CX,loc.y-CY)
        if obj.name.startswith('Airship - Complete'): out.append(round(rr,2))
        r=rr+0.02
    return out
for z in (LD+0.60, LD+1.06, LD+1.90):
    print("### z=LD+%.2f"%(z-LD))
    for b in range(120,152,2):
        print("   bear %3d -> %s"%(b, march(b,z)))
