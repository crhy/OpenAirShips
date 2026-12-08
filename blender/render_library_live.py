import bpy, math, os, sys, json
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
OUTD=ROOT+'/recovery_review/lower_library/'
os.makedirs(OUTD, exist_ok=True)
C=292.5; FIN=-15.3734
scn=bpy.context.scene
info={'engine':scn.render.engine}
col=L.zone('Lower Deck','Library and Media')
shots=[('01_from_door', L.P(C,14.2,FIN+1.62), L.P(C,24.0,FIN+1.05), 20.0),
       ('02_from_window', L.P(C+7.0,24.6,FIN+1.60), L.P(C-4.0,15.0,FIN+1.10), 20.0),
       ('03_bookcase', L.P(C-9.0,22.6,FIN+1.55), L.P(C-11.5,16.0,FIN+1.20), 24.0)]
scn.render.resolution_x=1280; scn.render.resolution_y=720
scn.render.resolution_percentage=100
scn.render.image_settings.file_format='PNG'
if scn.render.engine.startswith('BLENDER_EEVEE'):
    try: scn.eevee.taa_render_samples=24
    except Exception: pass
done=[]
for name,loc,tgt,lens in shots:
    cam=L.camera('LD Library Cam', loc, tgt, col, lens=lens)
    scn.camera=cam
    scn.render.filepath=OUTD+name+'.png'
    bpy.ops.render.render(write_still=True)
    done.append(name)
    with open(ROOT+'/recovery_review/lib_render_progress.json','w') as f:
        json.dump({'done':done,**info}, f)
with open(ROOT+'/recovery_review/lib_render_done.json','w') as f:
    json.dump({'done':done,**info}, f, indent=1)
print('LIB RENDER OK')
