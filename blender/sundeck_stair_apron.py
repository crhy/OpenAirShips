"""Sun deck: the meadow knolls / grass blades overhung the stair openings (UE capsule test: head hits the
lawn at the helix-2 exit). Remove lawn + blades inside r 9.75 round the column (stone apron). Re-runnable."""
import bpy, bmesh, math
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
R={}
for n in ('Meandering meadow knolls - tile path reveal','Meadow - Dense fine grass blade clusters','Meadow - Organic tree and vine planting beds'):
    o=bpy.data.objects.get(n)
    if not o: continue
    mw=o.matrix_world; bm=bmesh.new(); bm.from_mesh(o.data)
    dead=[f for f in bm.faces if math.hypot(*(lambda c:(c.x-CX,c.y-CY))(mw@f.calc_center_median()))<9.75]
    bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update(); R[n]=len(dead)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('APRON',R)
