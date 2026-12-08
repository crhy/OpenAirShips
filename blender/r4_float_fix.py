"""Round 4 floating/overlap pass (targeted fixes from the audit)."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def ob(n): return bpy.data.objects.get(n)
def upd(): bpy.context.view_layer.update()
R={}
def drop(name,dz,carry=()):
    o=ob(name)
    if not o: return
    o.location.z-=dz
    for c in carry:
        oc=ob(c)
        if oc: oc.location.z-=dz
    R[name]=round(-dz,3)
# sofas (+ their pillows) and small tabletop items down onto their supports
drop('Library - Main Sofa',0.1565,('Library - Pillows',)); drop('Lounge - Sofa',0.1155,('Lounge - Pillows',)); drop('Media - Main Sofa',0.1155,('Media - Pillows',))
for n,g in (('Library - Tea Set',0.1135),('Library - Chess Set',0.0455),('Dining - Centre Vase',0.0415),('Lounge - Tea',0.0345),
            ('Lounge - Coffee Table',0.0135),('Library - Arm Chair',0.0085),('Studio - 1967 Baldwin Bass',0.0085),('Media Lounge',0.0165),('Dining - Plant',0.0165)):
    drop(n,g)
for k in ('E1','E2','E3','E4','W1','W2','W3','W4'): drop('Dining - Chair %s'%k,0.0165)
# sunk items up
for n in ('Bathroom Aft - Calathea','Bathroom Forward - Calathea','Library - Calathea','Lounge - Flowers'):
    o=ob(n)
    if o: upd(); o.location.z+=LD-min(p.z for p in pts(o)); R[n]='to floor'
for n,dz in (('Lounge - Gamepad',0.024),('Dining - Cake',0.019)):
    o=ob(n)
    if o: o.location.z+=dz; R[n]=dz
# salon flowers into the vase mouth
fl,vs=ob('Salon - Flowers'),ob('Salon - Flowers Vase')
if fl and vs:
    upd(); vt=max(p.z for p in pts(vs)); fl.location.z+=vt-0.12-min(p.z for p in pts(fl)); R['Salon - Flowers']='into vase'
# library horse + vase: on top of their bookcases (they were stranded when the bookcases moved)
for item,case,f in (('Library - Horse','Lower Deck - Library Bookcase West',0.35),('Library - Vase','Lower Deck - Library Bookcase East',0.35)):
    o,c=ob(item),ob(case)
    if not (o and c): continue
    upd(); CV=pts(c); top=max(p.z for p in CV); cc=sum(CV,Vector())/len(CV)
    # along the bookcase's long axis
    sxx=sum((p.x-cc.x)**2 for p in CV); syy=sum((p.y-cc.y)**2 for p in CV); sxy=sum((p.x-cc.x)*(p.y-cc.y) for p in CV)
    a=0.5*math.atan2(2*sxy,sxx-syy); ax=Vector((math.cos(a),math.sin(a),0)); L_=max((p-cc).dot(ax) for p in CV)
    tgt=cc+ax*L_*f; V=pts(o); oc=sum(V,Vector())/len(V)
    o.location+=Vector((tgt.x-oc.x,tgt.y-oc.y,top+0.001-min(p.z for p in V))); R[item]='top of bookcase'
# vice T-handle: put it back on the vice using the template's own part-to-frame relationship
vf=next((m for m in G.hier(ob('Workshop - Bench Vice')) if 'bench_vice_frame' in m.name),None) if ob('Workshop - Bench Vice') else None
for part in ('bench_vice_bar','bench_vice_clamp'):
    if not vf: break
    mine=next((m for m in G.hier(ob('Workshop - Bench Vice')) if m.name.endswith(part)),None)
    tf=bpy.data.objects.get('bench_vice_frame'); tp=bpy.data.objects.get(part)
    if not (mine and tf and tp): continue
    upd(); W=vf.matrix_world@tf.matrix_world.inverted()@tp.matrix_world
    root=ob('Workshop - Bench Vice'); mine.parent=root; mine.parent_type='OBJECT'; mine.parent_bone=''
    for md in [md for md in mine.modifiers if md.type=='ARMATURE']: mine.modifiers.remove(md)
    mine.matrix_parent_inverse=Matrix.Identity(4); mine.matrix_world=W; R['vice '+part]='rebased on frame'
# chess chair out of the TV, pachira out of the chess chair
def push_apart(mover, fixed, step=0.02, maxn=40, horizontal=True):
    m,f=ob(mover),ob(fixed)
    if not (m and f): return
    def bvh(o):
        V=[];F=[]
        for mm in G.hier(o):
            if mm.type!='MESH': continue
            b=len(V); V+=[mm.matrix_world@v.co for v in mm.data.vertices]; F+=[[b+i for i in p.vertices] for p in mm.data.polygons]
        return BVHTree.FromPolygons(V,F),V
    for k in range(maxn):
        upd(); Bm,Vm=bvh(m); Bf,Vf=bvh(f)
        if not Bm.overlap(Bf): break
        d=sum(Vm,Vector())/len(Vm)-sum(Vf,Vector())/len(Vf); d.z=0; d.normalize(); m.location+=d*step
    R['push '+mover]=round(k*step,2)
push_apart('Library - Plant East','Library - Chess Chair West')
push_apart('Library - Chess Chair West','Lower Deck - Library Giant Television')
push_apart('Workshop - Steel Shelving 2','Airship - Complete Exterior',step=0.01,maxn=12) if False else None
# workshop: sledgehammer lies along the bench on the lower shelf; pipe wrench forward from the wall
bench=ob('Workshop - Workbench')
if bench:
    b=math.radians(bench.get('wall_bearing',337.5)); rad=Vector((math.cos(b),math.sin(b),0)); tan=Vector((-rad.y,rad.x,0))
    for n in ('Workshop - Extra Sledgehammer','Workshop - Extra Crowbar'):
        o=ob(n)
        if not o: continue
        upd(); V=pts(o); c=sum(V,Vector())/len(V)
        sxx=sum((p.x-c.x)**2 for p in V); syy=sum((p.y-c.y)**2 for p in V); sxy=sum((p.x-c.x)*(p.y-c.y) for p in V)
        a=0.5*math.atan2(2*sxy,sxx-syy); turn=math.atan2(tan.y,tan.x)-a
        T=Matrix.Translation(c); o.matrix_world=T@Matrix.Rotation(turn,4,'Z')@T.inverted()@o.matrix_world
        upd(); BV=pts(bench); bc=sum(BV,Vector())/len(BV); V=pts(o); c=sum(V,Vector())/len(V)
        o.location+=rad*((bc-c).dot(rad)+0.05)
        R[n]='along the bench'
    o=ob('Workshop - Extra Pipe Wrench')
    if o: o.location+=rad*0.22; R['pipe wrench']='forward 0.22'
# salon: chairs spread, side tables centred between each pair
for i,dt in ((1,-2.30),(2,-0.70),(3,0.70),(4,2.30)):
    o=ob('Salon - Lounge Chair %d'%i)
    if not o: continue
    rug=ob('Main Floor - Arrival Carpet'); RV=pts(rug); rc=sum(RV,Vector())/len(RV)
    ra=math.atan2(rc.y-CY,rc.x-CX); out=Vector((math.cos(ra),math.sin(ra),0)); tn=Vector((-out.y,out.x,0))
    upd(); V=pts(o); c=sum(V,Vector())/len(V); tgt=rc+out*0.85+tn*dt
    o.location+=Vector((tgt.x-c.x,tgt.y-c.y,0))
for lab,dt in (('Tea',-1.50),('Wine',1.50)):
    tb=ob('Salon - Side Table %s'%lab)
    if not tb: continue
    upd(); V=pts(tb); c=sum(V,Vector())/len(V); tgt=rc+out*1.05+tn*dt; d=Vector((tgt.x-c.x,tgt.y-c.y,0))
    tb.location+=d
    for n in (['Salon - Tea Service'] if lab=='Tea' else ['Salon - Wine','Salon - Goblets']):
        oo=ob(n)
        if oo: oo.location+=d
# plants off the hull, second shelving off the pipe
ex=ob('Airship - Complete Exterior'); ew=ex.matrix_world
def hull_overlap(o):
    upd(); V=pts(o); lo=Vector([min(p[i] for p in V)-0.1 for i in range(3)]); hi=Vector([max(p[i] for p in V)+0.1 for i in range(3)])
    Vs=[];Fs=[];idx={}
    for p in ex.data.polygons:
        c=ew@p.center
        if all(lo[i]<c[i]<hi[i] for i in range(3)):
            f=[]
            for vi in p.vertices:
                if vi not in idx: idx[vi]=len(Vs); Vs.append(ew@ex.data.vertices[vi].co)
                f.append(idx[vi])
            Fs.append(f)
    if not Fs: return None
    H=BVHTree.FromPolygons(Vs,Fs); mv=[];mf=[]
    for mm in G.hier(o):
        if mm.type!='MESH': continue
        b=len(mv); mv+=[mm.matrix_world@v.co for v in mm.data.vertices]; mf+=[[b+i for i in p.vertices] for p in mm.data.polygons]
    return H if H.overlap(BVHTree.FromPolygons(mv,mf)) else None
for n in ('Lounge - Plant','Bathroom Aft - Plant','Bathroom Forward - Plant','Workshop - Steel Shelving 2'):
    o=ob(n)
    if not o: continue
    k=0
    while k<20:
        H=hull_overlap(o)
        if H is None: break
        V=pts(o); c=sum(V,Vector())/len(V); loc,nrm,i_,dist=H.find_nearest(c)
        d=Vector((c.x-loc.x,c.y-loc.y,0)); d=d.normalized() if d.length>1e-4 else Vector((CX-c.x,CY-c.y,0)).normalized()
        o.location+=d*0.02; k+=1
    R['hull '+n]=round(k*0.02,2)
upd()
json.dump(R,open(ROOT+'recovery_review/r4_float_fix.json','w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('R4FIX',json.dumps(R))
