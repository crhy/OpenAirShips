import bpy, os, sys, json, time, traceback
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
C=float(argv[0]); name=argv[1]
FIN=-15.3934+0.020
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=48; scn.cycles.use_denoising=True
scn.render.use_simplify=True
scn.cycles.texture_limit_render='1024'
scn.cycles.use_auto_tile=True
scn.render.resolution_x=1280; scn.render.resolution_y=720
col=L.zone('Lower Deck','Cameras')
cam=L.camera('LD Cam '+name, L.P(C+11.5,23.2,FIN+1.66), L.P(C-7.0,15.2,FIN+1.05), col, lens=21.0)
scn.camera=cam
scn.render.filepath=ROOT+'/recovery_review/lower_rooms/%03d_%s.png'%(int(C),name)
print('>>> rendering',name); sys.stdout.flush()
bpy.ops.render.render(write_still=True)
print('>>> OK',name); sys.stdout.flush()
