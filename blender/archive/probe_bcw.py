import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320; LD=-15.3734
o=bpy.data.objects['Lower Deck - Library Bookcase West']
V=[o.matrix_world@v.co for v in o.data.vertices]; c=sum(V,Vector())/len(V); a=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
print('BCW centre a',round(a,2),'r',round(math.hypot(c.x-CX,c.y-CY),2),'loc',o.location[:],'parent',o.parent)
dg=bpy.context.evaluated_depsgraph_get()
for sgn in (-1,1):
    d=Vector((-math.sin(math.radians(a)),math.cos(math.radians(a)),0))*sgn
    ext=max(v.dot(d) for v in V); back=[v for v in V if v.dot(d)>ext-0.02]
    print('BCW dir',sgn,'backverts',len(back),'z range',round(min(v.z for v in back),2),round(max(v.z for v in back),2))
    for v in back[::max(1,len(back)//5)]:
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(dg,v+d*0.002,d,distance=4.0)
        print('BCW   ',round(v.z,2),h and ob.name, h and round((l-v).length,3))
