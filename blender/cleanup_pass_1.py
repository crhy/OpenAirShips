"""rhY screenshot punch list, pass 1 (no downloads needed):
 - remove the 16 duplicate core-wall 'Art - *' panels (pipe-wall set is the real one)
 - Lounge: remove joinery/console/frame; two 65" TVs centred either side of the door
 - Dining: lose sideboard and carpet; wine + goblets onto the table, urn removed
 - Main kitchen: lose the round breakfast table
 - Both bars: lose the brass foot rail; real bar chairs (Poly Haven) facing the counter
 - Any lounge seating facing away from its coffee table is spun 180
Re-runnable."""
import bpy, math, json, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
LD=-15.3734; MF=-12.209
R={'removed':[], 'tvs':[], 'stools':{}, 'spun':[], 'moved':[]}
def rm(name):
    o=bpy.data.objects.get(name)
    if o is None: return
    if o.children: L.remove_hierarchy(name)
    else: bpy.data.objects.remove(o, do_unlink=True)
    R['removed'].append(name)
def hier_pts(o):
    st=[o]; P=[]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH': P+=[c.matrix_world@v.co for v in c.data.vertices]
    return P
def P(a,r,z): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def dg():
    bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()

# ---- 1 duplicate core-wall art -------------------------------------------------
for o in list(bpy.data.objects):
    if o.parent is None and o.name.startswith('Art - ') and o.type=='MESH': rm(o.name)

# ---- 2 lounge: two TVs flanking the door --------------------------------------
for n in ('Lower Deck - Lounge Joinery','Lounge - Art','Lounge - Console','Lounge - Wall TV West','Lounge - Wall TV East'): rm(n)
D=dg(); runs=[]; cur=[]
for k in range(0, int((134.0-91.0)/0.25)+1):
    a=91.0+k*0.25; o=P(a,17.0,LD+1.40); d=(Vector((CX,CY,LD+1.40))-o).normalized()
    h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,o,d,distance=6.0)
    r=math.hypot(l.x-CX,l.y-CY) if h else 0
    wall= h and 'Wall TV' not in ob.name and 13.2<r<14.3
    if wall: cur.append((a,r))
    elif cur: runs.append(cur); cur=[]
if cur: runs.append(cur)
runs=sorted(runs,key=len,reverse=True)[:2]
tvm_screen=L.solid_mat('TV - Screen Glass (off)',(0.012,0.012,0.014,1),roughness=0.06,coat=1.0)
tvm_body=L.solid_mat('TV - Graphite Body',(0.05,0.05,0.055,1),roughness=0.35,metallic=0.6)
lcol=bpy.data.collections.get('Lounge')
for j,run in enumerate(sorted(runs,key=lambda r:r[0][0])):
    a=(run[0][0]+run[-1][0])/2; rw=min(x[1] for x in run)
    yaw=math.radians(a)                                  # screen faces outboard, into the room
    W,H=1.45,0.83
    nm='Lounge - Wall TV %s'%('West' if j==0 else 'East'); rm(nm)
    m=L.Mesh(nm)
    c=P(a,rw+0.030,LD+1.35)
    m.box((0.026,W+0.012,H+0.012),(c.x,c.y,c.z),tvm_body,yaw=yaw,bevel=0.004)
    c2=P(a,rw+0.044,LD+1.35)
    m.box((0.003,W,H),(c2.x,c2.y,c2.z),tvm_screen,yaw=yaw)
    m.build(lcol, uv_scale=1.0, smooth_angle=30)
    R['tvs'].append({'name':nm,'bearing':round(a,2),'wall_r':round(rw,3),'run_deg':[run[0][0],run[-1][0]]})

# ---- 3 dining ---------------------------------------------------------------
for n in ('Main Floor - Dining Sideboard','Main Floor - Dining Carpet','Dining - Urn'): rm(n)
D=dg()
tab=bpy.data.objects.get('Dining')
if tab:
    vs=hier_pts(tab); c=sum(vs,Vector())/len(vs)
    h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,Vector((c.x,c.y,-11.0)),Vector((0,0,-1)),distance=2)
    # top of the table, not the vase standing on it
    while h and ob.name!='Dining' and not ob.name.startswith('Dining |'):
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,l-Vector((0,0,0.001)),Vector((0,0,-1)),distance=2)
    top=l.z if h else None
    xs=[v.x for v in vs]; ys=[v.y for v in vs]
    along=Vector((1,0,0)) if (max(xs)-min(xs))>(max(ys)-min(ys)) else Vector((0,1,0))
    for nm,off in (('Dining - Wine',0.55),('Dining - Goblets',-0.55)):
        o=bpy.data.objects.get(nm)
        if o is None or top is None: continue
        pts=hier_pts(o); zmin=min(p.z for p in pts); oc=sum(pts,Vector())/len(pts)
        tgt=Vector((c.x,c.y,0))+along*off
        o.location+=Vector((tgt.x-oc.x,tgt.y-oc.y,top-zmin+0.0008))
        R['moved'].append(nm)

# ---- 4 main kitchen round table ---------------------------------------------
rm('Main Floor - Kitchen Breakfast Table')

# ---- 5 bars: lose the rail, real bar chairs ---------------------------------
for pre,Z in (('Bar',MF),('Lower Bar',LD)):
    st=bpy.data.objects.get(pre+' - Stools'); counter=bpy.data.objects.get(pre+' - Floating Counter')
    rm(pre+' - Brass Foot Rail')
    if st is None or counter is None: continue
    # cluster the primitive stools into seat positions
    cells={}
    for v in st.data.vertices:
        w=st.matrix_world@v.co; cells.setdefault((round(w.x/0.08),round(w.y/0.08)),[]).append(w)
    keys=set(cells); seen=set(); seats=[]
    for k0 in keys:
        if k0 in seen: continue
        comp=[]; q=[k0]; seen.add(k0)
        while q:
            k=q.pop(); comp+=cells[k]
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    nk=(k[0]+dx,k[1]+dy)
                    if nk in keys and nk not in seen: seen.add(nk); q.append(nk)
        if len(comp)>20: seats.append(sum(comp,Vector())/len(comp))
    cols=list(st.users_collection)
    rm(pre+' - Stools')
    CP=[Vector((p.x,p.y)) for p in hier_pts(counter)]
    for o in [o for o in bpy.data.objects if o.name.startswith(pre+' - Bar Chair ') and o.parent is None]: rm(o.name)
    for k,s in enumerate(seats):
        q=min(CP,key=lambda c:(c-Vector((s.x,s.y))).length)
        face=(q-Vector((s.x,s.y))).normalized()
        root=L.place('bar_chair_round_01','%s - Bar Chair %d'%(pre,k+1),(s.x,s.y,Z),yaw=0.0,col=cols[0])
        root['face_target']=[q.x,q.y]
        R['stools'].setdefault(pre,[]).append([round(s.x,2),round(s.y,2)])

# ---- 6 seating orientation --------------------------------------------------
bpy.context.view_layer.update()
def front_dir(root):
    """World xy direction the seat faces: from the high back toward the low seat front."""
    pts=hier_pts(root)
    if len(pts)<50: return None, None
    zs=sorted(p.z for p in pts); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in pts if p.z>=zhi]; c=sum(pts,Vector())/len(pts); t=sum(top,Vector())/len(top)
    d=Vector((c.x-t.x,c.y-t.y))
    return (d.normalized() if d.length>0.02 else None), Vector((c.x,c.y))
def spin_to(root, want):
    f,c=front_dir(root)
    if f is None: return None
    ang=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
    ang=(ang+math.pi)%(2*math.pi)-math.pi
    # rotate about the seat's own footprint centre
    T=Matrix.Translation((c.x,c.y,0)); Rz=Matrix.Rotation(ang,4,'Z')
    root.matrix_world=T@Rz@T.inverted()@root.matrix_world
    return math.degrees(ang)
for o in [o for o in bpy.data.objects if o.parent is None and ' - Bar Chair ' in o.name]:
    f,c=front_dir(o); tq=Vector(o['face_target'])
    a=spin_to(o,(tq-c).normalized())
SEAT=('sofa_02','sofa_03','Sofa_01','ArmChair_01','GreenChair_01','modern_arm_chair_01','mid_century_lounge_chair')
for col in bpy.data.collections:
    tables=[o for o in col.objects if o.parent is None and 'Coffee Table' in o.name]
    if not tables: continue
    tc=sum(hier_pts(tables[0]),Vector()); tp=hier_pts(tables[0]); tc=Vector((tc.x/len(tp),tc.y/len(tp)))
    for o in col.objects:
        if o.parent is not None or o.get('polyhaven_asset') not in SEAT or 'Chess' in o.name: continue
        f,c=front_dir(o)
        if f is None: continue
        want=(tc-c)
        if want.length>6.0: continue
        want.normalize()
        if f.dot(want)< -0.2:
            a=spin_to(o,want); R['spun'].append({'obj':o.name,'deg':round(a,1)})
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/cleanup_pass_1.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CLEAN1 OK', json.dumps({k:(len(v) if isinstance(v,list) else v) for k,v in R.items()}))
print('CLEAN1 TVS', R['tvs']); print('CLEAN1 SPUN', R['spun']); print('CLEAN1 STOOLS', {k:len(v) for k,v in R['stools'].items()})
