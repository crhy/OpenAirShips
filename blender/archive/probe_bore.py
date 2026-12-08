import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get()
print("=== object z extents near the axis ===")
for o in bpy.data.objects:
    if o.parent or o.type!='MESH': continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    xs=[p.x for p in bb]; ys=[p.y for p in bb]; zs=[p.z for p in bb]
    cx=(min(xs)+max(xs))/2; cy=(min(ys)+max(ys))/2
    if math.hypot(cx-CX,cy-CY)<6.0 and min(zs)<-14.0:
        print("  %-46s z %8.2f..%8.2f  r<=%.1f"%(o.name,min(zs),max(zs),
              max(math.hypot(p.x-CX,p.y-CY) for p in bb)))
print("=== bore radius by height (radial raycast outward from axis) ===")
for z in (-40,-35,-32,-30,-28,-26,-24,-22,-20,-18,-16,-14):
    hits=[]
    for b in (0,90,180,270):
        a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
        hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,Vector((CX,CY,z)),d,distance=30.0)
        hits.append("%.2f/%s"%(math.hypot(loc.x-CX,loc.y-CY), ob.name[:22]) if hit else "-")
    print("  z=%7.1f  %s"%(z, "  ".join(hits)))
print("=== axis vertical scan (downward from z=-14) ===")
z=-14.0
while z>-48:
    hit,loc,n,i,ob,mw=bpy.context.scene.ray_cast(dg,Vector((CX,CY,z)),Vector((0,0,-1)),distance=48+z)
    if not hit: break
    print("   %8.3f  %s"%(loc.z, ob.name)); z=loc.z-0.02
