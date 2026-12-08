"""Issue #25 round B (from rhY's 2026-09-26 screenshots). Run once (tagged per step).
 a) upper kitchen: remove 'Kitchen Light Fittings' (linear bar reading as a floating bar over the sink)
 b) workshop: remove the short East pipe drink-rail fragment
 c) chess table + chairs back 0.6 m from the sill
 d) library bookcases: back off the pipe skirt until the carcass clears it from the floor up
 e) library: remove the wooden wall-treatment beams floating under the ceiling
 f) jacuzzis: tub shell sides + step blocks -> teak (no white shell showing through the cladding)
 g) lower-deck ceiling slit infill 6 mm below the hull ceiling (no z-fighting seams)
 h) bar shelves: restore the clean shelving, extend each shelf's back edge to meet the pipe and taper the
    front edge smoothly into the pipe over the last 0.6 m (no floating slivers)"""
import bpy, bmesh, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
sc=bpy.context.scene; R={}
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def cen(o): V=pts(o); return sum(V,Vector())/len(V)
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def tag(k):
    if sc.get('i25b_'+k): return False
    sc['i25b_'+k]=True; return True
if tag('a'):
    for n in ('Kitchen Light Fittings',):
        if n in bpy.data.objects: G.remove_tree(n); R['removed']=R.get('removed',[])+[n]
if tag('b'):
    if 'Laundry - Pipe Bar East' in bpy.data.objects: G.remove_tree('Laundry - Pipe Bar East'); R['removed']=R.get('removed',[])+['Laundry - Pipe Bar East']
if tag('c'):
    grp=[bpy.data.objects[n] for n in ('Library - Chess Table','Library - Chess Set','Library - Chess Chair East','Library - Chess Chair West')]
    c=cen(grp[0]); d=Vector((CX-c.x,CY-c.y,0)).normalized()
    for o in grp: o.location+=d*0.6
    R['chess']='0.6 m back'
# hull BVH near the lower deck for clearance tests
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
HV=[ew@v.co for v in ex.data.vertices]
hull=BVHTree.FromPolygons(HV,[list(p.vertices) for p in ex.data.polygons if abs((ew@p.center).z-LD)<3.5])
if tag('d'):
    for n in ('Lower Deck - Library Bookcase West','Lower Deck - Library Bookcase East'):
        bc=bpy.data.objects[n]; riders=[bpy.data.objects.get(n+' Books')]+[bpy.data.objects.get(x) for x in ('Library - Bust','Library - Horse','Library - Vase')]
        riders=[o for o in riders if o and (cen(o)-cen(bc)).length<5]
        c=cen(bc); a=math.atan2(c.y-CY,c.x-CX)
        pipe=270.0 if 'West' in n else 315.0
        away=Vector((-math.sin(a),math.cos(a),0))*(1 if math.degrees(a)%360>pipe else -1)
        moved=0.0
        for k in range(60):
            V=[v for v in pts(bc)[::3] if v.z>LD+0.003]
            if all(hull.find_nearest(v)[3]>0.015 for v in V): break
            for o in [bc]+riders: o.location+=away*0.02
            bpy.context.view_layer.update(); moved+=0.02
        R['bookcase back '+n]=round(moved,2)
if tag('e'):
    for n in ('Lower Deck - Library Wall Treatment',):
        if n in bpy.data.objects: G.remove_tree(n); R['removed']=R.get('removed',[])+[n]
if tag('f'):
    for label in ('Forward','Aft'):
        o=bpy.data.objects['Lower Deck - Bathroom %s Fittings'%label]; mw=o.matrix_world; R3=mw.to_3x3()
        mats=[s.material.name if s.material else '' for s in o.material_slots]
        ti=mats.index('Bath - Jacuzzi Teak Surround')
        liner=[i for i,m in enumerate(mats) if 'Jacuzzi Liner' in m]
        LV=[mw@o.data.vertices[v].co for p in o.data.polygons if p.material_index in liner for v in p.vertices]
        jc=sum(LV,Vector())/len(LV); rad=max(math.hypot(v.x-jc.x,v.y-jc.y) for v in LV)
        ztop=max(v.z for v in LV)
        k=0
        for p in o.data.polygons:
            c=mw@p.center; d=math.hypot(c.x-jc.x,c.y-jc.y); nz=(R3@p.normal).normalized().z
            if mats[p.material_index] in ('LD - Sanitary White','LD - Pale Marble') and d<rad+0.9 and c.z<ztop+0.15:
                if mats[p.material_index]=='LD - Sanitary White' and (abs(nz)>0.6 or d<rad+0.02): continue   # keep the white rim/top
                p.material_index=ti; k+=1
        R['jacuzzi '+label]=k
if tag('g'):
    o=bpy.data.objects.get('Lower Deck - Ceiling Slit Infill')
    if o: o.location.z-=0.006; R['slit infill']='-6mm'
if tag('h'):
    NAMES=['Bar - Wrapped Shelving','Lower Bar - Wrapped Shelving']
    with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_i25.blend') as (src,dst):
        dst.meshes=[bpy.data.objects[n].data.name for n in NAMES]
    for n,me in zip(NAMES,dst.meshes): bpy.data.objects[n].data=me
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for n in NAMES:
        o=bpy.data.objects[n]; mw=o.matrix_world; inv=mw.inverted()
        o.hide_viewport=True; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
        bm=bmesh.new(); bm.from_mesh(o.data); seen=set(); parts=[]
        for f0 in bm.faces:
            if f0.index in seen: continue
            q=[f0]; seen.add(f0.index); fs=[]
            while q:
                f=q.pop(); fs.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g.index not in seen: seen.add(g.index); q.append(g)
            parts.append(list({v for f in fs for v in f.verts}))
        moved=0
        for vs in parts:
            W={v:mw@v.co for v in vs}
            a_ref=math.degrees(math.atan2(W[vs[0]].y-CY,W[vs[0]].x-CX))
            A={v:a_ref+((math.degrees(math.atan2(W[v].y-CY,W[v].x-CX))-a_ref+180)%360-180) for v in vs}
            a0=min(A.values()); a1=max(A.values()); zm=sum(w.z for w in W.values())/len(W); rmean=sum(rr(w) for w in W.values())/len(W)
            if math.radians(a1-a0)*rmean<2.5: continue
            bins=defaultdict(list)
            for v in vs: bins[round(A[v]/0.25)].append(v)
            for k,bv in bins.items():
                a=k*0.25; ar=math.radians(a); d=Vector((math.cos(ar),math.sin(ar),0))
                back=max(rr(W[v]) for v in bv); front=min(rr(W[v]) for v in bv)
                # the pipe face along this bearing at the shelf height
                h,l,nn,i,ob,_=sc.ray_cast(dg,Vector((CX,CY,zm))+d*(front-0.05),d,distance=2.0)
                pipe_r=rr(l)+0.01 if (h and ob.name.startswith('Airship')) else back
                dist=min(a-a0,a1-a)*math.pi/180*rmean
                t=min(1.0,dist/0.6); e=0.5-0.5*math.cos(math.pi*t)
                for v in bv:
                    w=W[v]; r=rr(w)
                    if r>back-0.02: nr=pipe_r                                  # back edge meets the pipe
                    else: nr=pipe_r-(pipe_r-r)*e                               # front edge eases into the pipe
                    s=nr/r; w2=w.copy(); w2.x=CX+(w.x-CX)*s; w2.y=CY+(w.y-CY)*s
                    v.co=inv@w2; moved+=1
        bm.to_mesh(o.data); bm.free(); o.data.update(); o.hide_viewport=False
        R['bar '+n]=moved
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25B',R)
