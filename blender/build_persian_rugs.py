"""Replace the flat-quad carpets and striped bar runners with real antique
Persian carpets (Met Open Access, CC0): 12 mm pile body with rolled edges,
wool fringe on both ends, colour + normal maps. Re-runnable."""
import bpy, bmesh, math, json, random
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
TEX=ROOT+'textures/persian_met/'
CX,CY=0.923723,0.925320
T=0.012; EDGE=0.004
ASPECT={k:v['aspect'] for k,v in json.load(open(TEX+'rugs.json')).items()}
RUGS={'Main Floor - Arrival Carpet':'446645','Main Floor - Dining Carpet':'446636',
      'Main Floor - Master Suite Carpet':'446642','Main Floor - Bar Lounge Carpet':'446954',
      'Main Floor - Media Lounge Carpet':'447526','Main Floor - Quiet Lounge Carpet':'446958',
      'Lower Deck - Lounge Carpet':'446957','Lower Deck - Library and Media Carpet':'447515',
      'Lower Deck - Bedroom One Carpet':'447514','Lower Deck - Bedroom Two Carpet':'446636'}
RUNNERS={'Bar - Persian Runner':['446646','446999'],'Lower Bar - Persian Runner':['446999','446646','446632']}
REP={'rugs':{}, 'runners':{}}
random.seed(11)

def img(p, noncolor=False):
    i=bpy.data.images.load(p, check_existing=True)
    if noncolor: i.colorspace_settings.name='Non-Color'
    return i
def rug_mat(oid):
    nm='Persian Rug - Met %s'%oid
    m=bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputMaterial'); b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    c=nt.nodes.new('ShaderNodeTexImage'); c.image=img(TEX+'rug_%s.jpg'%oid)
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=img(TEX+'rug_%s_nrm.png'%oid, True)
    nm_=nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value=0.55
    nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(n.outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value=1.0
    for k,v in (('Sheen Weight',0.18),('Sheen Roughness',0.9),('Specular IOR Level',0.0)):
        if k in b.inputs: b.inputs[k].default_value=v
    nt.links.new(b.outputs['BSDF'], o.inputs['Surface'])
    return m
def fringe_mat():
    m=bpy.data.materials.get('Persian Rug - Wool Fringe') or bpy.data.materials.new('Persian Rug - Wool Fringe')
    m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(0.80,0.75,0.64,1); b.inputs['Roughness'].default_value=0.8
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=0.4
    return m
FR=fringe_mat()

def build_piece(bm, uvl, cl, W, z0, fringe=True):
    """cl: list of (point2D, tangent2D) along the rug's long axis."""
    n=len(cl)
    def perp(t): return Vector((-t.y, t.x))
    half=W/2
    cross=[(-half-EDGE,0.0006,0.0),(-half-0.0015,T*0.7,0.0),(-half+0.002,T,0.002),
           (half-0.002,T,0.998),(half+0.0015,T*0.7,1.0),(half+EDGE,0.0006,1.0)]
    rings=[]
    L=sum((cl[i+1][0]-cl[i][0]).length for i in range(n-1)); acc=[0.0]
    for i in range(n-1): acc.append(acc[-1]+(cl[i+1][0]-cl[i][0]).length)
    def ring(p,t,v,low,push):
        q=p+t*push; out=[]
        for off,z,u in cross:
            zz=0.0006 if low else z
            out.append((bm.verts.new((q.x+perp(t).x*off, q.y+perp(t).y*off, z0+zz)),(u,v)))
        return out
    p0,t0=cl[0]; p1,t1=cl[-1]
    rings.append(ring(p0,t0,0.0,True,-EDGE))
    for i,(p,t) in enumerate(cl): rings.append(ring(p,t,acc[i]/L,False,0.0))
    rings.append(ring(p1,t1,1.0,True,EDGE))
    for a,b in zip(rings,rings[1:]):
        for k in range(len(cross)-1):
            f=bm.faces.new((a[k][0],a[k+1][0],b[k+1][0],b[k][0])); f.material_index=0; f.smooth=True
            for lp,(vv,uv) in zip(f.loops,(a[k],a[k+1],b[k+1],b[k])):
                lp[uvl].uv=uv
    if not fringe: return
    for (p,t,s) in ((p0,t0,-1.0),(p1,t1,1.0)):
        x=-half+0.012
        while x<=half-0.012:
            Lf=random.uniform(0.055,0.080); jit=random.uniform(-0.004,0.004)
            d=t*s; pp=perp(t)
            root=p+pp*x; mid=root+d*(Lf*0.45)+pp*jit*0.4; tip=root+d*Lf+pp*jit
            pts=[(root,T*0.55),(mid,0.0022),(tip,0.0012)]
            vs=[]
            for q,z in pts:
                vs.append((bm.verts.new((q.x-pp.x*0.0018,q.y-pp.y*0.0018,z0+z)),
                           bm.verts.new((q.x+pp.x*0.0018,q.y+pp.y*0.0018,z0+z))))
            for (a1,a2),(b1,b2) in zip(vs,vs[1:]):
                f=bm.faces.new((a1,a2,b2,b1)) if s>0 else bm.faces.new((a2,a1,b1,b2))
                f.material_index=1
                for lp in f.loops: lp[uvl].uv=(0.5,0.5)
            x+=0.0095

def new_obj(name, cols, bm, mat, props):
    bm.normal_update()
    if sum(f.normal.z*f.calc_area() for f in bm.faces if f.material_index==0 and abs(f.normal.z)>0.9)<0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat); me.materials.append(FR)
    ob=bpy.data.objects.new(name, me)
    for c in cols: c.objects.link(ob)
    for k,v in props.items(): ob[k]=v
    return ob

def floor_z(pts, guess, skip):
    dg=bpy.context.evaluated_depsgraph_get(); zs=[]
    for p in pts:
        o=Vector((p.x,p.y,guess+0.06))
        for _ in range(4):
            h,l,n,i,ob,mw=bpy.context.scene.ray_cast(dg,o,Vector((0,0,-1)),distance=0.4)
            if not h: break
            if ob.name in skip or 'Rug' in ob.name or 'Carpet' in ob.name or 'Runner' in ob.name:
                o=l-Vector((0,0,0.0005)); continue
            zs.append(round(l.z,4)); break
    return max(set(zs), key=zs.count) if zs else guess

# ---- strip the old 14 mm "Floor Under Rug" underlays: real rugs lie on the deck
REP['underlay_removed']={}
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    idx=[i for i,s in enumerate(o.material_slots) if s.material and s.material.name=='OP - Floor Under Rug']
    if not idx: continue
    bm=bmesh.new(); bm.from_mesh(o.data)
    dead=[f for f in bm.faces if f.material_index in idx]
    n=len(dead)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    left=len(bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
    REP['underlay_removed'][o.name]=n
    if left==0: bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()

# ---- bar runners: follow the brass foot rail, centred under the stools -------
runner_pts={}
def hier_pts(o):
    st=[o]; P=[]
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH': P+=[c.matrix_world@v.co for v in c.data.vertices]
    return P
for name, ids in RUNNERS.items():
    prefix=name.replace(' - Persian Runner','')
    rail=bpy.data.objects.get(prefix+' - Brass Foot Rail'); stools=bpy.data.objects.get(prefix+' - Stools')
    if rail is None or stools is None:
        # rail removed by design: keep the runners already laid along it
        keep=[o for o in bpy.data.objects if o.name.startswith(name) and 'met_object_id' in o.keys()]
        if keep:
            REP['runners'][name]={'pieces':[o.name for o in keep],'kept':True}
            for o in keep: runner_pts.setdefault(name,[]).extend(Vector((v.co.x,v.co.y)) for v in o.data.vertices[::40])
        continue
    prev=[o for o in bpy.data.objects if o.name.startswith(name) and 'met_object_id' in o.keys()]
    old=bpy.data.objects.get(name)
    cols=list((prev[0] if prev else old).users_collection) if (prev or old) else [rail.users_collection[0]]
    if old is not None and old not in prev: prev.append(old)
    for o in prev: bpy.data.objects.remove(o, do_unlink=True)
    RP=hier_pts(rail); z0=min(p.z for p in RP)
    # densify along the rail's edges (the tube mesh is sparse along its length)
    mw=rail.matrix_world; dense=[]
    for e in rail.data.edges:
        a_=mw@rail.data.vertices[e.vertices[0]].co; b_=mw@rail.data.vertices[e.vertices[1]].co
        if min(a_.z,b_.z)<z0+0.08: continue            # skip the floor brackets
        n_=max(1,int((a_-b_).length/0.02))
        dense+=[a_.lerp(b_,k/n_) for k in range(n_+1)]
    RP=dense or RP
    # order the rail into a polyline: bin to 4 cm, then nearest-neighbour chain
    bins={}
    for p in RP: bins.setdefault((round(p.x/0.04),round(p.y/0.04)),[]).append(Vector((p.x,p.y)))
    pts=[sum(v,Vector((0,0)))/len(v) for v in bins.values()]
    c=sum(pts,Vector((0,0)))/len(pts)
    # trace the rail like a pen: step 5 cm, re-centre on nearby rail points,
    # keep momentum so the path never doubles back across the tube
    start=max(pts,key=lambda q:(q-c).length)
    near=[q for q in pts if (q-start).length<0.35]
    d=(sum(near,Vector((0,0)))/len(near)-start)
    d=d.normalized() if d.length>1e-6 else (c-start).normalized()
    res=[start]; cur=start
    for _ in range(2000):
        cand=cur+d*0.05
        nb=[q for q in pts if (q-cand).length<0.10 and (q-cur).dot(d)>0.0]
        if not nb: break
        m=sum(nb,Vector((0,0)))/len(nb)
        step=m-cur
        if step.length<0.01: break
        nd=(d*0.75+step.normalized()*0.25).normalized()
        cur=cur+nd*0.05; d=nd; res.append(cur)
    for _ in range(6):
        res=[res[0]]+[(res[i-1]+res[i]*2+res[i+1])/4 for i in range(1,len(res)-1)]+[res[-1]]
    SP=hier_pts(stools); sc=sum((Vector((p.x,p.y)) for p in SP),Vector((0,0)))/len(SP)
    def tang(i): return (res[min(len(res)-1,i+1)]-res[max(0,i-1)]).normalized()
    mid=len(res)//2; nrm=Vector((-tang(mid).y,tang(mid).x))
    side=1.0 if (sc-res[mid]).dot(nrm)>0 else -1.0
    W=0.90; OFF=0.10+W/2
    path=[]
    for i,q in enumerate(res):
        t=tang(i); n=Vector((-t.y,t.x))*side
        path.append((q+n*OFF,t,n))
    dg=bpy.context.evaluated_depsgraph_get()
    def clear(q,n):
        for off in (-W/2-0.05,0.0,W/2+0.05):
            p=q+n*off; p3=Vector((p.x,p.y,z0+0.5))
            for _ in range(8):
                h,l,nn,i,ob,mw=bpy.context.scene.ray_cast(dg,p3,Vector((0,0,-1)),distance=1.0)
                if not h: return False
                if any(k in ob.name for k in ('Carpet','Rug','Runner','Stool','Chair',' | ','Foot Rail')): p3=l-Vector((0,0,0.0005)); continue
                if abs(l.z-z0)>0.012 or not ('Floor' in ob.name or 'Deck' in ob.name): return False
                break
        return True
    ok=[clear(q,n) for q,t,n in path]
    best=(0,-1); st=None
    for k,v in enumerate(ok+[False]):
        if v and st is None: st=k
        if not v and st is not None:
            if k-1-st>best[1]-best[0]: best=(st,k-1)
            st=None
    seg=path[best[0]+2:best[1]-1]
    if len(seg)<20: print('RUNNER NO FLOOR',name,''.join('#' if v else '.' for v in ok)); continue
    Ltot=0.05*(len(seg)-1); GAP=0.10; FR_L=0.05
    npc=max(1, round(Ltot/(W/0.42)))
    Lp=(Ltot-GAP*(npc-1))/npc
    per=int(round(Lp/0.05)); gp=int(round(GAP/0.05)); fr=int(round(FR_L/0.05))+1
    pieces=[]
    for k in range(npc):
        s0=k*(per+gp)+fr; s1=min(len(seg)-1, k*(per+gp)+per-fr)
        cl=[(seg[j][0],seg[j][1]) for j in range(s0,s1+1,2)]
        if len(cl)<2: continue
        oid=ids[k%len(ids)]
        pbm=bmesh.new(); puv=pbm.loops.layers.uv.new('UVMap')
        build_piece(pbm,puv,cl,W,z0)
        pn='%s %d'%(name,k+1) if npc>1 else name
        new_obj(pn, cols, pbm, rug_mat(oid), {'met_object_id':oid})
        pieces.append(pn)
    runner_pts[name]=[q for q,t,n in seg]
    REP['runners'][name]={'pieces':pieces,'width':W,'length':round(Ltot,2),'floor_z':round(z0,4),
                          'clear':''.join('#' if v else '.' for v in ok)}

def in_runner(p, margin=0.10):
    for pts in runner_pts.values():
        for q in pts[::2]:
            if (p-q).length<0.45+0.10+margin: return True
    return False

# ---- room carpets -------------------------------------------------------
for name, oid in RUGS.items():
    old=bpy.data.objects.get(name)
    if old is None: continue
    if 'foot' in old.keys(): foot=json.loads(old['foot'])
    else:
        vs=[old.matrix_world@v.co for v in old.data.vertices]
        if len(vs)!=4: print('SKIP',name,len(vs)); continue
        foot={'v':[[v.x,v.y] for v in vs],'z':vs[0].z}
    V=[Vector(v) for v in foot['v']]
    ctr=sum(V,Vector((0,0)))/4
    e1=V[1]-V[0]; e2=V[3]-V[0]
    if e1.length<e2.length: e1,e2=e2,e1
    Lq,Wq=e1.length,e2.length; ax=e1.normalized()
    a=ASPECT[oid]                           # short/long of the carpet itself
    lng=min(Lq, Wq/a); wid=lng*a
    cols=list(old.users_collection); bpy.data.objects.remove(old, do_unlink=True)
    # keep a clear 10 cm (plus fringe) to any bar runner
    for _ in range(40):
        pp=Vector((-ax.y,ax.x)); hits=False
        for i in range(-6,7):
            for j in range(-6,7):
                q=ctr+ax*(lng/2+0.09)*i/6+pp*(wid/2)*j/6
                if in_runner(q): hits=True; break
            if hits: break
        if not hits: break
        lng*=0.96; wid*=0.96
    z0=floor_z([ctr+ax*lng*0.3*i+Vector((-ax.y,ax.x))*wid*0.3*j for i in (-1,0,1) for j in (-1,0,1)], foot['z']-0.012, ())
    cl=[(ctr-ax*lng/2,ax),(ctr+ax*lng/2,ax)]
    bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap')
    build_piece(bm,uvl,cl,wid,z0)
    new_obj(name, cols, bm, rug_mat(oid), {'met_object_id':oid,'foot':json.dumps(foot)})
    REP['rugs'][name]={'met':oid,'size_m':[round(wid,2),round(lng,2)],'quad':[round(Wq,2),round(Lq,2)],'floor_z':z0}

bpy.context.view_layer.update()
json.dump(REP,open(ROOT+'recovery_review/persian_rugs.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('RUGS OK', json.dumps(REP))
