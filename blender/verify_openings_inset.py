import bpy, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
R={}
for tag,b0,b1 in (('A',90.0,120.5),('B',270.0,300.0)):
    hits={}
    n=0
    for i in range(0,28):
        b=(b0+0.6)+((b1-0.6)-(b0+0.6))*i/27.0
        for r in (8.30,8.60,8.90,9.15):
            a=math.radians(b); n+=1
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), -11.60))
            ok,loc,nn,ii,ob,mm=scn.ray_cast(dg,o,Vector((0,0,-1)),distance=1.6)
            if ok: hits[ob.name]=hits.get(ob.name,0)+1
    R[tag]={'rays':n,'hits':hits}
R['clear']=all(all('Staircase' in k for k in v['hits']) for v in R.values() if isinstance(v,dict))
with open(ROOT+'recovery_review/openings_inset.json','w') as f: json.dump(R,f,indent=1)
print('INSET OK', R['clear'])
