import bpy, os, sys, json, time
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
OUTD=ROOT+'/recovery_review/lower_library/'
os.makedirs(OUTD, exist_ok=True)
C=292.5; FIN=-15.3734
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
chosen=None
for backend in ('OPTIX','CUDA'):
    try:
        prefs.compute_device_type=backend
        prefs.get_devices()
        n=0
        for d in prefs.devices:
            d.use = (d.type==backend)
            if d.use: n+=1
        if n: chosen=backend; break
    except Exception as e:
        print('backend', backend, 'failed', e)
print('CYCLES BACKEND', chosen, [(d.name,d.type,d.use) for d in prefs.devices]); sys.stdout.flush()
scn.cycles.device='GPU' if chosen else 'CPU'
scn.cycles.samples=64
scn.cycles.use_denoising=True
scn.cycles.use_adaptive_sampling=True
scn.render.resolution_x=1280; scn.render.resolution_y=720
scn.render.resolution_percentage=100
scn.render.image_settings.file_format='PNG'
col=L.zone('Lower Deck','Library and Media')
shots=[('01_from_door', L.P(C,14.3,FIN+1.62), L.P(C,24.5,FIN+1.05), 20.0),
       ('02_from_window', L.P(C+7.5,24.4,FIN+1.60), L.P(C-4.0,15.2,FIN+1.15), 20.0),
       ('03_bookcase', L.P(C-9.5,22.8,FIN+1.55), L.P(C-11.8,15.8,FIN+1.20), 24.0),
       ('04_out_the_window', L.P(C,23.2,FIN+1.60), L.P(C,40.0,FIN+0.60), 24.0)]
done=[]
for name,loc,tgt,lens in shots:
    t=time.time()
    cam=L.camera('LD Library Cam', loc, tgt, col, lens=lens)
    scn.camera=cam
    scn.render.filepath=OUTD+name+'.png'
    bpy.ops.render.render(write_still=True)
    done.append([name, round(time.time()-t,1)])
    print('RENDERED', name, round(time.time()-t,1),'s'); sys.stdout.flush()
    with open(ROOT+'/recovery_review/lib_render_progress.json','w') as f: json.dump(done,f)
with open(ROOT+'/recovery_review/lib_render_done.json','w') as f:
    json.dump({'backend':chosen,'device':scn.cycles.device,'shots':done}, f, indent=1)
