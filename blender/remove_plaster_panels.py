"""rhY: remove the grey 'warm lime plaster' feature panels on the lower-deck core walls
(and the walnut skirting strip that only ran under them). The white core wall is behind."""
import bpy, bmesh, math, json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; LD=-15.3734
R={}
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    if 'LD - Warm Lime Plaster' not in mats: continue
    mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); dead=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[mw@v.co for f in fs for v in f.verts]
        c=sum(vs,Vector())/len(vs); r=math.hypot(c.x-CX,c.y-CY); hz=max(v.z for v in vs)-min(v.z for v in vs)
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        m=max(mc,key=mc.get)
        if m=='LD - Warm Lime Plaster': dead+=fs
        elif m=='LD - Library Joinery (walnut)' and hz<0.16 and r<14.3 and min(v.z for v in vs)<LD+0.02: dead+=fs
    # plaster faces fused into bigger parts too
    dead+=[f for f in bm.faces if f.material_index<len(mats) and mats[f.material_index]=='LD - Warm Lime Plaster']
    dead=list(set(dead))
    bmesh.ops.delete(bm,geom=dead,context='FACES')
    left=len(bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
    R[o.name]=len(dead)
    if left==0: bpy.data.objects.remove(o,do_unlink=True)
# verify: rays at the old panel spots now meet the core wall
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); bad=[]
for bay in range(0,360,45):
    for da in (-10,-6,6,10):
        b=bay+22.5+da; a=math.radians(b); o=Vector((CX+17*math.cos(a),CY+17*math.sin(a),LD+1.5)); d=(Vector((CX,CY,LD+1.5))-o).normalized()
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,d,distance=6)
        r=math.hypot(l.x-CX,l.y-CY) if h else None
        if not h or r<13.0: bad.append((b,ob.name if h else None,r and round(r,2)))
json.dump(R,open(ROOT+'recovery_review/plaster_removed.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PLASTER OK',R); print('PLASTER HOLES',bad)
