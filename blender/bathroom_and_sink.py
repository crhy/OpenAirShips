"""Bathrooms (issue screenshots 4, 5): real toilet, vanity centred on its wall run with a much
larger mirrored medicine cabinet, all-white empty shower. Kitchen (screenshot 20): real inset
stainless sink + brass gooseneck faucet. Re-runnable."""
import bpy, bmesh, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320
LD=-15.3734; MF=-12.209
INC=ROOT+'assets/sketchfab/incoming/'
R={}
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def parts_of(o):
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); out=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[o.matrix_world@v.co for f in fs for v in f.verts]
        lo=Vector([min(p[i] for p in vs) for i in range(3)]); hi=Vector([max(p[i] for p in vs) for i in range(3)])
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        out.append({'faces':fs,'lo':lo,'hi':hi,'c':(lo+hi)/2,'size':hi-lo,'mat':max(mc,key=mc.get)})
    return bm,out,mats
dg=lambda: (bpy.context.view_layer.update(), bpy.context.evaluated_depsgraph_get())[1]

white=bpy.data.materials.get('LD - Sanitary White')
mirror=bpy.data.materials.get('LD - Mirror Glass')
cab_body=L.solid_mat('Bath - Cabinet Gloss White',(0.93,0.93,0.92,1),roughness=0.18,coat=0.6)
for bay,label in ((22.5,'Forward'),(202.5,'Aft')):
    o=bpy.data.objects.get('Lower Deck - Bathroom %s Fittings'%label); col=o.users_collection[0]
    if o.get('reworked'):
        continue
    bm,parts,mats=parts_of(o)
    loc=lambda p: (ang(p['c'])-bay+180)%360-180            # bearing relative to bay centre
    toilet=[p for p in parts if p['mat']=='LD - Sanitary White' and abs(p['size'].z-0.42)<0.05 and p['lo'].z<LD+0.01 and 0.6<max(p['size'].x,p['size'].y)<0.8]
    vanity=[p for p in parts if p['mat']=='LD - Library Joinery (walnut)' and p['size'].z>0.6]
    tray=[p for p in parts if p['mat']=='LD - Pale Marble' and p['size'].z<0.08 and p['size'].x*p['size'].y>4.0]
    mirr=[p for p in parts if p['mat']=='LD - Mirror Glass']
    rep={'toilet':len(toilet),'vanity':len(vanity),'tray':len(tray),'mirror':len(mirr)}
    # vanity group: everything whose centre is within 1.5 m of the cabinet and near the core wall
    vc=vanity[0]['c']
    group=[p for p in parts if (p['c'].xy-vc.xy).length<1.5 and math.hypot(p['c'].x-CX,p['c'].y-CY)<15.0 and p not in toilet and p['mat']!='LD - Shower Glass' and p not in tray]
    # wall run the vanity stands on: core wall between the pipe partition and the door
    D=dg(); a0=ang(vc); run=[]
    for k in range(-80,81):
        a=a0+k*0.25; s=P(a,16.5,LD+2.2); d=(Vector((CX,CY,LD+2.2))-s).normalized()
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,s,d,distance=4.0)
        run.append((a, h and 13.2<math.hypot(l.x-CX,l.y-CY)<14.3))
    k0=80
    while k0>0 and run[k0-1][1]: k0-=1
    k1=80
    while k1<160 and run[k1+1][1]: k1+=1
    centre=(run[k0][0]+run[k1][0])/2; da=math.radians(centre-a0)
    Rz=Matrix.Translation((CX,CY,0))@Matrix.Rotation(da,4,'Z')@Matrix.Translation((-CX,-CY,0))
    inv=o.matrix_world.inverted()
    moved=set()
    for p in group:
        for f in p['faces']:
            for v in f.verts:
                if v.index in moved: continue
                v.co=inv@(Rz@(o.matrix_world@v.co)); moved.add(v.index)
    rep['vanity_shift_deg']=round(centre-a0,2); rep['wall_run']=[round(run[k0][0],2),round(run[k1][0],2)]
    # delete: primitive toilet, old small mirror
    dead=[f for p in toilet+mirr for f in p['faces']]
    bmesh.ops.delete(bm, geom=list(set(dead)), context='FACES')
    # shower tray to sanitary white
    wi=mats.index('LD - Sanitary White')
    for p in tray:
        for f in p['faces']:
            if f.is_valid: f.material_index=wi
    bm.to_mesh(o.data); bm.free(); o.data.update(); o['reworked']=True
    # large mirrored medicine cabinet over the (moved) vanity
    top=max(p['hi'].z for p in group if p['mat']=='LD - Pale Marble')
    rw=13.62
    nm='Bathroom %s - Medicine Cabinet'%label; G.remove_tree(nm)
    m=L.Mesh(nm); W,H,Dp=2.20,1.40,0.16
    zc=top+0.22+H/2; c=P(centre,rw+Dp/2,zc)
    m.box((Dp,W,H),(c.x,c.y,c.z),cab_body,yaw=math.radians(centre),bevel=0.006)
    for j in (-1,0,1):
        t=Vector((-math.sin(math.radians(centre)),math.cos(math.radians(centre)),0))
        q=P(centre,rw+Dp+0.004,zc)+t*(j*(W/3))
        m.box((0.006,W/3-0.008,H-0.02),(q.x,q.y,q.z),mirror,yaw=math.radians(centre))
    m.build(col,uv_scale=1.0,smooth_angle=30)
    # real toilet where the box was, back to the core wall, facing out into the room
    tc=toilet[0]['c'] if toilet else P(bay+14.0,14.1)
    ta=ang(tc)
    tn='Bathroom %s - Toilet'%label; G.remove_tree(tn)
    root,ext=G.import_parts(INC+'toilet.glb',['Sketchfab_model'],tn,col,'Toilet by HippoStance (Sketchfab), CC-BY-4.0')
    # model: back at local +y edge, front toward -y
    back=P(ta,13.64,LD)
    root.matrix_world=Matrix.Translation((back.x,back.y,LD))@Matrix.Rotation(math.radians(ta+90),4,'Z')@Matrix.Translation((0,-ext.y/2,0))
    R[label]=rep

# ---- kitchen sink ------------------------------------------------------------
run=bpy.data.objects.get('Upper Kitchen - Counter Run'); kcol=run.users_collection[0]
if not run.get('real_sink'):
    bm,parts,mats=parts_of(run)
    old=[p for p in parts if p['mat']=='Kitchen - Stainless' and p['lo'].z>MF+0.8 and max(p['size'].x,p['size'].y)<1.1]
    sc=[p for p in old if p['size'].x*p['size'].y>0.3]
    cen=sc[0]['c'] if sc else None
    bmesh.ops.delete(bm, geom=list({f for p in old for f in p['faces']}), context='FACES')
    worktop=max(p['hi'].z for p in parts if p['mat']=='Kitchen - White Worktop')
    bm.to_mesh(run.data); bm.free(); run.data.update(); run['real_sink']=True
    run['sink_centre']=[cen.x,cen.y,worktop]
cen=Vector(run['sink_centre'])
G.remove_tree('Kitchen - Inset Sink')
root,ext=G.import_parts(INC+'modern_sinks__faucets_set.glb',['Sink6','Faucet 2/2'],'Kitchen - Inset Sink',kcol,
                        'Modern Sinks & Faucets Set by Visthetique (Sketchfab), CC-BY-4.0')
S=0.68; a=ang(cen)
# set's slab top sits at 0.323 above its base (unscaled); make it 1 mm proud of the white worktop
root.matrix_world=Matrix.Translation((cen.x,cen.y,cen.z-0.323*S+0.001))@Matrix.Rotation(math.radians(a+90),4,'Z')@Matrix.Scale(S,4)
R['kitchen_sink']={'bearing':round(a,2),'scale':S}
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/bath_sink.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BATH OK',json.dumps(R))
