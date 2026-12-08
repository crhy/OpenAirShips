"""Upper bar shelves rebuilt clean in the pipe's own frame (they wrap the nose of the 270 deg thrust pipe).
Per shelf level: cast rays from the pipe axis outward to trace the pipe skin contour at that height,
resample it by arc length, back edge 3 cm into the skin, front edge at a constant depth that eases to
zero at both ends; continuous LED strip under the front edge. Bottles keep their heights; each is
checked for support afterwards."""
import bpy, bmesh, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
sc=bpy.context.scene
NAME='Bar - Wrapped Shelving'; LEDN='Bar - Shelf LED Strips'
with bpy.data.libraries.load(ROOT+'AirShip - Structural Complete.pre_i25c.blend') as (src,dst):
    dst.objects=['Bar - Wrapped Shelving']
_src=dst.objects[0]; _o=bpy.data.objects[NAME]; _o.data=_src.data; bpy.data.objects.remove(_src)
if LEDN in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[LEDN])
old=bpy.data.objects[NAME]; mats=[s.material for s in old.material_slots]; col=old.users_collection[0]
LEVELS=[(-10.749,0.182),(-10.329,0.182),(-9.909,0.182)]   # (top z, thickness)
AX=Vector((CX,CY-25.6,0))                                  # a point on the pipe axis, inside the housing
old.hide_viewport=True
for o in bpy.data.objects:
    if o.name.startswith(('Bar - Shelf Bottle','Bar - Shelf Glass')): o.hide_viewport=True
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def contour(z):
    P=[]
    for k in range(0,441):
        th=math.radians(60+k*0.5)                           # sweep from the east side, over the nose (+y is core side? no: nose is at +y) to the west
        d=Vector((math.cos(th),math.sin(th),0)); o=AX+d*3.5; o.z=z
        h,l,n,i,ob,_=sc.ray_cast(dg,o,-d,distance=3.5)
        if h and ob.name=='Airship - Complete Exterior': P.append((th,l.copy(),d))
    return P
def resample(P,step=0.04):
    out=[P[0]]; acc=0.0
    for a,b in zip(P,P[1:]):
        seg=(b[1]-a[1]).length
        if seg>0.5: break                                  # left the housing
        acc+=seg
        if acc>=step: out.append(b); acc=0.0
    return out
# bottles: where they stand (so the shelf covers them)
B=[]
for o in bpy.data.objects:
    if o.name.startswith(('Bar - Shelf Bottle','Bar - Shelf Glass')) and o.parent is None:
        P=[m.matrix_world@Vector(c) for m in [o]+list(o.children_recursive) if m.type=='MESH' for c in m.bound_box]
        c=sum(P,Vector())/len(P); B.append((o.name,Vector((c.x,c.y,min(p.z for p in P))),max((p-c).xy.length for p in P)))
bm=bmesh.new(); lbm=bmesh.new(); R={}
for top,th in LEVELS:
    z=top-th/2; P=contour(z)
    P=resample(P)
    bots=[b for b in B if abs(b[1].z-top)<0.03]
    # arc position of every contour sample; the shelf spans its bottles plus 0.45 m each side
    S=[0.0]
    for a,b in zip(P,P[1:]): S.append(S[-1]+(b[1]-a[1]).xy.length)
    def arc(c): return S[min(range(len(P)),key=lambda i:((c-P[i][1]).xy).length)]
    ba=[arc(c) for nm,c,rad in bots]
    lo,hi=max(0.0,min(ba)-0.45),min(S[-1],max(ba)+0.45)
    P=[p for p,sv in zip(P,S) if lo<=sv<=hi]
    need=0.26
    for nm,c,rad in bots:
        dmin=min(((c-p[1]).xy).length for p in P); need=max(need,dmin+rad+0.04)
    depth=min(need,0.45)
    L=sum((b[1]-a[1]).xy.length for a,b in zip(P,P[1:])); s=0.0; rings=[]; lr=[]
    for i,(t,p,d) in enumerate(P):
        if i: s+=(p-P[i-1][1]).xy.length
        e=min(1.0,min(s,L-s)/0.35); e=0.5-0.5*math.cos(math.pi*e)
        dep=0.03+(depth-0.03)*e
        back=p-d*0.03; front=p+d*dep
        rings.append([bm.verts.new((q.x,q.y,zz)) for q,zz in ((back,top-0.03),(front,top-0.03),(front,top),(back,top))])
        if e>0.99:
            f=p+d*(dep-0.05); lr.append([lbm.verts.new((q.x,q.y,top-0.031)) for q in (f,f+d*0.02)])
        else: lr.append(None)
    for a,b in zip(rings,rings[1:]):
        for k in range(4):
            j=(k+1)%4; bm.faces.new((a[k],b[k],b[j],a[j]))
    bm.faces.new(tuple(reversed(rings[0]))); bm.faces.new(tuple(rings[-1]))
    for a,b in zip(lr,lr[1:]):
        if a and b: lbm.faces.new((a[0],b[0],b[1],a[1]))
    R['shelf %.2f'%top]={'len':round(L,2),'depth':round(depth,2),'bottles':len(bots)}
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free(); me.materials.append(mats[0])
lme=bpy.data.meshes.new(LEDN); lbm.to_mesh(lme); lbm.free(); lme.materials.append(mats[1] if len(mats)>1 else mats[0])
bpy.data.objects.remove(old)
for nm,m in ((NAME,me),(LEDN,lme)):
    if nm in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[nm])
    uv=m.uv_layers.new(name='UVMap')
    for l in m.loops: v=m.vertices[l.vertex_index].co; uv.data[l.index].uv=(v.x+v.z,v.y+v.z)
    ob=bpy.data.objects.new(nm,m); col.objects.link(ob)
for o in bpy.data.objects:
    if o.name.startswith(('Bar - Shelf Bottle','Bar - Shelf Glass')): o.hide_viewport=False
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
sh=bpy.data.objects[NAME]; bad=[]
for nm,c,rad in B:
    h,l,n,i,ob,_=sc.ray_cast(dg,Vector((c.x,c.y,c.z+0.02)),Vector((0,0,-1)),distance=0.1)
    if not (h and ob==sh and abs(l.z-c.z)<0.01): bad.append(nm)
R['unsupported bottles']=bad
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BARSHELVES',R)
