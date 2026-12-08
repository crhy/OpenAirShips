"""Workshop dressing (rhY): vice was floating (rigged Poly Haven parts left bone-parented to a
plain empty) -> scene-wide bone-parent repair; the red toolbox goes on the rolling cart; more
real tools on the bench and cart; every workshop prop settled onto the surface under it."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; C=337.5
col=bpy.data.collections['Laundry and Utility']
rad=Vector((math.cos(math.radians(C)),math.sin(math.radians(C)),0)); tan=Vector((-rad.y,rad.x,0))
R={'bone_fixed':[], 'placed':[], 'settled':{}}
# ---- 1 bone-parent repair: parts bound to bones of a parent that is not an armature --------
for o in list(bpy.data.objects):
    if o.parent is None or not o.parent_bone or o.parent.type=='ARMATURE': continue
    base=o.name.split(' | ')[-1]; t=bpy.data.objects.get(base)
    root=o.parent
    for m in [m for m in o.modifiers if m.type=='ARMATURE']: o.modifiers.remove(m)
    o.parent_bone=''; o.parent_type='OBJECT'; o.parent=root
    o.matrix_parent_inverse=Matrix.Identity(4)
    o.matrix_basis=t.matrix_world.copy() if t else Matrix.Identity(4)
    R['bone_fixed'].append(o.name)
for o in list(bpy.data.objects):
    if o.type=='ARMATURE' and o.parent and o.name.startswith('Workshop - Bench Vice |'):
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def top_of(o, at_xy):
    """Height of o's own upper surface at at_xy, looking through anything resting on it."""
    D=bpy.context.evaluated_depsgraph_get(); own={m.name for m in G.hier(o)}; zmax=max(p.z for p in pts(o))
    s=Vector((at_xy.x,at_xy.y,zmax+0.5))
    for _ in range(12):
        h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,s,Vector((0,0,-1)),distance=3)
        if not h: return zmax
        if ob.name in own: return l.z
        s=l-Vector((0,0,0.0005))
    return zmax
def settle(o):
    """Drop a prop straight down onto whatever is beneath its lowest points."""
    bpy.context.view_layer.update(); D=bpy.context.evaluated_depsgraph_get()
    P=pts(o)
    if not P: return
    z0=min(p.z for p in P); low=[p for p in P if p.z<z0+0.01][::max(1,len([p for p in P if p.z<z0+0.01])//25)]
    own={m.name for m in G.hier(o)}; gap=None
    for p in low:
        s=Vector((p.x,p.y,p.z+0.002))
        for _ in range(6):
            h,l,n,i,ob,mw=bpy.context.scene.ray_cast(D,s,Vector((0,0,-1)),distance=3)
            if not h: break
            if ob.name in own: s=l-Vector((0,0,0.0005)); continue
            g=p.z-l.z; gap=g if gap is None else min(gap,g); break
    if gap is not None and abs(gap)>0.001:
        o.location.z-=gap-0.0005; R['settled'][o.name]=round(gap,3)
cart=bpy.data.objects['Workshop - Tool Cart']; chest=bpy.data.objects['Workshop - Tool Chest']
# ---- 3 tools: laid flat, on the bench and on the cart tray ---------------------------
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - Extra ') and 'Shelf' not in o.name]: G.remove_tree(o.name)
def surface(o):
    P_=pts(o); zt=max(p.z for p in P_); topv=[p for p in P_ if p.z>zt-0.03]
    c=sum(topv,Vector())/len(topv)
    return c, max(abs((p-c).dot(tan)) for p in topv), max(abs((p-c).dot(rad)) for p in topv)
bench=bpy.data.objects['Workshop - Workbench']
def axes(o):
    b=math.radians(o.get('wall_bearing',C)); r_=Vector((math.cos(b),math.sin(b),0)); return r_,Vector((-r_.y,r_.x,0))
rad,tan=axes(bench)
bc,bht,bhr=surface(bench); btop=top_of(bench,bc)
cart=bpy.data.objects['Workshop - Tool Cart']; CP=pts(cart); cc0=sum(CP,Vector())/len(CP)
ctop=top_of(cart,cc0)
# cart tray: extent of the cart at tray height
rad,tan=axes(cart)
tray=[p for p in CP if abs(p.z-ctop)<0.06]; cc=sum(tray,Vector())/len(tray)
cht=max(abs((p-cc).dot(tan)) for p in tray)-0.08; chr_=max(abs((p-cc).dot(rad)) for p in tray)-0.08
R['bench_top']={'half_t':round(bht,2),'half_r':round(bhr,2),'z':round(btop,3)}; R['cart_tray']={'half_t':round(cht,2),'half_r':round(chr_,2),'z':round(ctop,3)}
def lay_flat(root):
    """Turn a tool so its thinnest dimension is vertical (lying down as it would be set down)."""
    bpy.context.view_layer.update()
    P_=pts(root); c=sum(P_,Vector())/len(P_)
    ex=[max(p[i] for p in P_)-min(p[i] for p in P_) for i in range(3)]
    k=min(range(3),key=lambda i:ex[i])
    if k==2: return
    Rm=Matrix.Rotation(math.pi/2,4,'Y' if k==0 else 'X')
    T=Matrix.Translation(c); root.matrix_world=T@Rm@T.inverted()@root.matrix_world
def put(model,label,where,ft,fr,yaw=0.0,flat=True,name=None):
    global rad,tan
    rad,tan=axes(cart if where=='cart' else bench)
    if where=='bench': base,ht,hr,z=bc,bht-0.10,bhr-0.08,btop
    elif where=='cart': base,ht,hr,z=cc,cht,chr_,ctop
    elif where=='benchlow':
        BVl=pts(bench); low=[q for q in BVl if LD+0.15<q.z<LD+0.25]
        base,ht,hr,z=bc,bht-0.15,bhr-0.12,(max(q.z for q in low) if low else LD+0.21)
    else: base,ht,hr,z=bc,1.0,1.0,LD
    yaw0=math.atan2(rad.y,rad.x)+math.pi/2
    p=base+tan*ft*ht+rad*fr*hr
    nm=name or 'Workshop - Extra %s'%label
    if name and bpy.data.objects.get(name):
        root=bpy.data.objects[name]
        root.rotation_euler=(0,0,yaw0+yaw)
        bpy.context.view_layer.update(); P_=pts(root); c_=sum(P_,Vector())/len(P_)
        root.location+=Vector((p.x-c_.x,p.y-c_.y,0))
    else:
        root=L.place(model,nm,(p.x,p.y,z+0.02),yaw=yaw0+yaw,col=col)
    if flat: lay_flat(root)
    bpy.context.view_layer.update(); P_=pts(root); c_=sum(P_,Vector())/len(P_)
    root.location+=Vector((p.x-c_.x,p.y-c_.y,z+0.01-min(q.z for q in P_)))
    R['placed'].append(root.name); return root
# the red toolbox sits at one end of the cart tray
rad,tan=axes(cart)
HP=pts(chest); hc=sum(HP,Vector())/len(HP)
ht_=max(abs((p-hc).dot(tan)) for p in HP); hr_=max(abs((p-hc).dot(rad)) for p in HP)
inner_t=cht+0.08-0.04; inner_r=chr_+0.08-0.04
k=min(1.0,inner_t/ht_,inner_r/hr_)
if k<1.0:
    T=Matrix.Translation(hc); chest.matrix_world=T@Matrix.Scale(k,4)@T.inverted()@chest.matrix_world
    bpy.context.view_layer.update(); HP=pts(chest); hc=sum(HP,Vector())/len(HP)
chest.location+=Vector((cc.x-hc.x,cc.y-hc.y,ctop+0.001-min(p.z for p in HP)))
R['chest_scale']=round(k,3)
# bench: vice at the left end, plane, drill, hammer, hand drill, pipe wrench, hacksaw, tape
put(None,'','bench',-0.40,0.30,1.2,False,'Workshop - Hand Plane')
put(None,'','bench',0.55,0.25,0.3,True,'Workshop - Drill')
put(None,'','bench',0.15,-0.45,-0.2,True,'Workshop - Hammer')
put(None,'','bench',0.85,-0.35,0.0,False,'Workshop - Tape Measure')
put('vintage_hand_drill','Hand Drill','bench',-0.20,-0.40,0.4)
put('pipe_wrench','Pipe Wrench','bench',0.40,-0.55,0.2)
put('rusted_hacksaw','Hacksaw','bench',-0.10,0.45,0.05)
# the rest of the tools on the bench too
put(None,'','bench',-0.20,0.45,0.3,True,'Workshop - Pliers')
put(None,'','bench',0.30,0.45,-0.4,True,'Workshop - Screwdrivers')
put(None,'','bench',0.62,-0.05,0.1,True,'Workshop - Combination Wrench')
put('adjustable_wrench','Adjustable Wrench','bench',0.85,0.35,-0.3)
put('tongue_groove_pliers','Groove Pliers','bench',0.10,-0.10,0.9)
put('flathead_screwdriver','Flathead Screwdriver','bench',0.40,0.05,1.4)
put('wooden_hammer_01','Mallet','bench',-0.45,-0.10,-0.6)
# sledgehammer and crowbar on the bench's lower shelf
put('sledgehammer_01','Sledgehammer','benchlow',-0.35,0.0,0.0)
put('crowbar_01','Crowbar','benchlow',0.40,0.0,0.0)
bpy.context.view_layer.update()
# boxes and toolboxes on the steel shelving
for k in (1,2):
    sh=bpy.data.objects.get('Workshop - Steel Shelving %d'%k)
    if sh is None: continue
    if not sh: continue
    rad,tan=axes(sh); yaw0=math.atan2(rad.y,rad.x)+math.pi/2
    SP=pts(sh); sc_=sum(SP,Vector())/len(SP)
    for j,(model,z,dt) in enumerate((('cardboard_box_01',0.50,-0.18),('metal_toolbox',0.50,0.20),
                                      ('cardboard_box_01',1.02,0.05),('cardboard_box_01',1.55,-0.15))):
        b_=L.place(model,'Workshop - Extra Shelf %d-%d'%(k,j),tuple(sc_+tan*dt),yaw=yaw0+0.1*j,col=col); bpy.context.view_layer.update(); b_.location.z+=LD+z-min(q.z for q in pts(b_))
bpy.context.view_layer.update()
# ---- 4 settle everything in the workshop --------------------------------------------
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - ')
          and o.name not in ('Workshop - Workbench','Workshop - Tool Cart') and 'Shelving' not in o.name]:
    settle(o)
bpy.context.view_layer.update()
json.dump(R,open(ROOT+'recovery_review/workshop_dress.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('DRESS OK bench',R['bench_top'],'cart',R['cart_tray'],'placed',len(R['placed']))
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - ')]:
    P_=pts(o)
    if P_: print('WSZ %-40s base %.3f above deck %.2f'%(o.name[:40],min(p.z for p in P_),min(p.z for p in P_)-LD))
