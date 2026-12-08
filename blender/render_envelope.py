import bpy, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender/'
scn=bpy.context.scene
for lc in bpy.context.view_layer.layer_collection.children:
    if lc.name.startswith(('90 - Environment','07 - Edible','09 - Meadow','03 - Aerodynamic')): lc.exclude=True
for n in ('Airship - Complete Exterior',):
    o=bpy.data.objects.get(n); o.hide_render=True
for o in bpy.data.objects:
    if o.name.startswith(('Upper Deck Glass','Lower Deck Glass','Airship - Propulsion','Main Ceiling')): o.hide_render=True
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=48; scn.cycles.use_denoising=True; scn.render.use_simplify=True; scn.cycles.texture_limit_render='1024'
scn.render.resolution_x=1400; scn.render.resolution_y=800
cd=bpy.data.cameras.new('E'); cam=bpy.data.objects.new('E',cd); scn.collection.objects.link(cam); scn.camera=cam; cd.lens=30
for k,(eye,tgt) in enumerate(((Vector((70,-60,45)),Vector((0.9,0.9,2))),(Vector((20,-6,6)),Vector((0.9,0.9,4))))):
    cam.location=eye; cam.rotation_euler=(tgt-eye).to_track_quat('-Z','Y').to_euler()
    scn.render.filepath=ROOT+'renders/inspect/env_%02d.png'%k; bpy.ops.render.render(write_still=True); print('>>> ENV',k)
