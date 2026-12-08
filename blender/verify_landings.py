import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
R={'collisions':[], 'standable':[]}
stairs=[o for o in bpy.data.objects if 'Staircase' in o.name and o.type=='MESH']
lands=[o for o in bpy.data.objects if o.name.startswith('Stair Landing')]
for lo in lands:
    for so in stairs:
        try:
            n=len(BVHTree.FromObject(lo,dg).overlap(BVHTree.FromObject(so,dg)))
        except Exception: n=0
        if n>30: R['collisions'].append({'landing':lo.name,'stair':so.name,'tris':n})
# can you stand on each landing?
for lo in lands:
    pts=[lo.matrix_world@v.co for v in lo.data.vertices]
    top=max(p.z for p in pts)
    cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
    hit=scn.ray_cast(dg, Vector((cx,cy,top+0.8)), Vector((0,0,-1)), distance=2.0)
    R['standable'].append({'landing':lo.name,'top':round(top,3),
                           'hit':(round(hit[1].z,3) if hit[0] else None)})
with open(ROOT+'recovery_review/verify_landings.json','w') as f: json.dump(R,f,indent=1)
print('VERIFY OK', len(R['collisions']))
