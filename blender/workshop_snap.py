import bpy, sys
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0,ROOT); import glb_lib as G
def pts(o): return [m.matrix_world@v.co for m in G.hier(o) if m.type=='MESH' for v in m.data.vertices]
SURF=(-14.453,-14.476,-15.3734)
n=0
for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Workshop - ') and 'Shelving' not in o.name and o.name not in ('Workshop - Workbench','Workshop - Tool Cart')]:
    z=min(p.z for p in pts(o)); s=min(SURF,key=lambda q:abs(q-z))
    if 0.0008<z-s<0.03: o.location.z-=z-s-0.0003; n+=1
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend'); print('SNAP',n)
