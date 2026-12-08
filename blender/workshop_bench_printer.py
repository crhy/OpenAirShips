"""Issue #24: '3d printer on the bench in the garage/laundry area. Also bench should be longer now to
fill the space to the wall.' The bench keeps its shelving-side end and grows toward the far wall until
5 cm short of the hull; the 3D printer (Sketchfab, CC-BY) goes on the new stretch. Re-runnable."""
import bpy, math, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import interior_lib as L, glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; RW=13.62
col=bpy.data.collections['Laundry and Utility']
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
bench=bpy.data.objects['Workshop - Workbench']; s1=bpy.data.objects['Workshop - Steel Shelving 1']
b=bench.get('wall_bearing',337.5)
rad=Vector((math.cos(math.radians(b)),math.sin(math.radians(b)),0)); tan=Vector((-rad.y,rad.x,0))
V=pts(bench); c=sum(V,Vector())/len(V)
t_lo=min((v-c).dot(tan) for v in V); t_hi=max((v-c).dot(tan) for v in V)
S=sum(pts(s1),Vector())/len(pts(s1))
near_sign=1 if (S-c).dot(tan)>0 else -1                  # shelving side
near_end=c+tan*(t_hi if near_sign>0 else t_lo)
grow=-near_sign                                            # grow away from the shelving
# hull faces around the workshop
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
lo=c-Vector((4,4,1.2)); hi=c+Vector((4,4,1.5))
HV=[];HF=[];idx={}
for p in ex.data.polygons:
    q=ew@p.center
    if not all(lo[i]<q[i]<hi[i] for i in range(3)): continue
    f=[]
    for vi in p.vertices:
        if vi not in idx: idx[vi]=len(HV); HV.append(ew@ex.data.vertices[vi].co)
        f.append(idx[vi])
    HF.append(f)
hull=BVHTree.FromPolygons(HV,HF)
BD,BH=0.75,0.92
def clear_len(Lmax=4.0):
    """longest bench (from the near end) whose top/legs stay 5 cm off the hull"""
    L0=t_hi-t_lo; best=L0
    k=L0
    while k<=Lmax:
        ok=True
        for s in [x/10 for x in range(0,11)]:
            for dr in (-BD/2,0,BD/2):
                for z in (LD+0.10,LD+BH/2,LD+BH):
                    p=near_end+tan*grow*(k*s)+rad*dr; p.z=z
                    if hull.find_nearest(p)[3]<0.05: ok=False
        if not ok: break
        best=k; k+=0.05
    return best
newL=round(clear_len(),2)
oldL=round(t_hi-t_lo,2)
if newL>oldL+0.04:
    # rebuild the bench at the new length, near end fixed
    cen=near_end+tan*grow*(newL/2)
    G.remove_tree('Workshop - Workbench')
    wood=L.tex_mat('Workshop - Butcher Block','wood_table_001',scale=1.0)
    blk=L.solid_mat('Workshop - Black Steel',(0.03,0.03,0.035,1),roughness=0.45,metallic=0.8)
    m=L.Mesh('Workshop - Workbench'); yaw=math.radians(b)
    def bx(size,dt,dr,z,mat,bev=0.0):
        q=cen+tan*dt+rad*dr; m.box(size,(q.x,q.y,LD+z),mat,yaw=yaw,bevel=bev)
    bx((BD,newL,0.05),0,0,BH-0.025,wood,0.004)
    for st_ in (-1,1):
        for sr in (-1,1): bx((0.05,0.05,BH-0.05),st_*(newL/2-0.06),sr*(BD/2-0.06),(BH-0.05)/2,blk)
        bx((BD-0.08,0.04,0.04),st_*(newL/2-0.06),0,0.16,blk)
    for sr in (-1,1): bx((0.04,newL-0.08,0.04),0,sr*(BD/2-0.06),0.16,blk)
    bx((BD-0.10,newL-0.10,0.025),0,0,0.195,wood)
    m.build(col,uv_scale=1.0,smooth_angle=30)
    bench=bpy.data.objects['Workshop - Workbench']; bench['wall_bearing']=b
# 3D printer on the far end of the bench top
G.remove_tree('Workshop - 3D Printer')
root,ext=G.import_parts(ROOT+'assets/sketchfab/incoming/3d_printer.glb',None,'Workshop - 3D Printer',col,
                        '3D Printer by Michael V (Sketchfab), CC-BY-4.0')
s=0.55/ext.z
far=near_end+tan*grow*(max(newL,oldL)-0.45)
root.matrix_world=Matrix.Translation((far.x,far.y,LD+BH+0.001))@Matrix.Rotation(math.radians(b+90),4,'Z')@Matrix.Scale(s,4)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('BENCH old %.2f -> new %.2f m; printer scale %.3f (%.2f m tall)'%(oldL,max(newL,oldL),s,ext.z*s))
