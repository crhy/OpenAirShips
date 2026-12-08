import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
LD=-15.3934+0.020; MF=-12.209
dg=bpy.context.evaluated_depsgraph_get()
def march(bear,z,r0=9.0,r1=32.0):
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0)); out=[]; r=r0
    while r<r1:
        o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
        hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,d,distance=r1-r)
        if not hit: break
        rr=math.hypot(loc.x-CX,loc.y-CY)
        out.append((round(rr,2), ob.name[:34], round(abs(n.z),2)))
        r=rr+0.02
    return out
for lbl,base,ceil in (('LOWER',LD,-12.33),('MAIN',MF,-9.20)):
    print("#### %s deck, pier 359.87"%lbl)
    z=base+0.4
    while z<ceil-0.05:
        print("  z=%+7.2f (%.2f above floor): %s"%(z, z-base, march(359.87,z)))
        z+=0.40
