"""Headroom audit along the central stairs: for every tread (all z) cast up and report blockers < 2.05 m."""
import bpy, math, collections
from mathutils import Vector
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
block=collections.defaultdict(list); treads=0
for r in (8.35,8.8,9.25):
    for k in range(0,360*4):
        a=k*0.25
        z=18.5
        while z>-15.5:
            hit,loc,nor,idx,ob,_=sc.ray_cast(dg,P(a,r,z),Vector((0,0,-1)))
            if not hit: break
            if nor.z>0.7 and ('stair' in ob.name.lower() or 'tread' in ob.name.lower()) and loc.z>-12.3:
                treads+=1
                h2,l2,n2,i2,o2,_=sc.ray_cast(dg,loc+Vector((0,0,0.02)),Vector((0,0,1)),distance=2.05)
                if h2 and not ('stair' in o2.name.lower() and l2.z-loc.z>1.95):
                    block[o2.name].append((round(a,2),r,round(loc.z,2),round(l2.z-loc.z,2)))
            z=loc.z-0.01
print('TREAD SAMPLES',treads)
for n,v in sorted(block.items(),key=lambda x:-len(x[1])):
    zs=[p[2] for p in v]; print('BLOCK',n,len(v),'tread z %.2f..%.2f'%(min(zs),max(zs)),'angles %.1f..%.1f'%(min(p[0] for p in v),max(p[0] for p in v)),'min headroom',min(p[3] for p in v))
names=sorted({o.name for o in bpy.data.objects if 'stair' in o.name.lower()})
print('STAIROBJS',names[:40])
