import bpy, json
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); out={}
for o in bpy.data.objects:
    if 'met_object_id' not in o.keys(): continue
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    c=sum(vs,Vector())/len(vs); hits=[]; p=Vector((c.x,c.y,c.z+0.3))
    for _ in range(8):
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(dg,p,Vector((0,0,-1)),distance=0.6)
        if not h: break
        hits.append((ob.name,round(l.z,4))); p=l-Vector((0,0,0.0003))
    out[o.name]=hits
for k,v in out.items(): print('PR',k,v)
