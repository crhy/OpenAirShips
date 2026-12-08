import bpy
from mathutils import Vector
for pre in ('Bar - Persian Runner','Lower Bar - Persian Runner'):
    ps=sorted([o for o in bpy.data.objects if o.name.startswith(pre)],key=lambda o:o.name); ends=[]
    for o in ps:
        top=[p for p in o.data.polygons if p.material_index==0 and p.normal.z>0.9]
        A=sum(p.area for p in top); cs=[o.matrix_world@p.center for p in top]
        ends.append((cs[0],cs[-1])); print('RQ',o.name,'len~',round(A/0.896,2),'faces',len(top))
    for i in range(len(ends)-1):
        print('RQ gap',i,round(min((a-b).length for a in ends[i] for b in ends[i+1]),2))
