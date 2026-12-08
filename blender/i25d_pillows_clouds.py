"""Issue #25 round D: remove the throw-pillow sets (glowing rims in UE survived a plain matte material) and
the low 'Wailau - Cloud' meshes that sat at the ship's own altitude and read as white smears through
every window (volumetric clouds up at the ridge tops remain in UE)."""
import bpy, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
if ROOT not in sys.path: sys.path.insert(0,ROOT)
import glb_lib as G
R=[]
for n in ('Library - Pillows','Lounge - Pillows','Media - Pillows'):
    if n in bpy.data.objects: G.remove_tree(n); R.append(n)
for n in [o.name for o in bpy.data.objects if o.name.startswith('Wailau - Cloud')]:
    bpy.data.objects.remove(bpy.data.objects[n]); R.append(n)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('I25D removed',len(R),R[:4])
