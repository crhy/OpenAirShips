"""rhY screenshot round 3, batch A: kitchen (glazing, hob/fridge, islands, stools), bar stool
seats white + clear of the bar, chandelier drop-rod, media TV, duct/hull white unify, stair
egress holes in the between-decks hull plate. Re-runnable."""
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; LD=-15.3734
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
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
        out.append((fs,mats[fs[0].material_index]))
    return bm,out
# ---- kitchen run: back of the base clear of the glass at floor level; hob out of the fridge ----
run=bpy.data.objects['Upper Kitchen - Counter Run']
if not run.get('glass_clear'):
    V=pts(run); back_floor=max(rr(v) for v in V if v.z<MF+0.1)
    dr=back_floor-(L.glass_radius(MF)-0.05)
    if dr>0:
        mv=Vector((math.cos(math.radians(157.5)),math.sin(math.radians(157.5)),0))*(-dr)
        for n in ('Upper Kitchen - Counter Run','Kitchen Light Fittings','Kitchen - Inset Sink'):
            o=bpy.data.objects.get(n)
            if o: o.location+=mv
    run['glass_clear']=True; R['run_in_m']=round(dr,3)
    bm,ps=parts(run); mw=run.matrix_world; inv=mw.inverted()
    for fs,m in ps:
        if m=='Kitchen - Hob Glass':
            vs={v for f in fs for v in f.verts}
            Rz=Matrix.Translation((CX,CY,0))@Matrix.Rotation(math.radians(2.6),4,'Z')@Matrix.Translation((-CX,-CY,0))
            for v in vs: v.co=inv@(Rz@(mw@v.co))
    bm.to_mesh(run.data); bm.free(); run.data.update()
# ---- islands: two curved islands 1.2 m off the run, solid bases, quartz waterfall tops -------
bpy.context.view_layer.update()
V=pts(run); front=min(rr(v) for v in V if v.z>MF+0.3 and v.z<MF+1.0)
G.remove_tree('Upper Kitchen - Bar')
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Upper Kitchen - Island')]: G.remove_tree(o.name)
kcol=bpy.data.collections['04 - Kitchen']
quartz=L.solid_mat('Kitchen - Island Quartz',(0.95,0.95,0.94,1),roughness=0.2,coat=0.35)
base=L.solid_mat('Kitchen - Island Gloss Base',(0.93,0.93,0.92,1),roughness=0.16,coat=0.6)
ro=front-1.20; DEP=1.00; TOP=MF+1.05; OVH=0.32
isl_ranges=((145.5,155.3),(159.7,169.5))
for k,(a0,a1) in enumerate(isl_ranges):
    m=L.Mesh('Upper Kitchen - Island %d'%(k+1))
    m.sector(a0+0.35,a1-0.35,ro-DEP+OVH,ro-0.04,MF,TOP-0.04,base)            # base cabinet
    m.sector(a0,a1,ro-DEP,ro,TOP-0.04,TOP,quartz)                             # worktop with seating overhang
    for aa in (a0,a1-0.35):                                                   # waterfall ends
        m.sector(aa,aa+0.35,ro-DEP,ro,MF,TOP-0.04,quartz)
    m.build(kcol,uv_scale=1.0,smooth_angle=30)
R['islands']={'outer_r':round(ro,2),'aisle_m':round(front-ro,2)}
# stools on the room side of each island
st=[o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen - Bar Stool ')]
seats=[]
for a0,a1 in isl_ranges:
    for f in (0.2,0.5,0.8): seats.append(a0+(a1-a0)*f)
for o,a in zip(sorted(st,key=lambda o:o.name),seats):
    c=sum(pts(o),Vector())/len(pts(o)); t=P(a,ro-DEP-0.05)
    o.location+=Vector((t.x-c.x,t.y-c.y,0))
    o.rotation_euler.z=math.radians(a)-math.pi/2
R['kitchen_stools']=len(st)
# ---- bar stools: seat white leather, pole/base chrome; clear of the bar body -----------------
white=L.solid_mat('Bar Stool - White Leather',(0.92,0.91,0.88,1),roughness=0.42,coat=0.25)
chrome=L.solid_mat('Bar Stool - Chrome',(0.85,0.86,0.88,1),roughness=0.08,metallic=1.0)
roots=[o for o in bpy.data.objects if o.parent is None and ' - Bar Stool ' in o.name]
for rt in roots:
    ms=[m for m in G.hier(rt) if m.type=='MESH']
    top=max(ms,key=lambda m:max((m.matrix_world@v.co).z for v in m.data.vertices))
    for m in ms:
        for s in m.material_slots: s.link='OBJECT'; s.material=white if m==top else chrome
dg=bpy.context.evaluated_depsgraph_get()
def bvh_of(o):
    Vv=[];Ff=[]
    for m in G.hier(o):
        if m.type!='MESH': continue
        me=m.evaluated_get(dg).to_mesh(); b=len(Vv); Vv+= [m.matrix_world@v.co for v in me.vertices]
        me.calc_loop_triangles(); Ff+=[tuple(b+i for i in t.vertices) for t in me.loop_triangles]; m.evaluated_get(dg).to_mesh_clear()
    return BVHTree.FromPolygons(Vv,Ff)
pushed={}
for pre in ('Bar','Lower Bar'):
    body=[bpy.data.objects.get(pre+' - Floating Counter'),bpy.data.objects.get(pre+' - Wrapped Shelving'),bpy.data.objects['Airship - Complete Exterior']]
    for rt in [r for r in roots if r.name.startswith(pre+' - Bar Stool')]:
        for step in range(40):
            bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
            B=bvh_of(rt); hit=False
            for bo in body[:2]:
                if bo and B.overlap(bvh_of(bo)): hit=True
            if not hit:
                # the hull (thrust pipe) only matters near the stool
                ex=body[2]; Pp=pts(rt); c=sum(Pp,Vector())/len(Pp)
                for p in Pp[::40]:
                    h,l,n,i,ob,_=bpy.context.scene.ray_cast(dg,Vector((p.x,p.y,p.z)),Vector((0,0,1)),distance=0.01)
                if not hit: break
            tq=Vector(rt['face_target']) if 'face_target' in rt.keys() else None
            Pp=pts(rt); c=sum(Pp,Vector())/len(Pp)
            d=(Vector((c.x,c.y))-tq).normalized() if tq is not None else Vector((c.x-CX,c.y-CY)).normalized()
            rt.location+=Vector((d.x,d.y,0))*0.02
        pushed[rt.name]=step*0.02
R['stool_push_m']={k:v for k,v in pushed.items() if v>0}
# ---- chandelier: brass drop-rod and ceiling canopy ------------------------------------------
ch=bpy.data.objects.get('Dining - Chandelier')
if ch:
    G.remove_tree('Dining - Chandelier Drop Rod')
    Pp=pts(ch); c=sum(Pp,Vector())/len(Pp); top=max(p.z for p in Pp)
    dg=bpy.context.evaluated_depsgraph_get()
    h,l,n,i,ob,_=bpy.context.scene.ray_cast(dg,Vector((c.x,c.y,top+0.01)),Vector((0,0,1)),distance=5)
    ceil=l.z if h else -9.2
    brass=L.solid_mat('Dining - Chandelier Brass',(0.72,0.55,0.30,1),roughness=0.28,metallic=1.0)
    m=L.Mesh('Dining - Chandelier Drop Rod')
    m.cylinder(0.012,ceil-top+0.02,(c.x,c.y,(ceil+top)/2),brass,segments=16)
    m.cylinder(0.075,0.035,(c.x,c.y,ceil-0.0175),brass,segments=32)
    m.build(ch.users_collection[0],uv_scale=1.0,smooth_angle=40)
    R['chandelier_rod_m']=round(ceil-top,3)
# ---- media TV: 85" on a pedestal stand on the console ---------------------------------------
ml=bpy.data.objects.get('Media Lounge')
if ml and not ml.get('tv_replaced'):
    bm,ps=parts(ml); mw=ml.matrix_world; scr=None; dead=[]
    for fs,m in ps:
        if m in ('OP - Screen (off)','OP - Matte Black'):
            dead+=fs
            if m=='OP - Screen (off)': scr=[mw@v.co for f in fs for v in f.verts]
    cons=[mw@v.co for fs,m in ps if m=='OP - Walnut' for f in fs for v in f.verts]
    bmesh.ops.delete(bm,geom=list(set(dead)),context='FACES'); bm.to_mesh(ml.data); bm.free(); ml.data.update()
    ml['tv_replaced']=True
    sc=sum(scr,Vector())/len(scr); ctop=max(v.z for v in cons)
    ml['tv_centre']=[sc.x,sc.y,ctop]
if ml:
    sx,sy,ctop=ml['tv_centre']; a=ang(Vector((sx,sy,0)))
    G.remove_tree('Media - 85in Television')
    scrn=bpy.data.materials.get('TV - Screen Glass (off)'); body=bpy.data.materials.get('TV - Graphite Body')
    W,H=1.89,1.07; yaw=math.radians(a+180)                       # screen faces the ship centre / sofas
    m=L.Mesh('Media - 85in Television'); zc=ctop+0.10+H/2
    c=Vector((sx,sy,zc))
    m.box((0.03,W+0.012,H+0.012),(c.x,c.y,c.z),body,yaw=yaw,bevel=0.004)
    f=Vector((math.cos(yaw),math.sin(yaw),0))
    q=c+f*0.017; m.box((0.003,W,H),(q.x,q.y,q.z),scrn,yaw=yaw)
    m.box((0.04,0.10,0.10),(sx-f.x*0.01,sy-f.y*0.01,ctop+0.05+0.05),body,yaw=yaw)
    m.box((0.28,0.46,0.012),(sx,sy,ctop+0.006),body,yaw=yaw,bevel=0.003)
    m.build(ml.users_collection[0],uv_scale=1.0,smooth_angle=30)
# ---- hull grey = duct white (material seams disappear) -------------------------------------
dw=bpy.data.materials['Structure - Duct White']; nf=bpy.data.materials['Exterior - Original Neutral Finish.001']
bs=next(n for n in dw.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); bn=next(n for n in nf.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
for k in ('Base Color','Roughness','Metallic','Coat Weight','Specular IOR Level'):
    if k in bs.inputs and k in bn.inputs and not bn.inputs[k].is_linked and not bs.inputs[k].is_linked:
        bn.inputs[k].default_value=bs.inputs[k].default_value
nf.diffuse_color=dw.diffuse_color; nf.roughness=dw.roughness
# ---- stair egress holes in the between-decks hull plate ------------------------------------
ex=bpy.data.objects['Airship - Complete Exterior']
if not ex.get('stair_egress_cut'):
    treads=[]
    for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B'):
        o=bpy.data.objects[n]; treads+=[o.matrix_world@v.co for v in o.data.vertices if (o.matrix_world@v.co).z>-12.36-2.10]
    foot=[(rr(t),ang(t)) for t in treads]
    em=ex.data; ew=ex.matrix_world; R3=ew.to_3x3()
    bm=bmesh.new(); bm.from_mesh(em); bm.faces.ensure_lookup_table(); dead=[]
    for f in bm.faces:
        c=ew@f.calc_center_median()
        if not (-12.36<c.z<-12.20) or abs((R3@f.normal).normalized().z)<0.95: continue
        vs=[ew@v.co for v in f.verts]+[c]
        if any(any(abs(rr(v)-fr)<0.35 and abs(((ang(v)-fa+180)%360)-180)*math.pi/180*fr<0.35 for fr,fa in foot[::3]) for v in vs):
            dead.append(f)
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(em); bm.free(); em.update()
    ex['stair_egress_cut']=True; R['stair_plate_faces_removed']=len(dead)
# verify headroom over the treads
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); low=[]
for n in ('Central Staircase - Curved Segment B','Central Staircase 02 - Curved Segment B'):
    o=bpy.data.objects[n]
    for v in list(o.data.vertices)[::25]:
        w=o.matrix_world@v.co
        if w.z<-14.5 or rr(w)>9.3: continue
        h,l,nn,i,ob,_=bpy.context.scene.ray_cast(dg,w+Vector((0,0,0.05)),Vector((0,0,1)),distance=2.0)
        if h and ob.name not in (n,) and 'Staircase' not in ob.name: low.append((round(w.z,2),ob.name[:28],round(l.z-w.z,2)))
R['headroom_blocks']=low[:12]; R['headroom_block_count']=len(low)
json.dump(R,open(ROOT+'recovery_review/round3a.json','w'),indent=1,default=str)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('R3A OK',json.dumps(R,default=str)[:1500])
