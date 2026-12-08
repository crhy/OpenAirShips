import bpy, math, sys
from mathutils import Vector
sys.path.insert(0,'/media/rhy/data/OpenAirShipsBlender/'); import glb_lib as G
cart=bpy.data.objects['Workshop - Tool Cart']; chest=bpy.data.objects['Workshop - Tool Chest']
b=math.radians(cart.get('wall_bearing',337.5)); tan=Vector((-math.sin(b),math.cos(b),0))
CP=[m.matrix_world@v.co for m in G.hier(cart) if m.type=='MESH' for v in m.data.vertices]; cc=sum(CP,Vector())/len(CP)
HP=[m.matrix_world@v.co for m in G.hier(chest) if m.type=='MESH' for v in m.data.vertices]; hc=sum(HP,Vector())/len(HP)
d=1 if (cc-hc).dot(tan)>0 else -1
chest.location+=tan*d*0.06
bpy.ops.wm.save_as_mainfile(filepath='/media/rhy/data/OpenAirShipsBlender/AirShip - Structural Complete.blend'); print('CHEST nudged')
