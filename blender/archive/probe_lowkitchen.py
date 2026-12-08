import bpy, bmesh, math
from mathutils import Vector
CX,CY=0.923723,0.925320; LD=-15.3734
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
for n in ('Lower Kitchen - Counter Run','Lower Kitchen - Bar'):
    o=bpy.data.objects[n]; mw=o.matrix_world; mats=[s.material.name for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); q.append(g)
        vs=[mw@v.co for f in fs for v in f.verts]
        print('LK %-12s %-24s r %.2f..%.2f a %.1f..%.1f z %.2f..%.2f'%(n[-11:],mats[fs[0].material_index][:24],min(map(rr,vs)),max(map(rr,vs)),min(map(ang,vs)),max(map(ang,vs)),min(v.z for v in vs),max(v.z for v in vs)))
for a in (150,157.5,165):
    for z in (LD+0.05,LD+0.9):
        o=Vector((CX+22*math.cos(math.radians(a)),CY+22*math.sin(math.radians(a)),z)); d=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0))
        s=o
        for _ in range(6):
            h,l,n,i,ob,_=scn.ray_cast(dg,s,d,distance=8)
            if not h: break
            if 'Kitchen' in ob.name: s=l+d*0.003; continue
            print('LK glass/wall at a',a,'z',round(z-LD,2),'r',round(rr(l),2),ob.name[:24]); break
