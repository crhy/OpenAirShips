import bpy, os, sys, json
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
excl=set(argv[0].split('|')) if argv and argv[0] else set()
def walk(lc):
    yield lc
    for c in lc.children:
        yield from walk(c)
vl=bpy.context.view_layer
hidden=[]
for lc in walk(vl.layer_collection):
    if lc.name in excl:
        lc.exclude=True; hidden.append(lc.name)
print('>>> excluded', hidden); sys.stdout.flush()
FIN=-15.3934+0.020
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=16
try:
    scn.cycles.texture_limit_render='1024'
    scn.render.use_simplify=True
    scn.cycles.use_auto_tile=True
    print('>>> texture limit 1024 applied')
except Exception as e: print('>>> tl fail', e)
scn.render.resolution_x=640; scn.render.resolution_y=360
col=L.zone('Lower Deck','Cameras')
cam=L.camera('BisectCam', L.P(292.5,14.5,FIN+1.62), L.P(292.5,24.0,FIN+1.05), col, lens=19.0)
scn.camera=cam
scn.render.filepath=ROOT+'/recovery_review/bisect.png'
print('>>> rendering'); sys.stdout.flush()
bpy.ops.render.render(write_still=True)
print('>>> OK'); sys.stdout.flush()
