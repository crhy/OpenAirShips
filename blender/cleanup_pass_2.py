"""rhY screenshot punch list, pass 2 (no downloads):
 - bedrooms/master: lose the 'platform' (9.8 m fluffy white rug fused into the bed build), centre the carpet
 - studio: lose the cream wall-to-wall 'platform'
 - library: bookcases pushed back onto the pipe walls
 - main kitchen: counter run moved out to the glass; islands get solid bases; bar stools
 - laundry: junk out; centred workbench with real Poly Haven tools, tool chest, cart, shelving
 - loose floor flowers/calatheas replaced by proper potted plants
Re-runnable (each step checks state)."""
import bpy, bmesh, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
LD=-15.3734; MF=-12.209
R={}
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def dg():
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
def hier(o):
    st=[o]; out=[]
    while st: c=st.pop(); st.extend(c.children); out.append(c)
    return out
def pts(o): return [m.matrix_world@v.co for m in hier(o) if m.type=='MESH' for v in m.data.vertices]
def rm(name):
    o=bpy.data.objects.get(name)
    if o is None: return False
    for c in hier(o)[::-1]: bpy.data.objects.remove(c, do_unlink=True)
    return True
def drop_faces(obj, pred):
    """Delete loose parts of a fused build mesh for which pred(material, size, zmin) is true."""
    o=bpy.data.objects.get(obj)
    if o is None: return 0
    mats=[s.material.name if s.material else '' for s in o.material_slots]
    bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); dead=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        st=[f0]; seen.add(f0.index); fs=[]
        while st:
            f=st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs=[o.matrix_world@v.co for f in fs for v in f.verts]
        size=[max(p[i] for p in vs)-min(p[i] for p in vs) for i in range(3)]
        mc={}
        for f in fs: mc[mats[f.material_index]]=mc.get(mats[f.material_index],0)+1
        if pred(max(mc,key=mc.get), size, min(p.z for p in vs)): dead+=fs
    n=len(dead)
    if dead: bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.to_mesh(o.data); bm.free(); o.data.update(); return n

# ---- platforms ------------------------------------------------------------------
R['platforms']={}
for n in ('Bedroom One - Bedroom Build','Bedroom Two - Bedroom Build','Master Suite - Bedroom Build'):
    R['platforms'][n]=drop_faces(n, lambda m,s,z: m=='Bed - Fluffy White Rug' and s[0]*s[1]>20)
R['platforms']['Studio - Room']=drop_faces('Studio - Room', lambda m,s,z: m=='Studio - Cream Carpet' and s[0]*s[1]>40)
# bedroom carpets: centred in their bay (the rug script keeps the footprint in 'foot')
for name,bay,rc in (('Lower Deck - Bedroom One Carpet',67.5,19.8),('Lower Deck - Bedroom Two Carpet',247.5,19.8)):
    o=bpy.data.objects.get(name)
    if not o: continue
    V=pts(o); c=sum(V,Vector())/len(V); t=P(bay,rc)
    o.location+=Vector((t.x-c.x,t.y-c.y,0)); R.setdefault('carpets',[]).append(name)

# ---- studio: remaining pieces that stood on the carpet come down 20 mm ------------
st=bpy.data.objects.get('Studio - Room')
if st and not st.get('carpet_dropped'):
    bm=bmesh.new(); bm.from_mesh(st.data)
    for v in bm.verts:
        w=st.matrix_world@v.co
        if w.z>MF+0.019: v.co=st.matrix_world.inverted()@(w-Vector((0,0,0.022)))
    bm.to_mesh(st.data); bm.free(); st['carpet_dropped']=True
for o in [o for o in bpy.data.objects if o.parent is None and o.name=='Main Floor - Quiet Lounge Carpet']:
    if not o.get('studio_dropped'):
        o.location.z-=0.022; o['studio_dropped']=True

# ---- library bookcases back onto the pipe walls ----------------------------------
D=dg(); R['bookcases']={}
for name,pier in (('Lower Deck - Library Bookcase West',270.0),('Lower Deck - Library Bookcase East',315.0)):
    o=bpy.data.objects.get(name)
    if not o or o.get('pushed_back'): continue
    V=pts(o); c=sum(V,Vector())/len(V); a=math.degrees(math.atan2(c.y-CY,c.x-CX))
    toward=-1 if pier<a else 1
    d=Vector((-math.sin(math.radians(a)),math.cos(math.radians(a)),0))*toward
    ext=max(v.dot(d) for v in V); back=[v for v in V if v.dot(d)>ext-0.02]
    gaps=[]
    for v in back:
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,v+d*0.002,d,distance=4.0)
        if h and ob.name!=name: gaps.append((l-v).length)
    if gaps:
        g=min(gaps)-0.015
        if g>0.02: o.location+=d*g; o['pushed_back']=True; R['bookcases'][name]=round(g,3)

# ---- main kitchen out to the glass -------------------------------------------------
D=dg(); R['kitchen']={}
run=bpy.data.objects.get('Upper Kitchen - Counter Run')
if run and not run.get('to_glass'):
    V=pts(run); gaps=[]
    for a in (146,150,154,158,162,166):
        # back edge of the run at this bearing
        rb=max(math.hypot(v.x-CX,v.y-CY) for v in V if abs((math.degrees(math.atan2(v.y-CY,v.x-CX))%360)-a)<1.0 and v.z<MF+0.5)
        o=P(a,rb+0.005,MF+0.45); d=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0))
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,o,d,distance=4)
        if h: gaps.append((l-o).length)
    g=min(gaps)-0.03 if gaps else 0
    if g>0.05:
        # slide radially out about the ship centre, keeping the run concentric with the glass
        a0=157.5; mv=Vector((math.cos(math.radians(a0)),math.sin(math.radians(a0)),0))*g
        for n_ in ('Upper Kitchen - Counter Run','Kitchen Light Fittings'):
            ob_=bpy.data.objects.get(n_)
            if ob_: ob_.location+=mv
        run['to_glass']=True; R['kitchen']['moved_out_m']=round(g,3)
# islands: solid cabinet bases under each worktop instead of thin splayed legs
isl=bpy.data.objects.get('Upper Kitchen - Bar')
if isl and not isl.get('solid_bases'):
    drop_faces('Upper Kitchen - Bar', lambda m,s,z: m=='Kitchen - Solid White' and s[2]>0.9 and s[0]<0.2 and s[1]<0.2)
    mats={s.material.name:s.material for s in isl.material_slots if s.material}
    bm=bmesh.new(); bm.from_mesh(isl.data); bm.normal_update()
    top_idx=[i for i,s in enumerate(isl.material_slots) if s.material and s.material.name=='Kitchen - White Worktop'][0]
    base_idx=[i for i,s in enumerate(isl.material_slots) if s.material and s.material.name=='Kitchen - Solid White'][0]
    # footprint of each worktop's underside, inset 8 cm, extruded down to the deck
    seen=set(); tops=[]
    for f0 in bm.faces:
        if f0.index in seen or f0.material_index!=top_idx: continue
        st_=[f0]; seen.add(f0.index); fs=[]
        while st_:
            f=st_.pop(); fs.append(f)
            for e in f.edges:
                for g_ in e.link_faces:
                    if g_.index not in seen and g_.material_index==top_idx: seen.add(g_.index); st_.append(g_)
        tops.append(fs)
    mw=isl.matrix_world; inv=mw.inverted()
    for fs in tops:
        under=[f for f in fs if (mw.to_3x3()@f.normal).z<-0.9]
        if not under: continue
        ring=max(under,key=lambda f:f.calc_area())
        wv=[mw@v.co for v in ring.verts]; c=sum(wv,Vector())/len(wv)
        inset=[c+(v-c)*0.0 + ((c-v).normalized()*0.08 if (c-v).length>0.1 else Vector()) for v in wv]
        topz=min(v.z for v in wv)
        newv_top=[bm.verts.new(inv@Vector((v.x,v.y,topz-0.001))) for v in inset]
        newv_bot=[bm.verts.new(inv@Vector((v.x,v.y,MF+0.10))) for v in inset]
        toe=[bm.verts.new(inv@Vector((c.x+(v.x-c.x)*0.94,c.y+(v.y-c.y)*0.94,MF+0.10))) for v in inset]
        toeb=[bm.verts.new(inv@Vector((c.x+(v.x-c.x)*0.94,c.y+(v.y-c.y)*0.94,MF+0.0005))) for v in inset]
        k=len(inset)
        for j in range(k):
            for A,B in ((newv_top,newv_bot),(toe,toeb)):
                f=bm.faces.new((A[j],B[j],B[(j+1)%k],A[(j+1)%k])); f.material_index=base_idx
            f=bm.faces.new((newv_bot[j],toe[j],toe[(j+1)%k],newv_bot[(j+1)%k])); f.material_index=base_idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(isl.data); bm.free(); isl.data.update(); isl['solid_bases']=True; R['kitchen']['island_bases']=len(tops)
# bar stools on the room side of the islands
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen - Island Stool ')]: rm(o.name)
kcol=bpy.data.collections.get('04 - Kitchen')
n=0
for a in (145.5,149.0,152.5,162.5,166.0,169.5):
    rr=22.35
    q=P(a,rr,MF); root=L.place('bar_chair_round_01','Kitchen - Island Stool %d'%(n+1),(q.x,q.y,MF),col=kcol)
    root['face_target']=list(P(a,24.0)[:2]); n+=1
R['kitchen']['stools']=n

# ---- laundry / workshop ---------------------------------------------------------
lcol=bpy.data.collections.get('Laundry and Utility')
for nm in ('Laundry - Appliances and Workshop','Laundry - Stools and Baskets'):
    if rm(nm): R.setdefault('laundry_removed',[]).append(nm)
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - ')]: rm(o.name)
C=337.5; face_in=math.radians(C)                       # things against the core wall face outboard
bench=L.place('WoodenTable_03','Workshop - Workbench',P(C,16.6,LD),yaw=face_in+math.pi/2,col=lcol)
bpy.context.view_layer.update()
BV=pts(bench); btop=max(v.z for v in BV)
bc=sum(BV,Vector())/len(BV)
def on_bench(model,name,off_t,off_r,yaw=0.0,**kw):
    t=Vector((-math.sin(face_in),math.cos(face_in),0)); rdir=Vector((math.cos(face_in),math.sin(face_in),0))
    p=Vector((bc.x,bc.y,btop))+t*off_t+rdir*off_r
    return L.place(model,name,p,yaw=face_in+yaw,col=lcol,**kw)
on_bench('bench_vice_01','Workshop - Bench Vice',-0.75,0.05,yaw=math.pi/2)
on_bench('Drill_01','Workshop - Drill',0.55,0.10,yaw=0.4)
on_bench('measuring_tape_01','Workshop - Tape Measure',0.25,-0.10)
on_bench('hand_plane_no4','Workshop - Hand Plane',-0.20,0.15,yaw=1.2)
on_bench('combination_wrench','Workshop - Combination Wrench',0.05,0.05,yaw=0.2)
on_bench('screwdrivers_02','Workshop - Screwdrivers',0.80,-0.12,yaw=-0.3)
on_bench('pliers','Workshop - Pliers',-0.40,-0.12,yaw=0.8)
on_bench('cross_pein_hammer','Workshop - Hammer',0.35,0.18,yaw=-0.9)
for nm_,m_,dt in (('Workshop - Tool Chest','metal_tool_chest',-1.9),('Workshop - Tool Cart','tool_cart',1.9)):
    t=Vector((-math.sin(face_in),math.cos(face_in),0))
    q=P(C,16.6,LD)+t*dt; L.place(m_,nm_,(q.x,q.y,LD),yaw=face_in+math.pi/2,col=lcol)
for k,dt in enumerate((-3.4,3.4)):
    t=Vector((-math.sin(face_in),math.cos(face_in),0)); q=P(C,14.45,LD)+t*dt
    L.place('steel_frame_shelves_01','Workshop - Steel Shelving %d'%(k+1),(q.x,q.y,LD),yaw=face_in+math.pi/2,col=lcol)
R['workshop']='bench + 8 tools + chest + cart + 2 shelving'

# ---- loose floor flowers -> potted plants ---------------------------------------
R['plants']=[]
for o in [o for o in bpy.data.objects if o.parent is None and o.get('polyhaven_asset') in ('anthurium_botany_01','calathea_orbifolia_01')]:
    V=pts(o)
    if not V: continue
    c=sum(V,Vector())/len(V); z=min(v.z for v in V)
    if min(abs(z-LD),abs(z-MF))>0.08: continue           # on a table: leave it
    col=o.users_collection[0]; nm=o.name
    rm(nm); L.place('potted_plant_02',nm,(c.x,c.y,LD if abs(z-LD)<0.1 else MF),col=col)
    R['plants'].append(nm)

# ---- face the new bar stools at their targets -------------------------------------
bpy.context.view_layer.update()
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    d=Vector((c.x-t.x,c.y-t.y)); return (d.normalized() if d.length>0.02 else None), Vector((c.x,c.y))
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen - Island Stool ')]:
    f,c=front_dir(o)
    if f is None: continue
    want=(Vector(o['face_target'])-c).normalized()
    ang=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
    T=Matrix.Translation((c.x,c.y,0)); o.matrix_world=T@Matrix.Rotation(ang,4,'Z')@T.inverted()@o.matrix_world
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/cleanup_pass_2.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CLEAN2 OK', json.dumps(R))
