"""Sun deck path: flagstone material (lookup had failed -> no material, rendered white) and lift each
vertex 3 cm above the highest lawn point within 30 cm so knolls don't poke through. Re-runnable."""
import bpy
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
p=bpy.data.objects['Sun Deck Path']
stone=next((m for m in bpy.data.materials if m.name.startswith('Sun Deck - Matte Natural Stone Tile')),None)
p.data.materials.clear(); p.data.materials.append(stone)
for poly in p.data.polygons: poly.material_index=0
p.hide_viewport=True; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ground(x,y):
    z=20.5
    for _ in range(8):
        h,l,n,i,ob,_=sc.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)),distance=4)
        if not h: return 18.02
        if ob.name.startswith(('Meandering meadow','Airship','Sun Deck Lawn','Meadow - Organic','Natural root')): return l.z
        z=l.z-0.01
    return 18.02
mw=p.matrix_world; inv=mw.inverted()
for v in p.data.vertices:
    w=mw@v.co
    g=max(ground(w.x+dx,w.y+dy) for dx,dy in ((0,0),(0.3,0),(-0.3,0),(0,0.3),(0,-0.3)))
    w.z=g+0.03; v.co=inv@w
p.hide_viewport=False
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('PATHFIN',stone.name if stone else None)
