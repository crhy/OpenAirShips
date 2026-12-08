"""Issue #25: 'Plants should be in the corners, under the thrust pipes, by the windows.' Each indoor
plant moves along the window line to the nearest corner where its bay's thrust-pipe flank meets the
glazing, tucked in 12 cm off the pipe. Re-runnable."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0, ROOT)
import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734; MF=-12.209
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
def P(a,r,z=0): a=math.radians(a); return Vector((CX+r*math.cos(a),CY+r*math.sin(a),z))
names=['Bathroom Aft - Calathea','Bathroom Aft - Plant','Bathroom Forward - Calathea','Bathroom Forward - Plant',
       'Kitchen - Plant','Library - Calathea','Library - Plant East','Library - Plant West','Lounge - Flowers','Lounge - Plant',
       'Dining - Plant','Media - Plant']
R={}
for n in names:
    o=bpy.data.objects.get(n)
    if not o: continue
    V=pts(o); c=sum(V,Vector())/len(V); z0=min(v.z for v in V); floor=LD if z0<-13.5 else MF
    a0=math.degrees(math.atan2(c.y-CY,c.x-CX))%360; r=math.hypot(c.x-CX,c.y-CY)
    half=max(max(v.x for v in V)-min(v.x for v in V),max(v.y for v in V)-min(v.y for v in V))/2
    for m in G.hier(o): m.hide_viewport=True
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
    best=None
    for side in (1,-1):
        a=a0
        for k in range(300):
            a2=a+side*0.1; p=P(a,r,floor+0.6); q=P(a2,r,floor+0.6)
            h,l,nn,i,ob,_=sc.ray_cast(dg,p,(q-p).normalized(),distance=(q-p).length)
            if h:
                if ob.name.startswith('Airship'): 
                    if best is None or abs(a-a0)<abs(best[0]-a0): best=(a,side)
                break
            a=a2
    for m in G.hier(o): m.hide_viewport=False
    if best:
        a,side=best; a_t=a-side*math.degrees((half+0.12)/r)
        t=P(a_t,r); o.location+=Vector((t.x-c.x,t.y-c.y,0)); bpy.context.view_layer.update()
        V=pts(o); o.location.z+=floor-min(v.z for v in V)
        R[n]=(round(a0,1),round(a_t,1))
    else: R[n]='no flank found'
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('CORNERS',R)
