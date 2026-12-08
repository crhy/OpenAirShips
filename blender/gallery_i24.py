"""Issue #24: 'move art into the lower level hub, like a gallery' + the family photo wall off the central
column (standing rule: nothing mounted on the column). The core wall's inner face round the lower hub
becomes a gallery: two works per 45-degree span between the bay doors at eye level (centre LD+1.62,
<=1.75 m tall, <=3.4 m wide), facing the centre; the family photos hang as one salon cluster on the
remaining span, each photo re-hung individually on the concave wall. Every spot is ray-checked for
solid wall. Re-runnable (original transforms kept in custom properties)."""
import bpy, bmesh, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; ZC=LD+1.62
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def wall_r(a,z=ZC):
    h,l,n,i,ob,_=sc.ray_cast(dg,P(a,11.5,z),Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0)),distance=3.5)
    return math.hypot(l.x-CX,l.y-CY) if h else None
arts=[o for o in bpy.data.objects if o.name.startswith('Art on Pipe Wall - ') and o.type=='MESH']
# restore originals on re-run
for o in arts:
    if 'i24_orig' in o: o.matrix_world=Matrix([list(r) for r in json.loads(o['i24_orig'])])
    else: o['i24_orig']=json.dumps([list(r) for r in o.matrix_world])
    o.hide_render=False; o.hide_viewport=False; o.hide_set(False)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def frame_info(o):
    mw=o.matrix_world
    img={i for i,m in enumerate(o.data.materials) if m and m.use_nodes and any(n.type=='TEX_IMAGE' and n.image for n in m.node_tree.nodes)}
    polys=[p for p in o.data.polygons if p.material_index in img] or list(o.data.polygons)
    big=max(polys,key=lambda p:p.area)
    n=(mw.to_3x3()@big.normal); n.z=0; n.normalize()
    V=[mw@v.co for v in o.data.vertices]; c=sum(V,Vector())/len(V)
    t=Vector((-n.y,n.x,0))
    w=max((v-c).dot(t) for v in V)-min((v-c).dot(t) for v in V)
    h=max(v.z for v in V)-min(v.z for v in V)
    zc=(max(v.z for v in V)+min(v.z for v in V))/2
    return n,Vector((c.x,c.y,zc)),w,h
# spans centred on the piers (45k); photos get the span at 315 (the family end, near the column's old wall)
spans=[45*k for k in range(8)]
photo_span=315
art_spans=[s for s in spans if s!=photo_span]
arts.sort(key=lambda o:o.name)
placed=[]; skipped=[]
slots=[]
for s in art_spans:
    slots+= [(s,-1),(s,1)]
for o,(s,side) in zip(arts,slots):
    n,c,w,h=frame_info(o)
    k=min(1.0,1.75/h,3.4/w)
    wn=w*k
    r_w=None; a=None
    off=math.degrees((wn/2+0.35)/13.6)
    a=s+side*off
    r_w=wall_r(a)
    ok=r_w is not None and all(abs((wall_r(a+d) or 0)-r_w)<0.08 for d in (-math.degrees(wn/2/13.6),math.degrees(wn/2/13.6)))
    if not ok: skipped.append((o.name,s,side)); continue
    sag=(wn*wn)/(8*r_w)
    target=P(a,r_w-0.035-sag,ZC)
    want=Vector((-math.cos(math.radians(a)),-math.sin(math.radians(a)),0))
    th=math.atan2(want.y,want.x)-math.atan2(n.y,n.x)
    M=Matrix.Translation(target)@Matrix.Rotation(th,4,'Z')@Matrix.Scale(k,4)@Matrix.Translation(-c)
    o.matrix_world=M@o.matrix_world
    placed.append((o.name.replace('Art on Pipe Wall - ',''),round(a,1),round(k,2)))
# ---- family photos off the column --------------------------------------------------------------------
pw=bpy.data.objects.get('Family Photograph Wall')
photo_groups=0
if pw:
    if 'i24_done' not in pw:
        mw=pw.matrix_world; inv=mw.inverted()
        bm=bmesh.new(); bm.from_mesh(pw.data); seen=set(); parts=[]
        for f0 in bm.faces:
            if f0.index in seen: continue
            q=[f0]; seen.add(f0.index); fs=[]
            while q:
                f=q.pop(); fs.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen: seen.add(g.index); q.append(g)
            vs=list({v for f in fs for v in f.verts}); W=[mw@v.co for v in vs]
            ang=[math.degrees(math.atan2(w.y-CY,w.x-CX)) for w in W]
            parts.append({'vs':vs,'a0':min(ang),'a1':max(ang),'z0':min(w.z for w in W),'z1':max(w.z for w in W)})
        # group overlapping parts (frame + mat + photo)
        groups=[]
        for p in sorted(parts,key=lambda p:-(p['a1']-p['a0'])*(p['z1']-p['z0'])):
            for g in groups:
                if p['a0']<g['a1'] and p['a1']>g['a0'] and p['z0']<g['z1'] and p['z1']>g['z0']:
                    g['vs']+=p['vs']; g['a0']=min(g['a0'],p['a0']); g['a1']=max(g['a1'],p['a1']); g['z0']=min(g['z0'],p['z0']); g['z1']=max(g['z1'],p['z1']); break
            else: groups.append(dict(p))
        a_mean=sum((g['a0']+g['a1'])/2 for g in groups)/len(groups)
        z_mean=sum((g['z0']+g['z1'])/2 for g in groups)/len(groups)
        r_old=7.94
        for g in groups:
            W=[mw@v.co for v in g['vs']]
            c=sum(W,Vector())/len(W)
            ac=(g['a0']+g['a1'])/2
            arc=math.radians(ac-a_mean)*r_old            # keep arc spacing, mirrored (now viewed from inside)
            a_new=photo_span-math.degrees(arc/13.6)
            rw=wall_r(a_new, ZC+((g['z0']+g['z1'])/2-z_mean)) or 13.62
            zc=ZC+((g['z0']+g['z1'])/2-z_mean)
            old_n=Vector((math.cos(math.radians(ac)),math.sin(math.radians(ac)),0))
            new_n=-Vector((math.cos(math.radians(a_new)),math.sin(math.radians(a_new)),0))
            th=math.atan2(new_n.y,new_n.x)-math.atan2(old_n.y,old_n.x)
            wg=max((w-c).dot(Vector((-old_n.y,old_n.x,0))) for w in W)-min((w-c).dot(Vector((-old_n.y,old_n.x,0))) for w in W)
            tgt=P(a_new,rw-0.03-wg*wg/(8*rw),zc)
            M=Matrix.Translation(tgt)@Matrix.Rotation(th,4,'Z')@Matrix.Translation(-c)
            for v in g['vs']: v.co=inv@(M@(mw@v.co))
        bm.to_mesh(pw.data); bm.free(); pw.data.update(); pw['i24_done']=True
        photo_groups=len(groups)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('GALLERY placed',len(placed),placed,'skipped',skipped,'photo groups',photo_groups)
