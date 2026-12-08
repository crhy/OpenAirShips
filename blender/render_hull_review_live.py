import bpy, mathutils, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
OUTD=ROOT+'recovery_review/hull_clean/'
os.makedirs(OUTD, exist_ok=True)
TGT=mathutils.Vector((0.92,0.92,-1.0))
scn=bpy.context.scene
cd=bpy.data.cameras.get('Hull Review Cam') or bpy.data.cameras.new('Hull Review Cam')
cam=bpy.data.objects.get('Hull Review Cam')
if cam is None:
    cam=bpy.data.objects.new('Hull Review Cam',cd); scn.collection.objects.link(cam)
cam.data=cd; cd.lens=50
scn.camera=cam
scn.render.resolution_x=1600; scn.render.resolution_y=900
scn.render.resolution_percentage=100
scn.render.image_settings.file_format='PNG'

views={'01_three_quarter':(135.0,-135.0,55.0),
       '02_side_elevation':(200.0,0.0,-1.0),
       '03_top_down':(0.93,0.93,200.0)}
done=[]
for name,loc in views.items():
    cam.location=loc
    d=TGT-mathutils.Vector(loc)
    up='Y' if name!='03_top_down' else 'Y'
    cam.rotation_euler=d.to_track_quat('-Z',up).to_euler()
    scn.render.filepath=OUTD+name+'.png'
    bpy.ops.render.opengl(write_still=True, view_context=False)
    done.append(scn.render.filepath)
with open(ROOT+'recovery_review/hull_render_done.txt','w') as f:
    f.write('\n'.join(done))
print('RENDER OK')
