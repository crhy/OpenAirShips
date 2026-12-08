import bpy, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
OUT={}
p=bpy.data.objects.get('Lower Deck - Pipe Partition 01')
if p: OUT['partition_mats']=[m.name if m else None for m in p.data.materials]
h=bpy.data.objects['Airship - Complete Exterior']
mats=[m.name if m else '' for m in h.data.materials]
from collections import Counter
cnt=Counter()
for pol in h.data.polygons:
    c=h.matrix_world@pol.center
    r=math.hypot(c.x-CX,c.y-CY)
    if -15.4<c.z<-12.3 and 13.5<r<22.0:
        cnt[mats[pol.material_index]]+=1
OUT['hull_duct_face_materials']=dict(cnt)
with open(ROOT+'recovery_review/pipes.json','w') as f: json.dump(OUT,f,indent=1)
print('PIPES OK')
