import bpy, math, json
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
BORE=7.963
OUT={'intrusions':[]}
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices: continue
    m=o.matrix_world
    zb=defaultdict(lambda:[0,1e9,0.0,1e9,-1e9])
    for v in o.data.vertices:
        p=m@v.co
        r=math.hypot(p.x-CX,p.y-CY)
        if r>=BORE-0.002: continue
        e=zb[round(p.z,1)]
        e[0]+=1; e[1]=min(e[1],r); e[2]=max(e[2],r)
        e[3]=min(e[3],p.z); e[4]=max(e[4],p.z)
    if not zb: continue
    bands=[]
    for z,e in sorted(zb.items()):
        if e[0]<4: continue
        bands.append({'z':z,'verts':e[0],'r':[round(e[1],3),round(e[2],3)],
                      'z_exact':[round(e[3],3),round(e[4],3)]})
    if bands:
        OUT['intrusions'].append({'object':o.name,'bands':bands[:40],'band_count':len(bands)})
with open(ROOT+'recovery_review/bore_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('BORE OK')
