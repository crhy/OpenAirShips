"""Laundry / workshop bay (v3, rhY round 3: 'laundry off the wall', 'workbench not lined up,
overlapping, off the wall').
 laundry : four machines in one straight run tangent to the core wall at the run's centre;
           quartz counter, end panels and wall cabinet scribed to the curved wall; backsplash
 workshop: shelving | workbench | shelving, each stood flush to the wall at its own bearing
Re-runnable."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; C=337.5; RW=13.62
col=bpy.data.collections['Laundry and Utility']
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(('Laundry - Washer','Laundry - Dryer','Laundry - Folding','Laundry - Wall Cabinet','Laundry - Backsplash'))]:
    G.remove_tree(o.name)
G.remove_tree('Laundry - Folding Table')
# ---- laundry run --------------------------------------------------------------------
H=0.98; GAP=0.012; T0=-2.42
B0=C+math.degrees(T0/RW)                           # bearing of the run's centre on the wall
rad0=Vector((math.cos(math.radians(B0)),math.sin(math.radians(B0)),0)); tan0=Vector((-rad0.y,rad0.x,0))
def at0(t,r,z=LD): return P(B0,r)+tan0*t+Vector((0,0,z))
roots=[]
for nm in ('Laundry - Washer 1','Laundry - Dryer 1','Laundry - Washer 2','Laundry - Dryer 2'):
    roots.append(G.import_parts(ROOT+'assets/sketchfab/incoming/washing_machine.glb',None,nm,col,
                 'Washing Machine by assetfactory (Sketchfab), Sketchfab Standard licence'))
S=H/roots[0][1].z; W=roots[0][1].x*S; D=roots[0][1].y*S
BACK=RW+0.03
for k,(root,ext) in enumerate(roots):
    t=(k-1.5)*(W+GAP); b=at0(t,BACK)
    root.matrix_world=Matrix.Translation((b.x,b.y,LD))@Matrix.Rotation(math.radians(B0+90),4,'Z')@Matrix.Scale(S,4)@Matrix.Translation((0,-ext.y/2,0))
half=2*(W+GAP)+0.04                                 # half-length of the run incl. end panels
FRONT=BACK+D+0.03
def scribed(t0,t1,r_front,n=24,inset=0.004):
    """Plan polygon: straight front edge, back edge following the curved wall."""
    ptsl=[]
    for k in range(n+1):
        t=t0+(t1-t0)*k/n; q=at0(t,r_front); ptsl.append((q.x,q.y))
    for k in range(n,-1,-1):
        t=t0+(t1-t0)*k/n; q=at0(t,r_front)
        # walk back along -rad0 until we meet the wall circle
        d=Vector((q.x-CX,q.y-CY)); u=Vector((-rad0.x,-rad0.y))
        bq=d.dot(u); cq=d.length_squared-(RW+inset)**2
        s=-bq-math.sqrt(max(0,bq*bq-cq)); w=Vector((q.x,q.y))+u*s
        ptsl.append((w.x,w.y))
    return ptsl
quartz=L.solid_mat('Laundry - White Quartz',(0.95,0.95,0.94,1),roughness=0.22,coat=0.3)
gloss=L.solid_mat('Laundry - Gloss White Joinery',(0.93,0.93,0.92,1),roughness=0.16,coat=0.6)
steel=L.solid_mat('Laundry - Brushed Steel Pull',(0.75,0.75,0.76,1),roughness=0.3,metallic=1.0)
m=L.Mesh('Laundry - Folding Counter')
m.prism(scribed(-half,half,FRONT+0.02),LD+H+0.02,LD+H+0.05,quartz)
for s in (-1,1):
    t0,t1=(s*half-0.03,s*half) if s>0 else (-half,-half+0.03)
    m.prism(scribed(t0,t1,FRONT,n=2),LD,LD+H+0.02,gloss)
m.build(col,uv_scale=1.0,smooth_angle=30)
a_l=B0+math.degrees(-half/RW); a_r=B0+math.degrees(half/RW)
m=L.Mesh('Laundry - Backsplash'); m.sector(a_l,a_r,RW,RW+0.012,LD+H+0.05,LD+H+0.15,quartz); m.build(col,uv_scale=1.0,smooth_angle=30)
m=L.Mesh('Laundry - Wall Cabinet')
m.prism(scribed(-half,half,RW+0.36,n=24),LD+1.62,LD+2.34,gloss)
for s in (-3,-1,1,3):
    q=at0(s*0.06+(1 if s>0 else -1)*(abs(s)-1)*0.5*half/1.5,RW+0.365,LD+1.70)
    m.box((0.02,0.012,0.14),(q.x,q.y,q.z),steel,yaw=math.radians(B0))
m.build(col,uv_scale=1.0,smooth_angle=30)
# ---- workshop: each piece flush to the wall at its own bearing -----------------------
def stand_at(o, arc_centre):
    """Rotate o about its footprint centre to face out at bearing b, back touching the wall."""
    b=C+math.degrees(arc_centre/RW)
    V=pts(o); c=sum(V,Vector())/len(V)
    cur=o.get('wall_bearing',C)
    Rz=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(math.radians(b-cur),4,'Z')@Matrix.Translation((-c.x,-c.y,0))
    o.matrix_world=Rz@o.matrix_world; o['wall_bearing']=b
    bpy.context.view_layer.update()
    V=pts(o); c=sum(V,Vector())/len(V); rb=Vector((math.cos(math.radians(b)),math.sin(math.radians(b)),0))
    back=min((v-c).dot(rb) for v in V)
    tgt=P(b,RW+0.03)-rb*back
    o.location+=Vector((tgt.x-c.x,tgt.y-c.y,0))
    return b
def width_t(o):
    b=o.get('wall_bearing',C); tb=Vector((-math.sin(math.radians(b)),math.cos(math.radians(b)),0))
    V=pts(o); c=sum(V,Vector())/len(V)
    return max((v-c).dot(tb) for v in V)-min((v-c).dot(tb) for v in V)
s1=bpy.data.objects['Workshop - Steel Shelving 1']; s2=bpy.data.objects['Workshop - Steel Shelving 2']
bench=bpy.data.objects['Workshop - Workbench']
# pack from the door side; if the far shelving meets the thrust pipe, stand it at the laundry end instead
from mathutils.bvhtree import BVHTree
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
HV=[ew@v.co for v in ex.data.vertices]
def hits_hull(o):
    bpy.context.view_layer.update()
    V=pts(o); lo=Vector([min(p[i] for p in V)-0.15 for i in range(3)]); hi=Vector([max(p[i] for p in V)+0.15 for i in range(3)])
    Vs=[];Fs=[];idx={}
    for p in ex.data.polygons:
        if not any(all(lo[i]<HV[vi][i]<hi[i] for i in range(3)) for vi in p.vertices): continue
        f=[]
        for vi in p.vertices:
            if vi not in idx: idx[vi]=len(Vs); Vs.append(HV[vi])
            f.append(idx[vi])
        Fs.append(f)
    if not Fs: return False
    mv=[];mf=[]
    for m_ in G.hier(o):
        if m_.type!='MESH': continue
        b_=len(mv); mv+=[m_.matrix_world@v.co for v in m_.data.vertices]; mf+=[[b_+i for i in p.vertices] for p in m_.data.polygons]
    return bool(BVHTree.FromPolygons(Vs,Fs).overlap(BVHTree.FromPolygons(mv,mf)))
wood=L.tex_mat('Workshop - Butcher Block','wood_table_001',scale=1.0)
blk=L.solid_mat('Workshop - Black Steel',(0.03,0.03,0.035,1),roughness=0.45,metallic=0.8)
radC=Vector((math.cos(math.radians(C)),math.sin(math.radians(C)),0)); tanC=Vector((-radC.y,radC.x,0))
def at(t,r,z=LD): return P(C,r)+tanC*t+Vector((0,0,z))
tan,rad,yaw_out=tanC,radC,math.radians(C)
def build_bench(length):
    G.remove_tree('Workshop - Workbench')
    BL,BD,BH=length,0.75,0.92
    m=L.Mesh('Workshop - Workbench'); c0=at(0.0,RW+0.03+BD/2)
    def bx(size,dt,dr,z,mat,bev=0.0):
        q=c0+tan*dt+rad*dr; m.box(size,(q.x,q.y,LD+z),mat,yaw=yaw_out,bevel=bev)
    bx((BD,BL,0.05),0,0,BH-0.025,wood,0.004)
    for st_ in (-1,1):
        for sr in (-1,1): bx((0.05,0.05,BH-0.05),st_*(BL/2-0.06),sr*(BD/2-0.06),(BH-0.05)/2,blk)
        bx((BD-0.08,0.04,0.04),st_*(BL/2-0.06),0,0.16,blk)
    for sr in (-1,1): bx((0.04,BL-0.08,0.04),0,sr*(BD/2-0.06),0.16,blk)
    bx((BD-0.10,BL-0.10,0.025),0,0,0.195,wood)
    m.build(col,uv_scale=1.0,smooth_angle=30)
    o=bpy.data.objects['Workshop - Workbench']; o['wall_bearing']=C; return o
chosen=None
for order,blen in ((('s1','bench','s2'),1.8),(('s1','s2','bench'),1.8),(('s1','bench','s2'),1.5),(('s1','s2','bench'),1.5),(('s1','bench'),1.8),(('s1','bench'),1.5)):
    bench=build_bench(blen); items={'s1':s1,'s2':s2,'bench':bench}
    t=0.92
    for k in order:
        o=items[k]; w=width_t(o); stand_at(o,t+w/2); t+=w+0.05
    if all(not hits_hull(items[k]) for k in order):
        chosen=(order,blen); break
if chosen and 's2' not in chosen[0]:
    for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - Extra Shelf 2-')]: G.remove_tree(o.name)
    G.remove_tree('Workshop - Steel Shelving 2')
print('WORKSHOP LAYOUT',chosen)
cart=bpy.data.objects['Workshop - Tool Cart']
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LAUNDRY OK run bearing %.2f, wall run to %.2f m'%(B0,t))
