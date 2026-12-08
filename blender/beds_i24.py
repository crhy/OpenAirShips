"""Issue #24 'Still need new bed ... models' + round 1 'bed to one side, seating area to the other side'.
Bedroom One + Master Suite: Bed FORSSA (Sketchfab, CC-BY); Bedroom Two: twin-over-twin bunk bed (CC-BY).
Each bed on the higher-bearing side, headboard to the inboard end so it faces the window, nightstands
either side; on the other side two modern armchairs and a side table facing the view.
Procedural 'Bedroom Build' stand-ins removed. Re-runnable."""
import bpy, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def front_dir(root):
    P_=pts(root); zs=sorted(p.z for p in P_); zhi=zs[int(len(zs)*0.92)]
    top=[p for p in P_ if p.z>=zhi]; c=sum(P_,Vector())/len(P_); t=sum(top,Vector())/len(top)
    d=Vector((c.x-t.x,c.y-t.y)); return (d.normalized() if d.length>0.02 else None), Vector((c.x,c.y))
def face(root,want):
    bpy.context.view_layer.update(); f,c=front_dir(root)
    if f is None: return
    a=math.atan2(want.y,want.x)-math.atan2(f.y,f.x)
    T=Matrix.Translation((c.x,c.y,0)); root.matrix_world=T@Matrix.Rotation(a,4,'Z')@T.inverted()@root.matrix_world
def drop(root,z):
    bpy.context.view_layer.update(); root.location.z+=z-min(p.z for p in pts(root))
def moveto(root,p):
    bpy.context.view_layer.update(); V=pts(root); c=sum(V,Vector())/len(V)
    root.location+=Vector((p.x-c.x,p.y-c.y,0))
def extent_along(root,d):
    V=pts(root); c=sum(V,Vector())/len(V); return max((v-c).dot(d) for v in V)-min((v-c).dot(d) for v in V)
ROOMS=[('Bedroom One','Bedroom One',67.5,LD,13.72,'bed_forssa.glb','Bed FORSSA by leonardgraylar (Sketchfab), CC-BY-4.0'),
       ('Bedroom Two','Bedroom Two',247.5,LD,13.72,'twin_over_twin_bunk_bed.glb','Twin Over Twin Bunk Bed by XaaH (Sketchfab), CC-BY-4.0'),
       ('Master Suite','01 - Master Suite',22.5,MF,21.8,'bed_forssa.glb','Bed FORSSA by leonardgraylar (Sketchfab), CC-BY-4.0')]
R={}
for tag,colname,bay,Z,r_head,glb,credit in ROOMS:
    col=bpy.data.collections[colname]
    for nm in [o.name for o in col.objects if o.parent is None and (o.name.endswith('Bedroom Build') or o.name.startswith(tag+' - Bed') or o.name.startswith(tag+' - Nightstand') or o.name.startswith(tag+' - Armchair') or o.name.startswith(tag+' - Side Table'))]:
        G.remove_tree(nm)
    out=Vector((math.cos(math.radians(bay)),math.sin(math.radians(bay)),0))
    # bed: higher-bearing side of the bay, headboard inboard, foot to the window
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/'+glb,None,tag+' - Bed',col,credit)
    long_=max(ext.x,ext.y)
    s=2.15/long_ if 'forssa' in glb else 2.05/long_
    root.matrix_world=root.matrix_world@Matrix.Scale(s,4)
    face(root,out.xy)
    a_bed=bay+7.5 if Z==LD else bay+6.0
    L_=extent_along(root,out); W_=extent_along(root,Vector((-out.y,out.x,0)))
    centre=P(a_bed,r_head+L_/2)
    moveto(root,centre); drop(root,Z)
    # true bed footprint (ignore anything below mattress height), then snap the headboard to r_head
    tan=Vector((-math.sin(math.radians(a_bed)),math.cos(math.radians(a_bed)),0))
    radb=Vector((math.cos(math.radians(a_bed)),math.sin(math.radians(a_bed)),0))
    bpy.context.view_layer.update()
    BV=[v for v in pts(root) if v.z>Z+0.30]
    hb=min(math.hypot(v.x-CX,v.y-CY) for v in BV)
    root.location+=radb*(r_head+0.02-hb)
    bpy.context.view_layer.update()
    BV=[v for v in pts(root) if v.z>Z+0.30]; bc=sum(BV,Vector())/len(BV)
    W_=max((v-bc).dot(tan) for v in BV)-min((v-bc).dot(tan) for v in BV)
    L_=max((v-bc).dot(radb) for v in BV)-min((v-bc).dot(radb) for v in BV)
    for k,sd in enumerate((-1,1)):
        p=P(a_bed,r_head+0.26)+tan*sd*(W_/2+0.30)
        ns=L.place('ClassicNightstand_01',tag+' - Nightstand %d'%(k+1),(p.x,p.y,Z),col=col)
        face(ns,radb.xy); moveto(ns,p); drop(ns,Z)
    # seating on the other side, facing the view
    a_seat=bay-8.5
    rs=r_head+3.6
    rad_s=Vector((math.cos(math.radians(a_seat)),math.sin(math.radians(a_seat)),0)); tan_s=Vector((-rad_s.y,rad_s.x,0))
    focus=P(a_seat,rs+6.0)
    for k,dt in enumerate((-0.62,0.62)):
        p=P(a_seat,rs)+tan_s*dt
        ch=L.place('modern_arm_chair_01',tag+' - Armchair %d'%(k+1),(p.x,p.y,Z),col=col)
        face(ch,(focus-p).xy.normalized()); moveto(ch,p); drop(ch,Z)
    p=P(a_seat,rs+0.15)
    tb=L.place('side_table_01',tag+' - Side Table',(p.x,p.y,Z),col=col); moveto(tb,p); drop(tb,Z)
    R[tag]={'bed_scale':round(s,3),'bed_len':round(L_,2),'bed_w':round(W_,2),'bed_a':a_bed,'seat_a':a_seat}
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BEDS',R)
