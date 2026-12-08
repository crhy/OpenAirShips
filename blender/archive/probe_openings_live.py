import bpy, bmesh, math, json
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
me=h.data

# collect horizontal faces in the stair annulus, bucketed by exact z
lev=defaultdict(lambda: defaultdict(lambda:[1e9,-1e9]))
n3=mw.to_3x3()
for p in me.polygons:
    nz=(n3@p.normal).normalized().z
    if abs(nz)<0.90: continue
    c=mw@p.center
    r=math.hypot(c.x-CX,c.y-CY)
    if not (8.10<r<9.50): continue
    b=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
    key=round(c.z,3)
    e=lev[key][round(b*2)/2]
    e[0]=min(e[0],r); e[1]=max(e[1],r)

big={z:d for z,d in lev.items() if len(d)>40}
OUT={'levels':{}}
for z,d in sorted(big.items()):
    present=sorted(d.keys())
    # find gaps in bearing coverage -> the openings
    gaps=[]
    for i,b in enumerate(present):
        nxt=present[(i+1)%len(present)]
        span=(nxt-b)%360
        if span>1.5:
            gaps.append({'from':round((b+0.5)%360,2),'to':round(nxt,2),'width_deg':round(span-0.5,2)})
    rr=[v for e in d.values() for v in e]
    OUT['levels'][str(z)]={'bearing_bins':len(present),
        'r':[round(min(rr),2),round(max(rr),2)],'openings':gaps}
OUT['level_count']=len(big)
with open(ROOT+'recovery_review/openings_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('OPENINGS OK')
