import bpy, json, math
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
me=h.data
mats=[m.name if m else None for m in me.materials]

# angular occupancy of everything beyond r=38 between z=-4 and z=+3
occ=defaultdict(lambda:[0,0.0,1e9,0.0,1e9,-1e9,set()])
for p in me.polygons:
    pts=[mw@me.vertices[i].co for i in p.vertices]
    c=sum(pts,pts[0].__class__((0,0,0)))/len(pts)
    r=math.hypot(c.x-CX,c.y-CY)
    if r<38.0 or not (-5.0<c.z<4.0): continue
    b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
    k=int(b//2)*2
    e=occ[k]
    e[0]+=1; e[1]+=p.area*6.25
    e[2]=min(e[2],r); e[3]=max(e[3],r)
    e[4]=min(e[4],c.z); e[5]=max(e[5],c.z)
    if p.material_index<len(mats): e[6].add(mats[p.material_index])

OUT={'bins_2deg':{str(k):{'faces':v[0],'area_m2':round(v[1],1),
      'r':[round(v[2],2),round(v[3],2)],'z':[round(v[4],2),round(v[5],2)],
      'mats':sorted(x for x in v[6] if x)} for k,v in sorted(occ.items())}}
OUT['total_faces_beyond_r38']=sum(v[0] for v in occ.values())
OUT['bins_occupied']=len(occ)

# is the ring continuous or eight discrete ducts?
present=sorted(occ.keys())
gaps=[]
for i,k in enumerate(present):
    nxt=present[(i+1)%len(present)]
    d=(nxt-k)%360
    if d>2: gaps.append((k,nxt,d))
OUT['angular_gaps']=gaps
OUT['material_list']=mats
with open(ROOT+'recovery_review/equator_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('EQ OK')
