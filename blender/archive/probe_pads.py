import bpy, math
from mathutils import Vector
CX,CY=0.923723,0.925320
for n in ('Arrival','Dining','Media Lounge','Studio - Room','Bar Lounge','Lower Deck - Lounge Joinery','Lower Deck - Lounge Floor'):
    o=bpy.data.objects.get(n)
    if not o: print('PD none',n); continue
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    zs=sorted(set(round(v.z,4) for v in vs))
    mats=[s.material.name if s.material else None for s in o.material_slots]
    # which material sits on which z
    by={}
    for p in o.data.polygons:
        z=round(sum((o.matrix_world@o.data.vertices[i].co).z for i in p.vertices)/len(p.vertices),3)
        m=mats[p.material_index] if mats else None
        by.setdefault(m,set()).add(z)
    print('PD',n,len(vs),'z',zs[:12],'mats',{k:sorted(v)[:6] for k,v in by.items()},'cols',[c.name for c in o.users_collection],'parent',o.parent.name if o.parent else None)
