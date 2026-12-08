import bpy, math, json
from mathutils import Vector
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
miss=[]
for a4 in range(0,1440):
    a=a4/4.0
    for ri in range(40,132):
        r=ri*0.2
        o=Vector((CX+r*math.cos(math.radians(a)),CY+r*math.sin(math.radians(a)),-12.9))
        h,l,n,i,ob,_=scn.ray_cast(dg,o,Vector((0,0,1)),distance=1.0)
        if h and ob.name=='Main Floor - Marble Deck' and abs(l.z+12.229)<0.01: miss.append((a,round(r,2)))
json.dump(miss,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/plate_holes.json','w'))
import collections
c=collections.Counter(int(a//10)*10 for a,r in miss)
print('PH cells',len(miss)); print('PH by 10deg',sorted(c.items()))
rs=[r for a,r in miss]; print('PH r range',min(rs) if rs else None,max(rs) if rs else None)
