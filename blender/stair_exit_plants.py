"""Move the sun-deck plants that overhang the stair exit outward until clear (re-runnable)."""
import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
CX,CY=0.923723,0.925320
def rr(v): return math.hypot(v.x-CX,v.y-CY)
for n in ('Date palm 04 - Potted edible Phoenix','Orchard 14 - Pear tree and planter'):
    o=bpy.data.objects[n]
    while o.parent: o=o.parent
    V=[m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
    base=[v for v in V if v.z<min(w.z for w in V)+0.3]; c=sum(base,Vector())/len(base)
    d=Vector((c.x-CX,c.y-CY,0)).normalized()
    push=max(0.0,10.2-min(rr(v) for v in V))
    o.location+=d*push
    print('PLANT',o.name,'base r %.2f -> %.2f'%(rr(c),rr(c+d*push)),'push',round(push,2),'height',round(max(v.z for v in V)-min(v.z for v in V),2))
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
