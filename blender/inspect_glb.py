import bpy, sys, json, struct
from mathutils import Vector
f=sys.argv[sys.argv.index('--')+1]
b=open(f,'rb'); b.read(12); l,_=struct.unpack('<I4s',b.read(8)); j=json.loads(b.read(l)); print('GLB asset',json.dumps(j.get('asset',{}).get('extras',{})))
bpy.ops.import_scene.gltf(filepath=f)
bpy.context.view_layer.update()
def sub(o):
    st=[o]; P=[]; F=0
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH': P+=[c.matrix_world@Vector(x) for x in c.bound_box]; F+=len(c.data.polygons)
    return P,F
roots=[o for o in bpy.context.scene.objects if o.parent is None]
def walk(o,d):
    P,F=sub(o)
    if P and d<=3:
        lo=[min(p[i] for p in P) for i in range(3)]; hi=[max(p[i] for p in P) for i in range(3)]
        print('GLB','  '*d+o.name[:50],[round(hi[i]-lo[i],3) for i in range(3)],'c',[round((hi[i]+lo[i])/2,2) for i in range(3)],'faces',F)
    if d<3 and len(o.children)<30:
        for c in o.children: walk(c,d+1)
for r in roots: walk(r,0)
