import bpy, json, math
from mathutils import Vector
CX,CY=0.923723,0.925320
out=[]
for o in bpy.data.objects:
    if o.parent is not None or o.type not in ('MESH','EMPTY') or not o.users_collection: continue
    cs=[c.name for c in o.users_collection]
    if any(c.startswith(('_Asset','PH Template','90 - Env')) for c in cs): continue
    P=[]; st=[o]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH': P+=[c.matrix_world@Vector(b) for b in c.bound_box]
    if not P: continue
    lo=[min(p[i] for p in P) for i in range(3)]; hi=[max(p[i] for p in P) for i in range(3)]
    cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
    deck='S' if lo[2]>15 else ('M' if lo[2]>-12.4 else ('L' if lo[2]>-16 else '?'))
    out.append([o.name,cs[0],deck,round(math.degrees(math.atan2(cy-CY,cx-CX))%360,1),round(math.hypot(cx-CX,cy-CY),2),
                [round(hi[i]-lo[i],2) for i in range(3)],round(lo[2],3),o.get('polyhaven_asset')])
json.dump(out,open('/media/rhy/data/OpenAirShipsBlender/recovery_review/inv_all.json','w'))
print('INVALL',len(out))
