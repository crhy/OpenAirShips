"""Laundry / workshop bay, final layout (rhY: 'finish cleaning up the laundry room/workshop').
 core wall, one side of the door : washer + dryer pair, quartz folding counter over them on
                                   gloss end panels, gloss wall cabinet above
 core wall, other side          : steel shelving pair (workshop storage)
 centre                         : free-standing workbench + tools, tool chest and cart at its ends
 primitive folding table removed. Re-runnable."""
import bpy, math, sys, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; C=337.5; RW=13.62
col=bpy.data.collections['Laundry and Utility']
def P(a,r,z=0.0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
rad=Vector((math.cos(math.radians(C)),math.sin(math.radians(C)),0)); tan=Vector((-rad.y,rad.x,0))
def at(t,r,z=LD): return P(C,r,z)+tan*t
yaw_out=math.radians(C)                  # L.Mesh.box x-axis = depth, pointing outboard
G.remove_tree('Laundry - Folding Table')
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith(('Laundry - Washer','Laundry - Dryer','Laundry - Folding Counter','Laundry - Wall Cabinet'))]: G.remove_tree(o.name)
# washer + dryer: model front is local -y; back to the core wall, facing into the bay
D=0.76; H=0.98; T0=-2.42
NAMES=('Laundry - Washer 1','Laundry - Dryer 1','Laundry - Washer 2','Laundry - Dryer 2')
# all four on one straight line parallel to the counter, same heading, backs on one plane
roots=[]
for nm in NAMES:
    root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/washing_machine.glb',None,nm,col,
                            'Washing Machine by assetfactory (Sketchfab), Sketchfab Standard licence')
    roots.append((root,ext))
S=H/roots[0][1].z; W=roots[0][1].x*S; D=roots[0][1].y*S; GAP=0.012
for k,(root,ext) in enumerate(roots):
    t=T0+(k-1.5)*(W+GAP)
    back=at(t,RW+0.06)
    root.matrix_world=Matrix.Translation((back.x,back.y,LD))@Matrix.Rotation(math.radians(C+90),4,'Z')@Matrix.Scale(S,4)@Matrix.Translation((0,-ext.y/2,0))
W=W+GAP-0.02            # keep the joinery sizing below consistent with the real machine width
# built-in: end panels, quartz counter, wall cabinet
quartz=L.solid_mat('Laundry - White Quartz',(0.95,0.95,0.94,1),roughness=0.22,coat=0.3)
gloss=L.solid_mat('Laundry - Gloss White Joinery',(0.93,0.93,0.92,1),roughness=0.16,coat=0.6)
steel=L.solid_mat('Laundry - Brushed Steel Pull',(0.75,0.75,0.76,1),roughness=0.3,metallic=1.0)
span=4*(W+0.02)+0.08; dep=D+0.06
m=L.Mesh('Laundry - Folding Counter')
for s in (-1,1):
    q=at(T0+s*(span/2-0.015),RW+0.04+dep/2,LD+(H+0.02)/2)
    m.box((dep,0.03,H+0.02),(q.x,q.y,q.z),gloss,yaw=yaw_out,bevel=0.003)
q=at(T0,RW+0.04+dep/2+0.01,LD+H+0.02+0.015)
m.box((dep+0.02,span+0.02,0.03),(q.x,q.y,q.z),quartz,yaw=yaw_out,bevel=0.004)
m.build(col,uv_scale=1.0,smooth_angle=30)
m=L.Mesh('Laundry - Wall Cabinet')
cz=LD+1.62+0.36; q=at(T0,RW+0.04+0.18,cz)
m.box((0.36,span,0.72),(q.x,q.y,q.z),gloss,yaw=yaw_out,bevel=0.004)
for s in (-3,-1,1,3):
    q=at(T0+s*0.06+(s//abs(s))*(abs(s)-1)*0.33,RW+0.04+0.365,LD+1.62+0.08)
    m.box((0.02,0.012,0.14),(q.x,q.y,q.z),steel,yaw=yaw_out)
m.build(col,uv_scale=1.0,smooth_angle=30)
# workshop wall (other side of the door): shelving | workbench | shelving, backs to the core wall
bpy.context.view_layer.update()
def geo(o):
    V=[c.matrix_world@v.co for c in G.hier(o) if c.type=='MESH' for v in c.data.vertices]
    cen=sum(V,Vector())/len(V)
    return V,cen,max((v-cen).dot(tan) for v in V)-min((v-cen).dot(tan) for v in V),max((v-cen).dot(rad) for v in V)
def slide(o,t_centre,extra=()):
    V,cen,wt,dr=geo(o); tgt=at(t_centre,RW+0.03+dr)
    d=Vector((tgt.x-cen.x,tgt.y-cen.y,0)); o.location+=d
    for e in extra: e.location+=d
    return wt
# a proper workbench: 1.8 m butcher-block top at 0.92 m on black steel legs, lower shelf
wood=L.tex_mat('Workshop - Butcher Block','wood_table_001',scale=1.0)
blk=L.solid_mat('Workshop - Black Steel',(0.03,0.03,0.035,1),roughness=0.45,metallic=0.8)
old_b=bpy.data.objects.get('Workshop - Workbench')
if old_b is not None:
    G.remove_tree('Workshop - Workbench'); old_b=None
if old_b is None:
    BL,BD,BH=1.80,0.75,0.92
    m=L.Mesh('Workshop - Workbench'); c0=at(0.0,RW+0.03+BD/2)
    def bx(size,dt,dr,z,mat,bev=0.0):
        q=c0+tan*dt+rad*dr; m.box(size,(q.x,q.y,LD+z),mat,yaw=yaw_out,bevel=bev)
    bx((BD,BL,0.05),0,0,BH-0.025,wood,0.004)
    for st in (-1,1):
        for sr in (-1,1): bx((0.05,0.05,BH-0.05),st*(BL/2-0.06),sr*(BD/2-0.06),(BH-0.05)/2,blk)
        bx((BD-0.08,0.04,0.04),st*(BL/2-0.06),0,0.16,blk)
    for sr in (-1,1): bx((0.04,BL-0.08,0.04),0,sr*(BD/2-0.06),0.16,blk)
    bx((BD-0.10,BL-0.10,0.025),0,0,0.195,wood)
    m.build(col,uv_scale=1.0,smooth_angle=30)
bench=bpy.data.objects['Workshop - Workbench']
tools=[o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - ') and
       o.name not in ('Workshop - Workbench','Workshop - Tool Chest','Workshop - Tool Cart') and 'Shelving' not in o.name]
s1=bpy.data.objects['Workshop - Steel Shelving 1']; s2=bpy.data.objects['Workshop - Steel Shelving 2']
w1=geo(s1)[2]; wb=geo(bench)[2]; w2=geo(s2)[2]
t=0.95
slide(s1,t+w1/2); t+=w1+0.12
slide(bench,t+wb/2,tools); tb=t+wb/2; t+=wb+0.12
slide(s2,t+w2/2); t_end=t+w2
# tool chest and cart: cart parked just past the far shelving, clear of the bench front
o=bpy.data.objects['Workshop - Tool Cart']; V,cen,wt,dr=geo(o)
tgt=at(t_end-wt/2,RW+0.03+geo(s2)[3]*2+0.45+dr)
o.location+=Vector((tgt.x-cen.x,tgt.y-cen.y,0))
print('WORKSHOP run 0.95 ->',round(t_end,2),'m along the wall; bench centre',round(tb,2))
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('LAUNDRY OK')
