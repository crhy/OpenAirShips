"""Keep the planned winding path clear: every planter/tree/figure whose walking-height footprint touches
the path band (+15 cm) is pushed away from it (inboard ones inward, outboard ones outward, then sideways
round the ring if needed). The pond and stairs stay. Re-runnable."""
import bpy, math, sys
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; DECK=18.02
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def rr(v): return math.hypot(v.x-CX,v.y-CY)
def ang(v): return math.degrees(math.atan2(v.y-CY,v.x-CX))%360
path=bpy.data.objects['Sun Deck Path']; PV=[path.matrix_world@v.co for v in path.data.vertices]
kd=KDTree(len(PV))
for i,v in enumerate(PV): kd.insert(Vector((v.x,v.y,0)),i)
kd.balance()
def low(o): return [v for v in pts(o)[::2] if DECK+0.12<v.z<DECK+1.1 and 8<rr(v)<15.2]
def hits(o):
    return sum(1 for v in low(o) if kd.find(Vector((v.x,v.y,0)))[2]<0.15)
movable=[o for o in bpy.data.objects if o.parent is None and not o.hide_render and o.name.startswith(('Sun Deck Tree','Date palm','Sophia','Scale Reference - Aya','Sun Deck - White','Patio - Second','Edible wedding border'))]
R={}
def path_r_at(a):
    best=None
    for v in PV:
        if abs(((ang(v)-a+180)%360)-180)<1.0:
            d=rr(v); best=d if best is None else best
    return best
for o in movable:
    if hits(o)==0: continue
    V=pts(o); c=sum(V,Vector())/len(V); a=ang(c); pr=path_r_at(a) or 12.0
    radv=Vector((c.x-CX,c.y-CY,0)).normalized(); sgn=-1 if rr(c)<pr else 1
    done=False; moved=0.0
    for k in range(30):
        o.location+=radv*sgn*0.1; moved+=0.1; bpy.context.view_layer.update()
        L_=low(o)
        if L_ and (min(rr(v) for v in L_)<8.45 or max(rr(v) for v in L_)>14.7): break
        if hits(o)==0: done=True; break
    if not done:
        o.location-=radv*sgn*moved; bpy.context.view_layer.update(); moved=0
        for k in range(1,40):
            for sd in (1,-1):
                T=Matrix.Rotation(math.radians(sd*k*1.0),4,'Z')
                piv=Matrix.Translation((CX,CY,0))@T@Matrix.Translation((-CX,-CY,0))
                o.matrix_world=piv@o.matrix_world; bpy.context.view_layer.update()
                if hits(o)==0: done=True; moved=sd*k; break
                o.matrix_world=piv.inverted()@o.matrix_world; bpy.context.view_layer.update()
            if done: break
    R[o.name]=('ok' if done else 'STILL BLOCKING', round(moved,2))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('CLEARPATH',R)
