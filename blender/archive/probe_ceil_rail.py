import bpy, math, collections
from mathutils import Vector
CX,CY=0.923723,0.925320
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
cnt=collections.Counter()
for a in range(0,360,15):
    for r in (10,12,15,18,21,24):
        for z0 in (-13.5,-10.5):
            o=Vector((CX+r*math.cos(math.radians(a)),CY+r*math.sin(math.radians(a)),z0))
            h,l,n,i,ob,_=scn.ray_cast(dg,o,Vector((0,0,1)),distance=4)
            if h:
                me=ob.evaluated_get(dg).data; p=me.polygons[i]
                m=ob.material_slots[p.material_index].material.name if ob.material_slots else None
                cnt[('L' if z0<-12 else 'M',ob.name[:30],m[:30] if m else None,round(l.z,2))]+=1
for k,v in cnt.most_common(14): print('CR ceil',k,v)
for o in bpy.data.objects:
    if o.type!='MESH': continue
    n=o.name.lower()
    if any(k in n for k in ('rail','balustr','banister','guard','handrail','landing','stairwell')):
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]
        print('CR rail %-52s z %.2f..%.2f r %.2f..%.2f'%(o.name[:52],min(p.z for p in bb),max(p.z for p in bb),min(map(rr,bb)),max(map(rr,bb))))
