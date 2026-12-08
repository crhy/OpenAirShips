import bpy, os, sys, json, math, time, traceback
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
def say(*a):
    print('>>>', *a); sys.stdout.flush()
say('start')
import interior_lib as L
say('imported')
OUTD=ROOT+'/recovery_review/lower_rooms/'; os.makedirs(OUTD, exist_ok=True)
FIN=-15.3934+0.020
scn=bpy.context.scene
scn.render.engine='CYCLES'
say('engine set')
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=48; scn.cycles.use_denoising=True
scn.render.use_simplify=True
scn.cycles.texture_limit_render='1024'
scn.cycles.use_auto_tile=True
scn.render.resolution_x=1280; scn.render.resolution_y=720
scn.render.image_settings.file_format='PNG'
say('cycles configured')
col=L.zone('Lower Deck','Cameras')
say('camera collection ok')
BAYS=[(22.5,'bathroom_fwd'),(67.5,'bedroom_one'),(112.5,'lounge'),(157.5,'kitchen'),
      (202.5,'bathroom_aft'),(247.5,'bedroom_two'),(292.5,'library'),(337.5,'laundry')]
done=[]
for C,name in BAYS:
    try:
        t=time.time()
        cam=L.camera('LD Room Cam %s'%name, L.P(C,14.5,FIN+1.62), L.P(C,24.0,FIN+1.05), col, lens=19.0)
        scn.camera=cam
        scn.render.filepath=OUTD+('%03d_%s.png'%(C,name))
        say('rendering',name)
        bpy.ops.render.render(write_still=True)
        done.append(name); say('RENDERED',name,round(time.time()-t,1))
    except Exception:
        say('FAILED',name); traceback.print_exc(); sys.stdout.flush()
with open(ROOT+'/recovery_review/rooms_render_done.json','w') as f: json.dump(done,f)
say('done', done)
