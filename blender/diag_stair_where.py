import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get()
a=bpy.data.objects['Central Staircase - Main Spiral']
b=bpy.data.objects['Central Staircase 02 - Main Spiral']
ta=BVHTree.FromObject(a,dg); tb=BVHTree.FromObject(b,dg)
pairs=ta.overlap(tb)
ma=a.evaluated_get(dg).to_mesh(); mb=b.evaluated_get(dg).to_mesh()
def centre(me, obj, idx):
    p=me.polygons[idx]
    return obj.matrix_world @ p.center
zs=[]; rs=[]; samples=[]
for ia,ib in pairs[:4000]:
    ca=centre(ma,a,ia)
    zs.append(ca.z); rs.append(math.hypot(ca.x-CX,ca.y-CY))
    if len(samples)<12:
        samples.append({'z':round(ca.z,2),'r':round(math.hypot(ca.x-CX,ca.y-CY),2),
                        'deg':round(math.degrees(math.atan2(ca.y-CY,ca.x-CX))%360,1)})
import collections
zh=collections.Counter(round(z) for z in zs)
OUT={'pair_count':len(pairs),
     'z_histogram':dict(sorted(zh.items())),
     'r_range':[round(min(rs),2),round(max(rs),2)] if rs else None,
     'samples':samples}
a.evaluated_get(dg).to_mesh_clear(); b.evaluated_get(dg).to_mesh_clear()
with open(ROOT+'recovery_review/stair_where.json','w') as f: json.dump(OUT,f,indent=1)
print('WHERE OK', len(pairs))
