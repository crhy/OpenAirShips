import bpy, math, sys
from mathutils import Vector
sys.path.insert(0,'/media/rhy/data/OpenAirShipsBlender/'); import glb_lib as G
CX,CY=0.923723,0.925320; LD=-15.3734
lp=bpy.data.objects['Lounge - Plant']; a=math.radians(106.5); t=Vector((CX+24.7*math.cos(a),CY+24.7*math.sin(a),0))
V=[m.matrix_world@v.co for m in G.hier(lp) if m.type=='MESH' for v in m.data.vertices]; c=sum(V,Vector())/len(V)
lp.location+=Vector((t.x-c.x,t.y-c.y,LD-min(p.z for p in V)))
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
h,l,n,i,ob,_=bpy.context.scene.ray_cast(dg,Vector((t.x,t.y,LD+0.02)),Vector((0,0,-1)),distance=0.3)
bpy.ops.wm.save_as_mainfile(filepath='/media/rhy/data/OpenAirShipsBlender/AirShip - Structural Complete.blend')
print('LPLANT on',ob.name if h else None)
