import bpy, mathutils, math, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
OUTD=ROOT+'recovery_review/ducts/'
os.makedirs(OUTD,exist_ok=True)
CX,CY=0.923723,0.925320
scn=bpy.context.scene
cd=bpy.data.cameras.get('Hull Review Cam')
cam=bpy.data.objects.get('Hull Review Cam')
cam.data=cd; cd.lens=85
scn.camera=cam
scn.render.resolution_x=1400; scn.render.resolution_y=900
scn.render.image_settings.file_format='PNG'
done=[]
for label,bear in [('duct_090_large',90.0),('duct_045_small',45.0)]:
    a=math.radians(bear)
    tgt=mathutils.Vector((CX+42.0*math.cos(a), CY+42.0*math.sin(a), -0.6))
    # stand off outward and above, looking back at the duct
    eye=mathutils.Vector((CX+96.0*math.cos(a-0.30), CY+96.0*math.sin(a-0.30), 26.0))
    cam.location=eye
    cam.rotation_euler=(tgt-eye).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=OUTD+label+'.png'
    bpy.ops.render.opengl(write_still=True, view_context=False)
    done.append(scn.render.filepath)
with open(ROOT+'recovery_review/duct_render_done.txt','w') as f: f.write('\n'.join(done))
print('DUCT RENDER OK')
