import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
LD=-15.3934+0.020
dg=bpy.context.evaluated_depsgraph_get()
def face_bearing(r, z, b_start=105.0, b_end=135.0, step=0.25):
    """First hull surface met sweeping bearing upward at radius r."""
    b=b_start
    while b<=b_end:
        a=math.radians(b)
        p=Vector((CX+r*math.cos(a), CY+r*math.sin(a), z))
        # short radial-independent probe: ray straight down 0 -> use point-inside test instead
        # cast a tiny ray tangentially
        t=Vector((-math.sin(a), math.cos(a), 0.0))
        hit,loc,nrm,idx,obj,mw=bpy.context.scene.ray_cast(dg,p,t,distance=step*r*math.pi/180.0*1.4)
        if hit and obj.name.startswith('Airship - Complete'):
            return round(b,2)
        b+=step
    return None
for z in (LD+0.30, LD+1.06, LD+1.98):
    print("### z=LD+%.2f"%(z-LD))
    row=[]
    for r in [14.5,15.5,16.5,17.5,18.5,19.5,20.5,21.5,22.5,23.5,24.5,25.5]:
        row.append((r, face_bearing(r,z)))
    print("   ", row)
