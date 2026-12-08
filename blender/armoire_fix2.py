import bpy, bmesh, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
arm=bpy.data.objects['Library - Armoire']; con=bpy.data.objects['Lower Deck - Library Armoire Contents']
A=[m.matrix_world@v.co for m in G.hier(arm) if m.type=='MESH' for v in m.data.vertices]
az0=min(p.z for p in A); az1=max(p.z for p in A); mid=az0+(az1-az0)*0.55
mw=con.matrix_world; bm=bmesh.new(); bm.from_mesh(con.data); seen=set(); dead=[]; kept=0
for f0 in bm.faces:
    if f0.index in seen: continue
    st=[f0]; seen.add(f0.index); fs=[]
    while st:
        f=st.pop(); fs.append(f)
        for e in f.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g)
    zs=[(mw@v.co).z for f in fs for v in f.verts]
    if min(zs)>mid or max(zs)<az0+0.15: dead+=fs
    else: kept+=1
bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(con.data); bm.free(); con.data.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('ARMOIRE2 removed faces',len(dead),'kept parts',kept)
