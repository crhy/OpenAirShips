"""Walk-path clearance on both helices: a 0.36 m-radius, 1.9 m-tall body swept along the tread
centreline (r 8.8). Reports every object/material that intrudes."""
import bpy, math, collections, json
from mathutils import Vector
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def is_stair(o): return 'Central Staircase' in o.name
hits=collections.defaultdict(list)
for r in (8.55,8.8,9.05):
    for k in range(0,720):
        a=k*0.5; z=18.6
        while z>-12.3:
            h,loc,nor,idx,ob,_=sc.ray_cast(dg,P(a,r,z),Vector((0,0,-1)))
            if not h: break
            if nor.z>0.7 and is_stair(ob) and loc.z>-12.25:
                for hz in (0.25,0.6,1.0,1.4,1.85):
                    o=loc+Vector((0,0,hz))
                    for d in range(12):
                        t=math.radians(d*30); v=Vector((math.cos(t),math.sin(t),0))
                        h2,l2,n2,i2,o2,_=sc.ray_cast(dg,o,v,distance=0.30)
                        if h2:
                            mi=o2.data.polygons[i2].material_index if o2.type=='MESH' and i2<len(o2.data.polygons) else -1
                            mat=o2.material_slots[mi].material.name if 0<=mi<len(o2.material_slots) and o2.material_slots[mi].material else ''
                            if is_stair(o2) and hz<=0.25 and abs(n2.z)<0.3: continue   # next riser
                            hits[(o2.name,mat)].append((a,round(loc.z,2),hz))
                            break
            z=loc.z-0.01
out={}
for (n,m),v in sorted(hits.items(),key=lambda x:-len(x[1])):
    out['%s | %s'%(n,m)]=(len(v),min(p[1] for p in v),max(p[1] for p in v),sorted({round(p[0]) for p in v})[:12],sorted({p[2] for p in v}))
print('WALK',json.dumps(out))
