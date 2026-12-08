"""Issue #25: 'The swoop bar/tables along the thrust pipes should have a flat surface on top all the way to
the pipe.' Each bar's floating counter top slab: back-edge vertices extended to meet the pipe face, so the
top is one continuous flat surface from the front lip to the pipe. Run once (tagged)."""
import bpy, bmesh, math
from mathutils import Vector
from collections import defaultdict
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
sc=bpy.context.scene; R={}
def rr(v): return math.hypot(v.x-CX,v.y-CY)
for n in ('Bar - Floating Counter','Lower Bar - Floating Counter'):
    o=bpy.data.objects[n]
    if o.get('i25_topipe'): continue
    mw=o.matrix_world; inv=mw.inverted()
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
    ztop=max((mw@v.co).z for v in bm.verts)
    top=max((p for p in parts if abs(max((mw@v.co).z for v in p)-ztop)<0.01), key=len)
    W={v:mw@v.co for v in top}
    bins=defaultdict(list)
    for v in top: bins[round(math.degrees(math.atan2(W[v].y-CY,W[v].x-CX))/0.25)].append(v)
    moved=0
    for k,bv in bins.items():
        ar=math.radians(k*0.25); d=Vector((math.cos(ar),math.sin(ar),0))
        back=max(rr(W[v]) for v in bv); front=min(rr(W[v]) for v in bv)
        zm=sum(W[v].z for v in bv)/len(bv)
        h,l,nn,i,ob,_=sc.ray_cast(dg,Vector((CX,CY,zm))+d*(back+0.02),d,distance=2.5)
        if not (h and ob.name.startswith('Airship')): continue
        pr=rr(l)+0.02
        for v in bv:
            w=W[v]
            if rr(w)>back-0.02:
                s=pr/rr(w); w2=w.copy(); w2.x=CX+(w.x-CX)*s; w2.y=CY+(w.y-CY)*s; v.co=inv@w2; moved+=1
    bm.to_mesh(o.data); bm.free(); o.data.update(); o.hide_viewport=False; o['i25_topipe']=True
    R[n]=moved
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('TOPIPE',R)
