"""Centre each bathroom vanity (and its medicine cabinet) on the core-wall run it stands on,
with the door detected as an opening (rays at waist height). Rotates about the ship centre so
the vanity stays tight to the curved wall."""
import bpy, bmesh, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; LD=-15.3734
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
R={}
for bay,label in ((22.5,'Forward'),(202.5,'Aft')):
    o=bpy.data.objects['Lower Deck - Bathroom %s Fittings'%label]; mw=o.matrix_world; inv=mw.inverted()
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); parts=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[mw@v.co for f in fs for v in f.verts]; c=sum(vs,Vector())/len(vs)
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        parts.append((fs,c,max(mc,key=mc.get),max(v.z for v in vs)-min(v.z for v in vs)))
    cab=[p for p in parts if p[2]=='LD - Library Joinery (walnut)' and p[3]>0.6][0]
    vc=cab[1]
    group=[p for p in parts if (p[1].xy-vc.xy).length<1.5 and math.hypot(p[1].x-CX,p[1].y-CY)<15.0 and p[2] not in ('LD - Shower Glass',) and not (p[2]=='LD - Sanitary White' and p[3]<0.06)]
    bpy.context.view_layer.update(); D=bpy.context.evaluated_depsgraph_get()
    hide=[bpy.data.objects.get('Bathroom %s - Medicine Cabinet'%label), o]
    a0=ang(vc); run=[]
    for k in range(-100,101):
        a=a0+k*0.25; s=P(a,16.5,LD+1.2); d=(Vector((CX,CY,LD+1.2))-s).normalized()
        s2=s.copy(); ok=False
        for _ in range(6):
            h,l,n,i,ob,_m=bpy.context.scene.ray_cast(D,s2,d,distance=4.0)
            if not h: break
            if ob in hide or ob.name.startswith(('Bathroom %s - Toilet'%label,)): s2=l+d*0.002; continue
            ok=13.2<math.hypot(l.x-CX,l.y-CY)<14.3; break
        run.append((a,ok))
    k0=k1=100
    while k0>0 and run[k0-1][1]: k0-=1
    while k1<200 and run[k1+1][1]: k1+=1
    centre=(run[k0][0]+run[k1][0])/2; da=math.radians(centre-a0)
    Rz=Matrix.Translation((CX,CY,0))@Matrix.Rotation(da,4,'Z')@Matrix.Translation((-CX,-CY,0))
    moved=set()
    for p in group:
        for f in p[0]:
            for v in f.verts:
                if v.index in moved: continue
                v.co=inv@(Rz@(mw@v.co)); moved.add(v.index)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    mc=bpy.data.objects.get('Bathroom %s - Medicine Cabinet'%label)
    if mc: mc.matrix_world=Rz@mc.matrix_world
    R[label]={'wall_run':[round(run[k0][0],2),round(run[k1][0],2)],'shift_deg':round(centre-a0,2)}
json.dump(R,open(ROOT+'recovery_review/vanity_centre.json','w'))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('VANITY OK',R)
