"""Issue #25 round C.
 a) lower deck: ONE continuous ceiling (r 9.70 -> hull) 10 mm under the hull ceiling; the old infill/slit
    infill (2-4 mm z-fighting layers with cracks along the pipe walls) removed outside the stair ring and
    the inner-ring infill dropped to -12.340 so nothing is coplanar
 b) library bookcases: slide away from the pipe until the carcass no longer intersects the pipe skirt
 c) theater screen shows a Wailau valley photo (emissive)"""
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320; ZC=-12.344; R0=9.70
sc=bpy.context.scene; R={}
def rr(v): return math.hypot(v.x-CX,v.y-CY)
hull=bpy.data.objects['Airship - Complete Exterior']
# ---- a) ceiling
if 'Lower Deck - Continuous Ceiling' not in bpy.data.objects:
    dg=bpy.context.evaluated_depsgraph_get()
    hide=[o for o in bpy.data.objects if o.type=='MESH' and o!=hull and o.visible_get()]
    for o in hide: o.hide_viewport=True
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
    NA=1440; rout=[]
    for k in range(NA):
        a=2*math.pi*k/NA; d=Vector((math.cos(a),math.sin(a),0))
        h,l,n,i,ob,_=sc.ray_cast(dg,Vector((CX,CY,ZC))+d*27.0,d,distance=6)
        rout.append(rr(l)+0.004 if h else 29.45)
    for o in hide: o.hide_viewport=False
    bpy.context.view_layer.update()
    rings=[R0]+[R0+(29.0-R0)*t/24 for t in range(1,24)]
    bm=bmesh.new(); V=[]
    for k in range(NA):
        a=2*math.pi*k/NA; ca,sa=math.cos(a),math.sin(a); row=[]
        for r in rings+[rout[k]]:
            row.append(bm.verts.new((CX+r*ca,CY+r*sa,ZC)))
        V.append(row)
    for k in range(NA):
        A=V[k]; B=V[(k+1)%NA]
        for j in range(len(A)-1):
            bm.faces.new((A[j],B[j],B[j+1],A[j+1]))   # winding -> normal down
    bm.normal_update(); bm.faces.ensure_lookup_table()
    if bm.faces[0].normal.z>0:
        for f in bm.faces: f.normal_flip()
    me=bpy.data.meshes.new('Lower Deck - Continuous Ceiling'); bm.to_mesh(me); bm.free()
    # planar UVs (metres) so any texture scale is uniform
    uv=me.uv_layers.new(name='UVMap')
    for l in me.loops: v=me.vertices[l.vertex_index].co; uv.data[l.index].uv=(v.x,v.y)
    me.materials.append(bpy.data.materials['Ceiling - Gloss White'])
    ob=bpy.data.objects.new('Lower Deck - Continuous Ceiling',me)
    bpy.data.objects['Lower Deck - Ceiling Infill'].users_collection[0].objects.link(ob)
    R['ceiling faces']=len(me.polygons); R['rout']=(round(min(rout),3),round(max(rout),3))
    # old layers
    inf=bpy.data.objects['Lower Deck - Ceiling Infill']; mw=inf.matrix_world
    bm=bmesh.new(); bm.from_mesh(inf.data)
    dead=[f for f in bm.faces if rr(mw@f.calc_center_median())>R0-0.02]
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(inf.data); bm.free()
    inf.location.z+=(-12.340)-(-12.332); R['infill faces kept (stair ring)']=len(inf.data.polygons)
    s=bpy.data.objects.get('Lower Deck - Ceiling Slit Infill')
    if s: bpy.data.objects.remove(s); R['slit infill']='removed'
# ---- b) bookcases vs pipe skirt
def wbvh(o):
    dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); me=ev.to_mesh(); mw=o.matrix_world
    t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return t
hm=hull.matrix_world; HV=[hm@v.co for v in hull.data.vertices]
hb=BVHTree.FromPolygons(HV,[list(p.vertices) for p in hull.data.polygons if -15.45<(hm@p.center).z<-12.2 and 13<rr(hm@p.center)<30])
for n in ('Lower Deck - Library Bookcase West','Lower Deck - Library Bookcase East'):
    bc=bpy.data.objects[n]
    riders=[bpy.data.objects.get(x) for x in (n+' Books','Library - Bust','Library - Horse','Library - Vase')]
    def cen(o):
        P=[o.matrix_world@Vector(c) for c in o.bound_box]; return sum(P,Vector())/8
    riders=[o for o in riders if o and (cen(o)-cen(bc)).length<5]
    c=cen(bc); a=math.atan2(c.y-CY,c.x-CX)
    pipe=270.0 if 'West' in n else 315.0
    away=Vector((-math.sin(a),math.cos(a),0))*(1 if math.degrees(a)%360>pipe else -1)
    moved=0.0
    for k in range(40):
        bpy.context.view_layer.update()
        if not hb.overlap(wbvh(bc)): break
        for o in [bc]+riders: o.location+=away*0.02
        moved+=0.02
    R['bookcase '+n]=round(moved,2)
# ---- c) theater screen image
tv=bpy.data.objects['Lower Deck - Library Giant Television']
if 'Theater - Wailau Screen' not in bpy.data.materials:
    m=bpy.data.materials.new('Theater - Wailau Screen'); m.use_nodes=True; nt=m.node_tree
    bs=nt.nodes['Principled BSDF']; tx=nt.nodes.new('ShaderNodeTexImage')
    tx.image=bpy.data.images.load(ROOT+'textures/theater_wailau.jpg'); tx.image.pack()
    nt.links.new(tx.outputs['Color'],bs.inputs['Base Color']); nt.links.new(tx.outputs['Color'],bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value=3.0; bs.inputs['Roughness'].default_value=0.6
    tv.data.materials.append(m)
    mi=list(tv.data.materials).index(m); mw=tv.matrix_world; R3=mw.to_3x3()
    pi=[i for i,s in enumerate(tv.material_slots) if s.material and s.material.name=='LD - Projection Screen'][0]
    fs=[p for p in tv.data.polygons if p.material_index==pi]
    tc=sum((mw@p.center for p in fs),Vector())/len(fs)
    front=[p for p in fs if (R3@p.normal).normalized().dot(Vector((CX-tc.x,CY-tc.y,0)).normalized())>0.5]
    ang=lambda v: math.atan2(v.y-CY,v.x-CX)
    a_ref=ang(tc)
    W={}
    for p in front:
        for li in p.loop_indices:
            v=mw@tv.data.vertices[tv.data.loops[li].vertex_index].co
            W[li]=(((ang(v)-a_ref+math.pi)%(2*math.pi))-math.pi, v.z)
    a0=min(t[0] for t in W.values()); a1=max(t[0] for t in W.values()); z0=min(t[1] for t in W.values()); z1=max(t[1] for t in W.values())
    uv=tv.data.uv_layers[0]
    # facing the screen from the room, larger bearing is on the viewer's right
    for li,(a,z) in W.items(): uv.data[li].uv=((a-a0)/(a1-a0),(z-z0)/(z1-z0))
    for p in front: p.material_index=mi
    R['screen faces']=len(front); R['screen size']=(round((a1-a0)*rr(tc),2),round(z1-z0,2))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25C',R)
import bpy, bmesh, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}
tv=bpy.data.objects['Lower Deck - Library Giant Television']; mw=tv.matrix_world
mats=[s.material.name if s.material else '' for s in tv.material_slots]
wi=mats.index('Theater - Wailau Screen'); pi=mats.index('LD - Projection Screen')
A=[]
for p in tv.data.polygons:
    if p.material_index in (wi,pi):
        for v in p.vertices:
            w=mw@tv.data.vertices[v].co; A.append(math.atan2(w.y-CY,w.x-CX))
    if p.material_index==wi: p.material_index=pi
ac=math.atan2(sum(math.sin(a) for a in A),sum(math.cos(a) for a in A))
rel=[((a-ac+math.pi)%(2*math.pi))-math.pi for a in A]; a0,a1=min(rel),max(rel)
m=bpy.data.materials['Theater - Wailau Screen']
tx=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'][0]
img=bpy.data.images.load(ROOT+'textures/theater_wailau_wide.jpg'); img.pack(); tx.image=img
m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.0
ob=bpy.data.objects.get('Theater - Wailau Screen')
if ob: bpy.data.objects.remove(ob)
RS=24.06; Z0,Z1=-14.63,-12.47; N=64
bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap'); cols=[]
for k in range(N+1):
    a=ac+a0+(a1-a0)*k/N; cols.append((bm.verts.new((CX+RS*math.cos(a),CY+RS*math.sin(a),Z0)),bm.verts.new((CX+RS*math.cos(a),CY+RS*math.sin(a),Z1)),k/N))
for k in range(N):
    b0,t0,u0=cols[k]; b1,t1,u1=cols[k+1]
    f=bm.faces.new((b0,b1,t1,t0))
    # viewer inside the ring looks outward: bearing increases to the viewer's left -> u runs from a1 to a0
    for l,(u,v) in zip(f.loops,((1-u0,0),(1-u1,0),(1-u1,1),(1-u0,1))): l[uvl].uv=(u,v)
bm.normal_update()
c=Vector((CX,CY,0))
for f in bm.faces:
    cc=f.calc_center_median()
    if f.normal.dot(Vector((CX-cc.x,CY-cc.y,0)))<0: f.normal_flip()
me=bpy.data.meshes.new('Theater - Wailau Screen'); bm.to_mesh(me); bm.free(); me.materials.append(m)
ob=bpy.data.objects.new('Theater - Wailau Screen',me); tv.users_collection[0].objects.link(ob)
R['screen']=(round((a1-a0)*RS,2),Z1-Z0)
# books follow their bookcases (the Books empties were missed by the distance test)
for n,dist in (('Lower Deck - Library Bookcase West',0.46),('Lower Deck - Library Bookcase East',0.80)):
    bc=bpy.data.objects[n]; P=[bc.matrix_world@Vector(q) for q in bc.bound_box]; cc=sum(P,Vector())/8
    a=math.atan2(cc.y-CY,cc.x-CX); pipe=270.0 if 'West' in n else 315.0
    away=Vector((-math.sin(a),math.cos(a),0))*(1 if math.degrees(a)%360>pipe else -1)
    bk=bpy.data.objects[n+' Books']
    if not bk.get('i25c_moved'):
        bk.location+=away*dist; bk['i25c_moved']=True; R[bk.name]=dist
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25C2',R)
