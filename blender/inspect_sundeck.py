import bpy,json,collections,math
o=bpy.data.objects['Airship - Complete Exterior'];vs=[o.matrix_world@v.co for v in o.data.vertices]
levels=collections.defaultdict(lambda:[0,0,1e9,0])
for p in o.data.polygons:
 pts=[vs[i] for i in p.vertices]
 if min(v.z for v in pts)<17:continue
 if max(v.z for v in pts)-min(v.z for v in pts)>.0001:continue
 z=sum(v.z for v in pts)/len(pts);a=levels[round(z,5)]
 a[0]+=1;a[1]+=p.area*6.25
 rs=[math.hypot(v.x-.923723,v.y-.92532) for v in pts]
 a[2]=min(a[2],min(rs));a[3]=max(a[3],max(rs))
with open('/media/rhy/data/OpenAirShipsBlender/recovery_review/sundeck_levels.json','w') as f:json.dump(dict(sorted(levels.items(),key=lambda kv:-kv[1][1])),f,indent=2)
