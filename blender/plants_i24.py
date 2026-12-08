"""Issue #24: 'Plants are still kind of all over and not neatly organized near the windows and out of walk
ways.' Every lower-deck potted plant moves to the window line (r 24.9) at its bearing, sliding up to
+-8 degrees to find clear floor; main-deck plants already stand at the glass. All plants seated on their
floor (two bathroom plants were sunk 13 cm). Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
names=['Bathroom Aft - Calathea','Bathroom Aft - Plant','Bathroom Forward - Calathea','Bathroom Forward - Plant',
       'Kitchen - Plant','Library - Calathea','Library - Plant East','Library - Plant West','Lounge - Flowers','Lounge - Plant',
       'Dining - Plant','Media - Plant','Salon - Palm 1','Salon - Palm 2']
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
R={}
for n in names:
    o=bpy.data.objects.get(n)
    if not o: continue
    V=pts(o); c=sum(V,Vector())/len(V); z0=min(v.z for v in V)
    floor=LD if z0<-13.5 else MF
    fp=max(max(v.x for v in V)-min(v.x for v in V),max(v.y for v in V)-min(v.y for v in V))/2
    a0=math.degrees(math.atan2(c.y-CY,c.x-CX))%360
    if floor==LD:
        # hide self while probing
        mesh=[m for m in G.hier(o) if m.type=='MESH']
        for m in mesh: m.hide_viewport=True
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
        def clear(a,r):
            for dx,dy in ((0,0),(fp,0),(-fp,0),(0,fp),(0,-fp)):
                p=P(a,r)+Vector((dx,dy,0))
                h,l,nn,i,ob,_=sc.ray_cast(dg,Vector((p.x,p.y,floor+2.4)),Vector((0,0,-1)),distance=3)
                if not h or l.z>floor+0.03: return False
            return True
        spot=None
        for da in [0]+[s*d for d in (1,2,3,4,5,6,7,8) for s in (1,-1)]:
            if clear(a0+da,24.9): spot=(a0+da,24.9); break
        for m in mesh: m.hide_viewport=False
        if spot:
            p=P(*spot); o.location+=Vector((p.x-c.x,p.y-c.y,0))
    bpy.context.view_layer.update()
    V=pts(o); o.location.z+=floor-min(v.z for v in V)
    V=pts(o); c=sum(V,Vector())/len(V)
    R[n]=(round(math.degrees(math.atan2(c.y-CY,c.x-CX))%360,1),round(math.hypot(c.x-CX,c.y-CY),1))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('PLANTS',R)
