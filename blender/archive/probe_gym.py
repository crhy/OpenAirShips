import bpy, bmesh, math
from mathutils import Vector
CX,CY=0.923723,0.925320; MF=-12.209
g=bpy.data.objects['Gym - Build']; mw=g.matrix_world; mats=[s.material.name for s in g.material_slots]
bm=bmesh.new(); bm.from_mesh(g.data); seen=set()
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); q.append(h)
    vs=[mw@v.co for f in fs for v in f.verts]; c=sum(vs,Vector())/len(vs)
    a=math.degrees(math.atan2(c.y-CY,c.x-CX))%360; r=math.hypot(c.x-CX,c.y-CY)
    print('GY %-20s a %5.1f r %5.2f z %.2f..%.2f size %s'%(mats[fs[0].material_index][:20],a,r,min(v.z for v in vs)-MF,max(v.z for v in vs)-MF,[round(max(v[i] for v in vs)-min(v[i] for v in vs),2) for i in range(3)]))
