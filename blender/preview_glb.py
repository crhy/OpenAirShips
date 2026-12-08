import bpy, sys, math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; f,out=a[0],a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f)
P=[o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=='MESH' for c in o.bound_box]
lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); c=(lo+hi)/2; s=(hi-lo).length
cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); bpy.context.scene.collection.objects.link(cam)
cam.location=c+Vector((0.2,-1.0,0.55)).normalized()*s*1.05; cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=35
bpy.context.scene.camera=cam
w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=1.5
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.render.resolution_x=1200; sc.render.resolution_y=500
prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
sc.cycles.device='GPU'; sc.render.filepath=out; bpy.ops.render.render(write_still=True); print('PREV OK')
