import bpy, bmesh, math
from mathutils import Vector
CX,CY=0.923723,0.925320
o=bpy.data.objects['Lower Deck - Bathroom Forward Fittings']; mw=o.matrix_world
mats=[s.material.name if s.material else '' for s in o.material_slots]
bm=bmesh.new(); bm.from_mesh(o.data); seen=set()
for f0 in bm.faces:
    if f0.index in seen: continue
    st=[f0]; seen.add(f0.index); fs=[]
    while st:
        f=st.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    vs=[mw@v.co for f in fs for v in f.verts]
    lo=[min(p[i] for p in vs) for i in range(3)]; hi=[max(p[i] for p in vs) for i in range(3)]
    c=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2)); r=math.hypot(c.x-CX,c.y-CY)
    if r>16.5: continue
    mc={}
    for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
    print('BPT a%5.1f r%5.2f'%(math.degrees(math.atan2(c.y-CY,c.x-CX))%360,r),[round(hi[i]-lo[i],2) for i in range(3)],'z0',round(lo[2],3),max(mc,key=mc.get)[:26],len(fs))
