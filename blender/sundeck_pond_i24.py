"""Issue #24: 'Water feature on the sun deck is missing.' The pond bed sat 10 cm ABOVE the water surface
(and the lily pads below the water), so only the dark bed showed. Bed down to 17.80, water up to 17.995,
lily pads floating on it. Re-runnable (absolute targets)."""
import bpy
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
def zr(o):
    V=[o.matrix_world@v.co for v in o.data.vertices]; return min(v.z for v in V),max(v.z for v in V)
def set_min(n,z):
    o=bpy.data.objects[n]; lo,hi=zr(o); o.location.z+=z-lo; return round(z-lo,3)
R={}
R['bed']=set_min('Water feature - Dark natural pond bed',17.80)
R['water']=set_min('Water feature - Clear lily pond',17.995)
R['lilies']=set_min('Water feature - Lily pads and blossoms',17.998)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('POND',R)
