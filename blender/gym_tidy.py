import bpy, bmesh, math
from mathutils import Vector
CX,CY=0.923723,0.925320; MF=-12.209
g=bpy.data.objects['Gym - Build']; mw=g.matrix_world; inv=mw.inverted(); mats=[s.material.name for s in g.material_slots]
bm=bmesh.new(); bm.from_mesh(g.data); seen=set(); dead=[]; lift=set()
for f0 in bm.faces:
    if f0.index in seen: continue
    q=[f0]; seen.add(f0.index); fs=[]
    while q:
        f=q.pop(); fs.append(f)
        for e in f.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); q.append(h)
    vs=[mw@v.co for f in fs for v in f.verts]; c=sum(vs,Vector())/len(vs)
    a=math.degrees(math.atan2(c.y-CY,c.x-CX))%360; r=math.hypot(c.x-CX,c.y-CY); z0=min(v.z for v in vs)-MF; z1=max(v.z for v in vs)-MF
    sz=[max(v[i] for v in vs)-min(v[i] for v in vs) for i in range(3)]; m=mats[fs[0].material_index]
    if abs(r-27.45)<0.9 and 0.9<z0<1.2 and (a<59.9 or a>75.1): dead+=fs                    # lane floats / anchors outside the pool
    if abs(r-27.45)<0.9 and m=='Gym - Steel' and (abs(a-55.4)<0.5 or abs(a-79.6)<0.5): dead+=fs
    if abs(a-67.5)<0.3 and abs(r-22.6)<0.3:
        if m=='Gym - Bag Leather' or (m=='Gym - Matte Black' and z1<1.8): lift.update(v for f in fs for v in f.verts)
        if m=='Gym - Steel' and sz[2]>1.0:
            for f in fs:
                for v in f.verts:
                    if (mw@v.co).z-MF<2.0: lift.add(v)
for v in lift: w=mw@v.co; w.z+=0.30; v.co=inv@w
bmesh.ops.delete(bm,geom=list(set(dead)),context='FACES'); bm.to_mesh(g.data); bm.free(); g.data.update()
bpy.ops.wm.save_as_mainfile(filepath='/media/rhy/data/OpenAirShipsBlender/AirShip - Structural Complete.blend')
print('GYMTIDY removed faces',len(set(dead)),'lifted verts',len(lift))
