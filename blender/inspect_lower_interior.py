import bpy,json,math
from collections import defaultdict
o=bpy.data.objects['Airship - Complete Exterior']
vs=[o.matrix_world@v.co for v in o.data.vertices]
levels=defaultdict(lambda:[0,0,1e9,0])
cx,cy=.923723,.925320
for p in o.data.polygons:
    pts=[vs[i] for i in p.vertices]
    z=sum(v.z for v in pts)/len(pts)
    if -16<z<-11 and max(v.z for v in pts)-min(v.z for v in pts)<.0001:
        a=levels[round(z,4)]; a[0]+=1;a[1]+=p.area*6.25
        rs=[math.hypot(v.x-cx,v.y-cy) for v in pts]
        a[2]=min(a[2],min(rs));a[3]=max(a[3],max(rs))
keep={i:tuple(v) for i,v in enumerate(vs) if -15.6<v.z<-12.1}
faces=[list(p.vertices) for p in o.data.polygons if all(i in keep for i in p.vertices)]
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/lower_interior.json','w') as f:json.dump({'levels':dict(sorted(levels.items(),key=lambda kv:-kv[1][1])),'vertices':keep,'faces':faces},f)
