import bpy,math,json
from mathutils import Matrix,Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
o=bpy.data.objects['Sophia - Standing friend - Renderpeople']
assert not o.get('upright_corrected')
o.data.transform(Matrix.Rotation(math.pi,4,'X'))
minz=min(v.co.z for v in o.data.vertices);o.data.transform(Matrix.Translation((0,0,-minz)))
o['upright_corrected']=True
o.rotation_euler.z=math.radians(15)
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True);bpy.context.view_layer.objects.active=o
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=(-8.1,-3.1,18.85);r.view_rotation=Vector((-1,-.25,.62)).to_track_quat('Z','Y');r.view_distance=4.3;r.view_perspective='ORTHO';area.spaces.active.overlay.show_overlays=False;area.tag_redraw()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Edible Wedding Garden.blend')
