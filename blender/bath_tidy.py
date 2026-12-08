"""Bathrooms: remove the towel stacks + brass posts (one floated off the moved vanity, one
overlapped a basin) and the old primitive cistern left above the new toilet."""
import bpy, bmesh, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; LD=-15.3734
def drop(obj,pred):
    o=bpy.data.objects[obj]; mw=o.matrix_world; mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); dead=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[mw@v.co for f in fs for v in f.verts]
        size=[max(p[i] for p in vs)-min(p[i] for p in vs) for i in range(3)]; z0=min(p.z for p in vs)
        c=sum(vs,Vector())/len(vs); r=math.hypot(c.x-CX,c.y-CY)
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        if pred(max(mc,key=mc.get),size,z0,r): dead+=fs
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update(); return len(dead)
n=0
for lab in ('Forward','Aft'):
    n+=drop('Lower Deck - Bathroom %s Fittings'%lab, lambda m,s,z0,r:
        (m=='LD - Towel') or (m=='LD - Aged Brass' and s[2]>0.5 and max(s[0],s[1])<0.1) or
        (m=='LD - Sanitary White' and z0>LD+0.3 and r<14.2 and 0.3<s[2]<0.5 and max(s[0],s[1])<0.45))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('TIDY OK faces',n)
