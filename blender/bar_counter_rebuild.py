"""Upper bar counter rebuilt clean (rhY #25: 'the bar is worse than ever' - shard-like strips).
The bar runs ALONG the west side of the 270 deg thrust pipe, so the counter is built in the pipe's frame:
for each station s along the pipe axis, cast toward the pipe (perpendicular to the axis) at counter
height, put the back edge 3 cm into the pipe skin and the front edge `depth` out; depth eases to zero over
the last 0.6 m at each end so the slab dies smoothly into the pipe. One closed solid, flat top, plus a
thin LED strip under the front edge."""
import bpy, bmesh, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
TOP=-11.15; TH=0.05; DEPTH=0.55; EASE=0.6
sc=bpy.context.scene
def build(name, led_name, phi_deg, side, s0, s1):
    old=bpy.data.objects[name]; led=bpy.data.objects[led_name]
    mat=old.material_slots[0].material; lmat=led.material_slots[0].material; col=old.users_collection[0]
    for o in (old,led): o.hide_viewport=True
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    phi=math.radians(phi_deg); u=Vector((math.cos(phi),math.sin(phi),0)); n=Vector((-math.sin(phi),math.cos(phi),0))*side
    C=Vector((CX,CY,0)); st=[]
    s=s0
    while s<=s1+1e-6:
        o=C+u*s-n*3.0; o.z=TOP-0.02
        h,l,nn,i,ob,_=sc.ray_cast(dg,o,n,distance=4.0)
        if h and ob.name=='Airship - Complete Exterior': st.append((s,l.copy()))
        s+=0.05
    # keep the longest contiguous run
    runs=[];cur=[]
    for k,(s,p) in enumerate(st):
        if cur and s-cur[-1][0]>0.051: runs.append(cur); cur=[]
        cur.append((s,p))
    if cur: runs.append(cur)
    st=max(runs,key=len); L=st[-1][0]-st[0][0]
    bm=bmesh.new(); rings=[]; lrings=[]
    for s,p in st:
        d=min(s-st[0][0],st[-1][0]-s); t=min(1.0,d/EASE); e=0.5-0.5*math.cos(math.pi*t)
        dep=0.04+(DEPTH-0.04)*e
        back=p+n*0.03; front=p-n*dep
        rings.append([bm.verts.new((q.x,q.y,z)) for q,z in ((back,TOP-TH),(front,TOP-TH),(front,TOP),(back,TOP))])
    for a,b in zip(rings,rings[1:]):
        for k in range(4):
            j=(k+1)%4; bm.faces.new((a[k],b[k],b[j],a[j]))
    bm.faces.new(tuple(reversed(rings[0]))); bm.faces.new(tuple(rings[-1]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=False
    # LED strip: 2 cm tall, just behind the front edge, under the slab, only where the slab is deep
    bm=bmesh.new(); prev=None
    for s,p in st:
        d=min(s-st[0][0],st[-1][0]-s)
        if d<EASE: prev=None; continue
        f=p-n*(DEPTH-0.04)
        r=[bm.verts.new((q.x,q.y,z)) for q,z in ((f,TOP-TH-0.001),(f+n*0.02,TOP-TH-0.001))]
        if prev: bm.faces.new((prev[0],r[0],r[1],prev[1]))
        prev=r
    lme=bpy.data.meshes.new(led_name); bm.to_mesh(lme); bm.free()
    for o,m,mt in ((old,me,mat),(led,lme,lmat)):
        on=o.name; bpy.data.objects.remove(o)
        m.materials.append(mt); ob=bpy.data.objects.new(on,m); col.objects.link(ob)
        uv=m.uv_layers.new(name='UVMap')
        for l in m.loops: v=m.vertices[l.vertex_index].co; uv.data[l.index].uv=(v.x+v.z,v.y+v.z)
    return {'stations':len(st),'length':round(L,2),'s':(round(st[0][0],2),round(st[-1][0],2))}
R={'upper':build('Bar - Floating Counter','Bar - Counter LED',270.0,1,21.0,27.5)}
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BARCOUNTER',R)
