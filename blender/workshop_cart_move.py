"""Rolling tool cart out of the thrust pipe: parked in front of the bench, clear of the hull."""
import bpy, math, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
CX,CY=0.923723,0.925320
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
bench=bpy.data.objects['Workshop - Workbench']; cart=bpy.data.objects['Workshop - Tool Cart']
b=math.radians(bench.get('wall_bearing',337.5)); rad=Vector((math.cos(b),math.sin(b),0)); tan=Vector((-rad.y,rad.x,0))
BV=pts(bench); bc=sum(BV,Vector())/len(BV); front=max((v-bc).dot(rad) for v in BV)
CV=pts(cart); cc=sum(CV,Vector())/len(CV); depth=max((v-cc).dot(rad) for v in CV)
tgt=bc+rad*(front+0.85+depth)-tan*0.35
cart.location+=Vector((tgt.x-cc.x,tgt.y-cc.y,0))
# keep the cart facing the bench like the bench faces the room
cart['wall_bearing']=bench.get('wall_bearing',337.5)
# check against the hull (thrust pipe) near the cart
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
CV=pts(cart); lo=Vector([min(p[i] for p in CV)-1.8 for i in range(3)]); hi=Vector([max(p[i] for p in CV)+0.3 for i in range(3)])
Vs=[];Fs=[]; idx={}
HV=[ew@v.co for v in ex.data.vertices]
for p in ex.data.polygons:
    if any(all(lo[i]<HV[vi][i]<hi[i] for i in range(3)) for vi in p.vertices):
        f=[]
        for vi in p.vertices:
            if vi not in idx: idx[vi]=len(Vs); Vs.append(ew@ex.data.vertices[vi].co)
            f.append(idx[vi])
        Fs.append(f)
hit=False
if Fs:
    Bh=BVHTree.FromPolygons(Vs,Fs)
    me_v=[];me_f=[]
    for m in G.hier(cart):
        if m.type!='MESH': continue
        base=len(me_v); me_v+= [m.matrix_world@v.co for v in m.data.vertices]; me_f+=[[base+i for i in p.vertices] for p in m.data.polygons]
    hit=bool(Bh.overlap(BVHTree.FromPolygons(me_v,me_f)))
    k=0
    while hit and k<30:
        cart.location-=tan*0.05*(1 if (bc-CX*Vector((1,0,0))).length>=0 else 1); k+=1
        bpy.context.view_layer.update()
        me_v=[];me_f=[]
        for m in G.hier(cart):
            if m.type!='MESH': continue
            base=len(me_v); me_v+= [m.matrix_world@v.co for v in m.data.vertices]; me_f+=[[base+i for i in p.vertices] for p in m.data.polygons]
        hit=bool(Bh.overlap(BVHTree.FromPolygons(me_v,me_f)))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CART moved; hull faces nearby',len(Fs),'overlap',hit)
