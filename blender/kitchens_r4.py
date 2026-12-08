"""Round 4 kitchens. Lower deck (the one rhY's kitchen screenshots were of): run out to the glass,
hob off the fridge, real inset sink cut into the worktop with a sink-cabinet door, curved islands
with stools instead of the leg tables, a dining set (copy of the main-deck table) with the six
chairs in the open floor, fruit and croissant placed. Upper deck: sink raised into a cut worktop
opening + sink-cabinet door. Re-runnable."""
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
INC=ROOT+'assets/sketchfab/incoming/'
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def D(): bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
R={}
def parts(o):
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); out=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        q=[f0]; seen.add(f0.index); fs=[]
        while q:
            f=q.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); q.append(g)
        vs=[o.matrix_world@v.co for f in fs for v in f.verts]
        out.append({'fs':fs,'m':mats[fs[0].material_index],'r0':min(map(rr,vs)),'r1':max(map(rr,vs)),
                    'a0':min(map(ang,vs)),'a1':max(map(ang,vs)),'z0':min(v.z for v in vs),'z1':max(v.z for v in vs)})
    return bm,out,mats
gloss=L.solid_mat('Kitchen - Sink Door Gloss',(0.93,0.93,0.92,1),roughness=0.16,coat=0.6)
def sink_install(run_name, sink_name, deck_z, col):
    run=bpy.data.objects[run_name]; mw=run.matrix_world; inv=mw.inverted()
    bm,ps,mats=parts(run)
    wt=[p for p in ps if p['m']=='Kitchen - White Worktop']; top=max(p['z1'] for p in wt); bot=min(p['z0'] for p in wt)
    if not run.get('sink_v4'):
        # remove primitive sink plate + tap (flat stainless parts sitting in the worktop band)
        dead=[f for p in ps if p['m']=='Kitchen - Stainless' and p['z0']>top-0.12 and (p['a1']-p['a0'])<3.0 for f in p['fs']]
        cen_a=None
        for p in ps:
            if p['m']=='Kitchen - Stainless' and p['z0']>top-0.12 and (p['a1']-p['a0'])>0.6 and (p['a1']-p['a0'])<3.0: cen_a=(p['a0']+p['a1'])/2
        if cen_a is None and run.get('sink_centre'): cen_a=ang(Vector(run['sink_centre']))
        bmesh.ops.delete(bm,geom=list(set(dead)),context='FACES')
        run['sink_a']=cen_a; run['sink_v4']=True
    cen_a=run['sink_a']
    rf=min(p['r0'] for p in wt); rb=max(p['r1'] for p in wt); rc=(rf+rb)/2
    # sink module
    G.remove_tree(sink_name)
    root,ext=G.import_parts(INC+'modern_sinks__faucets_set.glb',['Sink6','Faucet 2/2'],sink_name,col,'Modern Sinks & Faucets Set by Visthetique (Sketchfab), CC-BY-4.0')
    S=0.68; c=P(cen_a,rc)
    root.matrix_world=Matrix.Translation((c.x,c.y,top))@Matrix.Rotation(math.radians(cen_a+90),4,'Z')@Matrix.Scale(S,4)
    bpy.context.view_layer.update()
    # the slab's top is its highest point below the faucet: put it 1 mm proud of the worktop
    sl=[m for m in G.hier(root) if m.type=='MESH' and 'Sink6' in m.name]
    slab_top=max((m.matrix_world@v.co).z for m in sl for v in m.data.vertices)
    root.location.z+=top+0.001-slab_top
    # opening through the worktop, a little inside the slab's footprint
    bpy.context.view_layer.update()
    SV=[m.matrix_world@v.co for m in sl for v in m.data.vertices]
    tdir=Vector((-math.sin(math.radians(cen_a)),math.cos(math.radians(cen_a)),0)); rdir=Vector((math.cos(math.radians(cen_a)),math.sin(math.radians(cen_a)),0))
    sc=sum(SV,Vector())/len(SV)
    ht=max(abs((v-sc).dot(tdir)) for v in SV)-0.035; hr=max(abs((v-sc).dot(rdir)) for v in SV)-0.035
    band=[f for f in bm.faces if f.is_valid and mats[f.material_index]=='Kitchen - White Worktop']
    for co,no in ((sc+tdir*ht,tdir),(sc-tdir*ht,tdir),(sc+rdir*hr,rdir),(sc-rdir*hr,rdir)):
        band=[f for f in bm.faces if f.is_valid and mats[f.material_index]=='Kitchen - White Worktop']
        geom=list({e for f in band for e in f.edges})+band+list({v for f in band for v in f.verts})
        bmesh.ops.bisect_plane(bm,geom=geom,plane_co=inv@co,plane_no=(inv.to_3x3()@no).normalized(),dist=1e-5)
    dead=[]
    for f in bm.faces:
        if not f.is_valid or mats[f.material_index]!='Kitchen - White Worktop': continue
        q=mw@f.calc_center_median(); d=q-sc
        if abs(d.dot(tdir))<ht and abs(d.dot(rdir))<hr: dead.append(f)
    bmesh.ops.delete(bm,geom=dead,context='FACES')
    bm.to_mesh(run.data); bm.free(); run.data.update()
    # sink-cabinet door across the open recess under the sink
    bm2,ps2,_=parts(run)
    bodies=[p for p in ps2 if p['m']=='Kitchen - Solid White' and p['z1']>top-0.2 and p['z0']<deck_z+0.2 and (p['a1']-p['a0'])<6]
    left=max((p['a1'] for p in bodies if p['a1']<cen_a),default=cen_a-1.2); right=min((p['a0'] for p in bodies if p['a0']>cen_a),default=cen_a+1.2)
    front=min(p['r0'] for p in bodies) if bodies else rf+0.03
    bm2.free()
    nm=sink_name+' Cabinet Door'; G.remove_tree(nm)
    m=L.Mesh(nm); m.sector(left+0.05,right-0.05,front-0.005,front+0.015,deck_z+0.11,bot-0.004,gloss)
    m.build(col,uv_scale=1.0,smooth_angle=30)
    return {'sink_bearing':round(cen_a,2),'opening_m':[round(2*ht,2),round(2*hr,2)],'door_deg':[round(left,1),round(right,1)]}
# ---------------- lower kitchen -----------------------------------------------------------
lcol=bpy.data.collections['Kitchen']; run=bpy.data.objects['Lower Kitchen - Counter Run']
if not run.get('to_glass_v4'):
    D_=D(); V=pts(run); back=max(rr(v) for v in V if v.z<LD+0.1)
    h,l,n,i,ob,_=bpy.context.scene.ray_cast(D_,P(157.5,back+0.01,LD+0.05),Vector((math.cos(math.radians(157.5)),math.sin(math.radians(157.5)),0)),distance=4)
    g=(rr(l)-back-0.05) if h else 0.0
    if g>0.05:
        # radial move about the ship centre keeps the run concentric with the glass
        bm,ps,mats=parts(run); mw=run.matrix_world; inv=mw.inverted()
        for v in bm.verts:
            w=mw@v.co; a=math.atan2(w.y-CY,w.x-CX); v.co=inv@(w+Vector((math.cos(a),math.sin(a),0))*g)
        bm.to_mesh(run.data); bm.free(); run.data.update()
    bm,ps,mats=parts(run); mw=run.matrix_world; inv=mw.inverted()
    Rz=Matrix.Translation((CX,CY,0))@Matrix.Rotation(math.radians(1.6),4,'Z')@Matrix.Translation((-CX,-CY,0))
    for p in ps:
        if p['m']=='Kitchen - Hob Glass':
            for v in {v for f in p['fs'] for v in f.verts}: v.co=inv@(Rz@(mw@v.co))
    bm.to_mesh(run.data); bm.free(); run.data.update()
    run['to_glass_v4']=True; R['lower_run_out_m']=round(g,3)
R['lower_sink']=sink_install('Lower Kitchen - Counter Run','Lower Kitchen - Inset Sink',LD,lcol)
# islands in place of the leg tables
bpy.context.view_layer.update(); V=pts(run)
front=min(rr(v) for v in V if LD+0.3<v.z<LD+1.0)
G.remove_tree('Lower Kitchen - Bar')
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Lower Kitchen - Island')]: G.remove_tree(o.name)
quartz=L.solid_mat('Kitchen - Island Quartz',(0.95,0.95,0.94,1),roughness=0.2,coat=0.35)
base=L.solid_mat('Kitchen - Island Gloss Base',(0.93,0.93,0.92,1),roughness=0.16,coat=0.6)
ro=front-1.20; DEP=1.00; TOP=LD+1.05
isl=((146.5,155.6),(159.4,168.5))
for k,(a0,a1) in enumerate(isl):
    m=L.Mesh('Lower Kitchen - Island %d'%(k+1))
    m.sector(a0+0.4,a1-0.4,ro-DEP+0.32,ro-0.04,LD,TOP-0.04,base)
    m.sector(a0,a1,ro-DEP,ro,TOP-0.04,TOP,quartz)
    for aa in (a0,a1-0.4): m.sector(aa,aa+0.4,ro-DEP,ro,LD,TOP-0.04,quartz)
    m.build(lcol,uv_scale=1.0,smooth_angle=30)
# chrome stools on the room side (copies of a bar stool, hierarchy kept)
tmpl=next(o for o in bpy.data.objects if o.parent is None and o.name.startswith('Bar - Bar Stool '))
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Lower Kitchen - Stool ')]: G.remove_tree(o.name)
k=0
for a0,a1 in isl:
    for f in (0.2,0.5,0.8):
        a=a0+(a1-a0)*f; spot=P(a,ro-DEP-0.05,LD)
        root=bpy.data.objects.new('Lower Kitchen - Stool %d'%(k+1),None); lcol.objects.link(root); k+=1
        yaw=math.radians(a)-math.pi/2
        Mn=Matrix.Translation(spot)@Matrix.Rotation(yaw,4,'Z')@Matrix.Scale(tmpl.matrix_world.to_scale()[0],4)
        root.matrix_world=Mn; bpy.context.view_layer.update()
        for mm in G.hier(tmpl):
            if mm.type!='MESH': continue
            d=mm.copy(); lcol.objects.link(d); d.parent=None
            d.matrix_world=Mn@(tmpl.matrix_world.inverted()@mm.matrix_world)
            d.parent=root; d.matrix_parent_inverse=root.matrix_world.inverted()
R['lower_islands']={'outer_r':round(ro,2),'stools':k}
# dining set: copy of the main-deck table, six chairs round it
G.remove_tree('Lower Kitchen - Dining Table')
src=bpy.data.objects['Dining']; tb=src.copy(); tb.data=src.data; tb.name='Lower Kitchen - Dining Table'; lcol.objects.link(tb)
SV=pts(src); sc=sum(SV,Vector())/len(SV); sa=ang(sc); sr=rr(sc)
TA,TR=157.5,18.0
T=Matrix.Translation((CX,CY,0))@Matrix.Rotation(math.radians(TA-sa),4,'Z')@Matrix.Translation((-CX,-CY,0))
tb.matrix_world=T@src.matrix_world
bpy.context.view_layer.update(); TV=pts(tb); tc=sum(TV,Vector())/len(TV)
tgt=P(TA,TR); tb.location+=Vector((tgt.x-tc.x,tgt.y-tc.y,LD-min(p.z for p in TV)))
bpy.context.view_layer.update(); TV=pts(tb); ttop=max(p.z for p in TV)
chairs=sorted([o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen - Chair ')],key=lambda o:o.name)
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    d=Vector((c.x-t.x,c.y-t.y)); return (d.normalized() if d.length>0.02 else None), Vector((c.x,c.y))
seats=[(side,dt) for side in (-1,1) for dt in (-1.15,0.0,1.15)]
for o,(side,dt) in zip(chairs,seats):
    r=TR+side*0.95; a=TA+math.degrees(dt/r); spot=P(a,r)
    P_=pts(o); c=sum(P_,Vector())/len(P_); o.location+=Vector((spot.x-c.x,spot.y-c.y,LD-min(p.z for p in P_)))
    bpy.context.view_layer.update(); f,cc=front_dir(o)
    if f:
        want=(Vector((tgt.x,tgt.y))-cc).normalized()
        want=Vector((math.cos(math.radians(a)),math.sin(math.radians(a))))*(-side)
        an=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
        Tm=Matrix.Translation((cc.x,cc.y,0)); o.matrix_world=Tm@Matrix.Rotation(an,4,'Z')@Tm.inverted()@o.matrix_world
R['dining']={'table_r':TR,'chairs':len(chairs)}
# fruit on the table, croissant on an island
for nm,off in (('Kitchen - Fruit Bowl',-0.25),('Kitchen - Lemons',0.25)):
    o=bpy.data.objects.get(nm)
    if not o: continue
    p=P(TA+math.degrees(off/TR),TR); V=pts(o); c=sum(V,Vector())/len(V)
    o.location+=Vector((p.x-c.x,p.y-c.y,ttop+0.001-min(q.z for q in V)))
cr=bpy.data.objects.get('Kitchen - Croissant')
if cr:
    p=P(151.0,ro-0.5); V=pts(cr); c=sum(V,Vector())/len(V); cr.location+=Vector((p.x-c.x,p.y-c.y,TOP+0.001-min(q.z for q in V)))
# ---------------- upper kitchen sink ---------------------------------------------------------
up=bpy.data.objects['Upper Kitchen - Counter Run']
if 'sink_centre' in up.keys() and not up.get('sink_a'): up['sink_a']=ang(Vector(up['sink_centre']))
G.remove_tree('Kitchen - Inset Sink')
R['upper_sink']=sink_install('Upper Kitchen - Counter Run','Kitchen - Inset Sink',MF,bpy.data.collections['04 - Kitchen'])
json.dump(R,open(ROOT+'recovery_review/kitchens_r4.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('KITCHENS',json.dumps(R))
