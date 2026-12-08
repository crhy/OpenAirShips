import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get()
def march(bear, z, r0=6.0, r1=32.0):
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0))
    out=[]; r=r0
    while r<r1:
        origin=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        hit,loc,nrm,idx,obj,mw = bpy.context.scene.ray_cast(dg, origin, d, distance=r1-r)
        if not hit: break
        rr=math.hypot(loc.x-CX, loc.y-CY)
        out.append((round(rr,2), obj.name))
        r=rr+0.02
    return out
for z,lbl in ((-15.3734+1.55,'LD+1.55'), (-15.3734+0.60,'LD+0.60')):
    for b in (112.5, 119.0, 127.0, 135.0, 143.0):
        print(lbl, "bear %5.1f"%b, march(b,z)[:10])
