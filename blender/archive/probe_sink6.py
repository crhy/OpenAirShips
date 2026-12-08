import bpy, sys, bmesh
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
for n in ('Sink6','Faucet 2/2','Sink4','Faucet3/2'):
    o=bpy.data.objects.get(n)
    subs=[o]+list(o.children_recursive)
    for s in subs:
        if s.type!='MESH': continue
        me=s.data; mats=[m.name if m else '-' for m in me.materials]
        bm=bmesh.new(); bm.from_mesh(me)
        by={}
        for f in bm.faces:
            vs=[s.matrix_world@v.co for v in f.verts]
            k=mats[f.material_index] if mats else '-'
            b=by.setdefault(k,[1e9,-1e9,1e9,-1e9,1e9,-1e9,0])
            for v in vs:
                b[0]=min(b[0],v.x);b[1]=max(b[1],v.x);b[2]=min(b[2],v.y);b[3]=max(b[3],v.y);b[4]=min(b[4],v.z);b[5]=max(b[5],v.z)
            b[6]+=1
        for k,b in by.items(): print('S6',n,'|',s.name[:30],'|',k[:30],'size',[round(b[1]-b[0],3),round(b[3]-b[2],3),round(b[5]-b[4],3)],'z',[round(b[4],3),round(b[5],3)],'faces',b[6])
