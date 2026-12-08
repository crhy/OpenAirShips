import bpy, math, sys
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'; sys.path.insert(0,ROOT); import glb_lib as G
CX,CY=0.923723,0.925320
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
arm=bpy.data.objects['Library - Armoire']; con=bpy.data.objects['Lower Deck - Library Armoire Contents']
A=pts(arm); Cn=pts(con)
ac=sum(A,Vector())/len(A); cc=sum(Cn,Vector())/len(Cn)
b=math.atan2(ac.y-CY,ac.x-CX); rad=Vector((math.cos(b),math.sin(b),0))
# fronts: the armoire's outboard face vs the books' outboard face
af=max((p-ac).dot(rad) for p in A); cf=max((p-ac).dot(rad) for p in Cn)
shift=(af-0.10)-cf                        # books' spines 10 cm inside the armoire front
tang=Vector((-rad.y,rad.x,0)); dt=(ac-cc).dot(tang)
con.location+=rad*shift+tang*dt
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('ARMOIRE shift radial %.3f tangential %.3f'%(shift,dt))
