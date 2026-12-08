"""Issue #24: 'Central hub needs coat racks and coats, footwear on the ground near by, bicycles,
skateboards, boogie boards.' A mudroom corner on the lower hub's 315-degree span (under/around the family
photo wall): coat trees with coats and Poly Haven rubber boots by both doors, two bicycles leaning on the
wall under the photos, and a board rack with boogie boards and skateboards. Procedural except the boots
(CC0). Re-runnable."""
import bpy, math, sys, random
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
random.seed(315)
col=bpy.data.collections.get('Lower Deck - Hub') or bpy.data.collections.new('Lower Deck - Hub')
if col.name not in [c.name for c in bpy.context.scene.collection.children_recursive]:
    bpy.context.scene.collection.children.link(col)
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Hub - ')]: G.remove_tree(o.name)
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def P(a,r,z=LD): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def wall_r(a,z=LD+0.6):
    h,l,n,i,ob,_=sc.ray_cast(dg,P(a,11.5,z),Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0)),distance=3.5)
    return math.hypot(l.x-CX,l.y-CY) if h else 13.62
def tube(mesh, path, radius, mat, seg=10):
    before=mesh._begin(); rings=[]
    for i,p in enumerate(path):
        t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(t.z)<0.9 else Vector((1,0,0))
        u=t.cross(a).normalized(); v=t.cross(u).normalized()
        rings.append([mesh.bm.verts.new(p+(u*math.cos(2*math.pi*k/seg)+v*math.sin(2*math.pi*k/seg))*radius) for k in range(seg)])
    for a_,b_ in zip(rings,rings[1:]):
        for k in range(seg):
            j=(k+1)%seg
            try: mesh.bm.faces.new((a_[k],b_[k],b_[j],a_[j]))
            except ValueError: pass
    for cap,rev in ((rings[0],True),(rings[-1],False)):
        try: mesh.bm.faces.new(tuple(reversed(cap)) if rev else tuple(cap))
        except ValueError: pass
    return mesh._finish(before, mat)
def ring(c,u,v,R,n=36): return [c+(u*math.cos(2*math.pi*k/n)+v*math.sin(2*math.pi*k/n))*R for k in range(n+1)]
mats={
 'oak':L.solid_mat('Hub - Oiled Oak',(0.35,0.2,0.09,1),roughness=0.45),
 'blk':L.solid_mat('Hub - Satin Black Steel',(0.02,0.02,0.022,1),roughness=0.35,metallic=0.8),
 'tyre':L.solid_mat('Hub - Tyre Rubber',(0.012,0.012,0.012,1),roughness=0.7),
 'alu':L.solid_mat('Hub - Brushed Alloy',(0.72,0.72,0.74,1),roughness=0.3,metallic=1.0),
 'frameA':L.solid_mat('Hub - Bike Frame Teal',(0.02,0.25,0.25,1),roughness=0.3,coat=0.6),
 'frameB':L.solid_mat('Hub - Bike Frame Cream',(0.8,0.72,0.55,1),roughness=0.3,coat=0.6),
 'saddle':L.solid_mat('Hub - Saddle Leather',(0.18,0.09,0.04,1),roughness=0.5),
 'coat1':L.solid_mat('Hub - Wool Coat Camel',(0.45,0.3,0.16,1),roughness=0.85),
 'coat2':L.solid_mat('Hub - Rain Jacket Navy',(0.02,0.04,0.12,1),roughness=0.4),
 'coat3':L.solid_mat('Hub - Parka Olive',(0.12,0.14,0.07,1),roughness=0.8),
 'coat4':L.solid_mat('Hub - Wool Coat Charcoal',(0.05,0.05,0.055,1),roughness=0.85),
 'bb1':L.solid_mat('Hub - Boogie Board Coral',(0.8,0.2,0.12,1),roughness=0.35),
 'bb2':L.solid_mat('Hub - Boogie Board Aqua',(0.05,0.55,0.6,1),roughness=0.35),
 'bb3':L.solid_mat('Hub - Boogie Board Sun',(0.85,0.62,0.05,1),roughness=0.35),
 'grip':L.solid_mat('Hub - Grip Tape',(0.03,0.03,0.03,1),roughness=0.95),
 'wheel':L.solid_mat('Hub - Skate Wheel',(0.85,0.82,0.7,1),roughness=0.45),
}
SPAN=315.0
# ---- bicycles leaning on the wall under the photos -------------------------------------------------
def bicycle(name,a_c,frame_mat):
    rw=wall_r(a_c); radv=Vector((math.cos(math.radians(a_c)),math.sin(math.radians(a_c)),0)); tan=Vector((-radv.y,radv.x,0))
    base=P(a_c,rw-0.26)                                  # bike plane 0.26 m off the wall
    m=L.Mesh(name); WB=1.04; R=0.34
    rear=base-tan*WB/2+Vector((0,0,R)); front=base+tan*WB/2+Vector((0,0,R))
    for c in (rear,front):
        tube(m,ring(c,tan,Vector((0,0,1)),R,40),0.018,mats['tyre'],8)
        tube(m,ring(c,tan,Vector((0,0,1)),R-0.03,40),0.008,mats['alu'],6)
        for k in range(16):
            t=2*math.pi*k/16; tube(m,[c,c+(tan*math.cos(t)+Vector((0,0,1))*math.sin(t))*(R-0.03)],0.0018,mats['alu'],4)
        m.cylinder(0.03,0.07,(c.x,c.y,c.z),mats['alu'],segments=16)
    bb=base+Vector((0,0,0.30)); seat=base-tan*0.18+Vector((0,0,0.80)); head=base+tan*0.36+Vector((0,0,0.78))
    for a_,b_ in ((bb,seat),(seat,head),(bb,head),(bb,rear),(seat,rear),(head,front)):
        tube(m,[a_,b_],0.018,frame_mat,10)
    tube(m,[seat,seat+Vector((0,0,0.1))],0.012,mats['alu'],8)
    m.box((0.11,0.26,0.05),((seat+Vector((0,0,0.13))).to_tuple()),mats['saddle'],yaw=math.atan2(tan.y,tan.x)-math.pi/2)
    hb=head+Vector((0,0,0.1)); tube(m,[head,hb],0.014,mats['alu'],8)
    tube(m,[hb-radv*0.28,hb+radv*0.28],0.011,mats['blk'],8)
    tube(m,[bb-radv*0.08,bb+radv*0.08],0.02,mats['blk'],8)
    m.build(col,uv_scale=1.0,smooth_angle=40)
    o=bpy.data.objects[name]
    # lean 6 degrees into the wall about the tyre contact line
    piv=base; ax=tan
    o.matrix_world=Matrix.Translation(piv)@Matrix.Rotation(math.radians(6),4,ax)@Matrix.Translation(-piv)@o.matrix_world
bicycle('Hub - Bicycle 1',SPAN-3.2,mats['frameA'])
bicycle('Hub - Bicycle 2',SPAN+3.2,mats['frameB'])
# ---- coat trees with coats, boots beside -------------------------------------------------------------
def coat_tree(name,a_c):
    rw=wall_r(a_c); c=P(a_c,rw-0.45); m=L.Mesh(name)
    m.cylinder(0.2,0.03,(c.x,c.y,LD+0.015),mats['blk'],segments=32)
    m.cylinder(0.018,1.78,(c.x,c.y,LD+0.9),mats['oak'],segments=16)
    coats=[]
    for k in range(6):
        t=math.radians(60*k+15); d=Vector((math.cos(t),math.sin(t),0))
        s=Vector((c.x,c.y,LD+1.62)); e=s+d*0.16+Vector((0,0,0.1))
        tube(m,[s,s+d*0.08+Vector((0,0,0.02)),e],0.008,mats['blk'],6)
        if k%2==0: coats.append((e,d))
    m.build(col,uv_scale=1.0,smooth_angle=40)
    cm=L.Mesh(name+' Coats')
    for (e,d),mk in zip(coats,random.sample(['coat1','coat2','coat3','coat4'],3)):
        top=e+d*0.02-Vector((0,0,0.05)); length=random.uniform(0.85,1.05)
        # a hung coat: tapered, slightly flattened column
        before=cm._begin(); rings=[]
        side=Vector((-d.y,d.x,0))
        for i in range(9):
            z=i/8; w=0.10+0.12*math.sin(min(1,z*3)*math.pi/2)+0.04*z; dep=0.07+0.05*min(1,z*2)
            cc=top-Vector((0,0,length*z))+d*dep*0.9
            rings.append([cm.bm.verts.new(cc+side*w*math.cos(2*math.pi*k/14)+d*dep*math.sin(2*math.pi*k/14)) for k in range(14)])
        for a_,b_ in zip(rings,rings[1:]):
            for k in range(14):
                j=(k+1)%14; cm.bm.faces.new((a_[k],b_[k],b_[j],a_[j]))
        cm.bm.faces.new(tuple(reversed(rings[0]))); cm.bm.faces.new(tuple(rings[-1]))
        cm._finish(before,mats[mk])
    cm.build(col,uv_scale=1.0,smooth_angle=50)
    boots=L.place('rubber_boots',name+' Boots',(c.x,c.y,LD),col=col)
    radv=Vector((math.cos(math.radians(a_c)),math.sin(math.radians(a_c)),0)); tan=Vector((-radv.y,radv.x,0))
    bpy.context.view_layer.update()
    V=[mm.matrix_world@v.co for mm in G.hier(boots) if mm.type=='MESH' for v in mm.data.vertices]
    bc=sum(V,Vector())/len(V); tgt=c+tan*(0.42 if a_c<SPAN else -0.42)
    boots.location+=Vector((tgt.x-bc.x,tgt.y-bc.y,LD-min(v.z for v in V)))
coat_tree('Hub - Coat Tree 1',SPAN-15.5)
coat_tree('Hub - Coat Tree 2',SPAN+15.5)
# ---- board rack: boogie boards + skateboards --------------------------------------------------------
a_r=SPAN+11.0; rw=wall_r(a_r); radv=Vector((math.cos(math.radians(a_r)),math.sin(math.radians(a_r)),0)); tan=Vector((-radv.y,radv.x,0))
m=L.Mesh('Hub - Board Rack'); base=P(a_r,rw-0.22)
yaw=math.atan2(tan.y,tan.x)
m.box((0.30,1.3,0.06),(base.x,base.y,LD+0.03),mats['oak'],yaw=yaw-math.pi/2)                # floor tray
for dt in (-0.62,0.62):
    q=base+tan*dt; m.box((0.04,0.3,0.9),(q.x,q.y,LD+0.45),mats['oak'],yaw=yaw-math.pi/2)
m.build(col,uv_scale=1.0,smooth_angle=30)
bm_=L.Mesh('Hub - Boogie Boards')
for k,(dt,mk) in enumerate(((-0.34,'bb1'),(0.0,'bb2'),(0.34,'bb3'))):
    q=base+tan*dt+radv*0.02
    bm_.box((0.05,0.52,1.02),(q.x,q.y,LD+0.06+0.51),mats[mk],yaw=yaw-math.pi/2,bevel=0.02)
bm_.build(col,uv_scale=1.0,smooth_angle=30)
o=bpy.data.objects['Hub - Boogie Boards']
o.matrix_world=Matrix.Translation(base+Vector((0,0,0.06)))@Matrix.Rotation(math.radians(-10),4,tan)@Matrix.Translation(-(base+Vector((0,0,0.06))))@o.matrix_world
sk=L.Mesh('Hub - Skateboards')
for k,dt in enumerate((0.95,1.2)):
    q=P(a_r,rw-0.12)+tan*dt
    # deck standing on its tail against the wall
    up=Vector((0,0,1)).lerp(radv,0.18).normalized()
    c=q+up*0.40+Vector((0,0,0.02))
    sk.box((0.015,0.2,0.8),(c.x,c.y,c.z),mats['grip'],yaw=yaw-math.pi/2,bevel=0.008)
    for s_ in (-0.25,0.25):
        w=c+up*s_-radv*0.05
        for sd in (-0.08,0.08):
            ww=w+tan*sd; sk.cylinder(0.027,0.035,(ww.x,ww.y,ww.z),mats['wheel'],segments=16)
sk.build(col,uv_scale=1.0,smooth_angle=30)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('MUDROOM ok', [o.name for o in col.objects if o.parent is None][:20])
