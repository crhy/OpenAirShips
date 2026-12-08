"""Issue #25: 'The pool looks like a real safety hazard.' The raised lap pool (rim MF+1.10) gets safe
access at its lower-bearing end: five steps up to the rim with stainless handrails both sides, and a
chrome ladder into the water. Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; MF=-12.209; TOP=MF+1.10
A_END=59.5; R0,R1=26.45,27.75
col=bpy.data.collections['10 - Work Out Bay']
for n in ('Gym - Pool Steps','Gym - Pool Rails'): G.remove_tree(n)
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
stone=bpy.data.materials.get('Pool - Stone Coping') or L.solid_mat('Pool - Stone Coping',(0.8,0.78,0.72,1),roughness=0.6)
chrome=bpy.data.materials.get('Pool - Chrome') or L.solid_mat('Pool - Chrome',(0.85,0.86,0.88,1),roughness=0.08,metallic=1.0)
m=L.Mesh('Gym - Pool Steps')
RISE=TOP/5.0; RUN=0.30; rm=(R0+R1)/2
for k in range(5):
    a_hi=A_END-math.degrees(k*RUN/rm); a_lo=A_END-math.degrees((k+1)*RUN/rm)
    # step k: from the floor up to its tread height, running outward from the pool
    m.sector(a_lo,a_hi,R0,R1,MF,TOP-k*RISE,stone,step_deg=0.25)
m.build(col,uv_scale=1.0,smooth_angle=30)
def tube(mesh,path,r_,mat,seg=12):
    before=mesh._begin(); rings=[]
    for i,p in enumerate(path):
        t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        a=Vector((0,0,1)) if abs(t.z)<0.9 else Vector((1,0,0))
        u=t.cross(a).normalized(); v=t.cross(u).normalized()
        rings.append([mesh.bm.verts.new(p+(u*math.cos(2*math.pi*q/seg)+v*math.sin(2*math.pi*q/seg))*r_) for q in range(seg)])
    for a_,b_ in zip(rings,rings[1:]):
        for q in range(seg):
            j=(q+1)%seg; mesh.bm.faces.new((a_[q],b_[q],b_[j],a_[j]))
    mesh.bm.faces.new(tuple(reversed(rings[0]))); mesh.bm.faces.new(tuple(rings[-1]))
    return mesh._finish(before,mat)
m=L.Mesh('Gym - Pool Rails')
a_bot=A_END-math.degrees(5*RUN/rm)
for r in (R0+0.06,R1-0.06):
    lo=P(a_bot-0.3,r,MF); hi=P(A_END+0.4,r,TOP)
    rail=[P(a_bot-0.3,r,MF+0.95),P(A_END,r,TOP+0.95),P(A_END+1.2,r,TOP+0.95)]
    tube(m,rail,0.022,chrome)
    for a_,z_ in ((a_bot-0.3,MF),(A_END-math.degrees(2.5*RUN/rm),TOP-2.5*RISE),(A_END+0.5,TOP)):
        tube(m,[P(a_,r,z_),P(a_,r,z_+0.95 if a_<A_END else TOP+0.95-z_+z_)],0.018,chrome)
# ladder into the water just inside the end wall
a_l=A_END+1.3
for r in (rm-0.25,rm+0.25):
    tube(m,[P(a_l,r,TOP+0.75),P(a_l,r,TOP+0.85),P(a_l+0.6,r,TOP+0.85),P(a_l+0.6,r,MF+0.2)],0.02,chrome)
for k in range(4):
    z=MF+0.35+k*0.22
    tube(m,[P(a_l+0.6,rm-0.25,z),P(a_l+0.6,rm+0.25,z)],0.016,chrome)
m.build(col,uv_scale=1.0,smooth_angle=40)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('POOL steps from',round(a_bot,2),'to',A_END)
