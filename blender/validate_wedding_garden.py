import bpy,json,math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
garden=bpy.data.collections['07 - Edible Wedding Garden'];s=bpy.data.objects['Sophia - Standing friend - Renderpeople'];bpy.context.view_layer.update()
points=[s.matrix_world@v.co for v in s.data.vertices]
report={'file':bpy.data.filepath,'fruit_trees':len([o for o in garden.objects if o.name.startswith('Orchard ')]),'date_palms':len([o for o in garden.objects if o.name.startswith('Date palm ')]),'sophia_height_m':max(v.z for v in points)-min(v.z for v in points),'sophia_feet_z':min(v.z for v in points),'floor_z':18.0170498,'second_chair':bool(bpy.data.objects.get('Patio - Second White Plastic Chair')),'glasses':[o.name for o in bpy.data.objects if 'Hollow Glass Tumbler' in o.name],'pitcher':bool(bpy.data.objects.get('Patio Pitcher - Clear glass with handle and pouring spout')),'sophia_images_packed':{i.name:bool(i.packed_file) for i in bpy.data.images if i.name.startswith('rp_sophia')},'garden_objects':len(garden.objects)}
assert report['fruit_trees']==15 and report['date_palms']==8
assert abs(report['sophia_height_m']-1.70)<.001 and abs(report['sophia_feet_z']-report['floor_z'])<.001
assert len(report['glasses'])==2 and report['pitcher'] and report['second_chair']
with open(ROOT+'/recovery_review/wedding_garden_validation.json','w') as f:json.dump(report,f,indent=2)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=(.92,12.6,19.4);r.view_rotation=Vector((1,.25,.45)).to_track_quat('Z','Y');r.view_distance=10;r.view_perspective='ORTHO';area.tag_redraw()
