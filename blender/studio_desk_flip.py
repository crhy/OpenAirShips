"""Studio control desk: engineer sits on the inboard side facing the band and the window. Rotate the desk
group 180 deg about the desk centre; then turn each desk monitor so its driver face (denser geometry)
points at the chair. Run once (tagged)."""
import bpy, math, sys
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
desk=bpy.data.objects['Studio - Desk']
grp=[bpy.data.objects[n] for n in ('Studio - Desk','Studio - Mixer','Studio - Monitor 1','Studio - Monitor 2','Studio - Computer','Studio - Chair') if n in bpy.data.objects]
if not desk.get('i25_flip'):
    V=pts(desk); c=sum(V,Vector())/len(V)
    R=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation((-c.x,-c.y,0))
    for o in grp: o.matrix_world=R@o.matrix_world
    desk['i25_flip']=True
bpy.context.view_layer.update()
chair=bpy.data.objects['Studio - Chair']; CV=pts(chair); cc=sum(CV,Vector())/len(CV)
out={}
for n in ('Studio - Monitor 1','Studio - Monitor 2'):
    o=bpy.data.objects[n]; V=pts(o); c=sum(V,Vector())/len(V)
    want=Vector((cc.x-c.x,cc.y-c.y,0)).normalized()
    # driver face = side with more vertices
    best=None
    for k in range(8):
        t=2*math.pi*k/8; d=Vector((math.cos(t),math.sin(t),0))
        cnt=sum(1 for v in V if (v-c).dot(d)>0.08)
        if best is None or cnt>best[0]: best=(cnt,d)
    front=best[1]
    a=math.atan2(want.y,want.x)-math.atan2(front.y,front.x)
    o.matrix_world=Matrix.Translation((c.x,c.y,0))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((-c.x,-c.y,0))@o.matrix_world
    out[n]=round(math.degrees(a),1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('DESKFLIP',out)
