import bpy,math,json
from math import sin,pi
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
bpy.data.objects['Sophia - Standing friend - Renderpeople'].rotation_euler.z=math.radians(195)
col=bpy.data.collections['07 - Edible Wedding Garden']
assert not bpy.data.objects.get('Pergola - Ivory wedding drapes')
fabric=bpy.data.materials.new('Wedding - Ivory linen');fabric.use_nodes=True;p=fabric.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.87,.82,.70,1);p.inputs['Roughness'].default_value=.84;p.inputs['Sheen Weight'].default_value=.3
v=[];faces=[];origin=Vector((.923723,12.675320,18.0170498))
for x in [-3.5,3.5]:
 for side in [-1,1]:
  start=len(v)
  for iz in range(33):
   t=iz/32;z=.045+t*2.53;width=.23+.38*abs(t-.40)**.7
   for iw in range(13):
    u=iw/12;v.append(origin+Vector((x+.055*sin(u*8*pi)*(abs(t-.4)+.15),side*(1.16+width*(u-.45)),z)))
  for iz in range(32):
   for iw in range(12):
    i=start+iz*13+iw;faces.append((i,i+1,i+14,i+13))
me=bpy.data.meshes.new('Gathered linen panels');me.from_pydata(v,[],faces);me.materials.append(fabric);o=bpy.data.objects.new('Pergola - Ivory wedding drapes',me);col.objects.link(o)
for p in me.polygons:p.use_smooth=True
sol=o.modifiers.new('Linen thickness','SOLIDIFY');sol.thickness=.002
bulb=bpy.data.materials.new('Wedding - Warm festoon bulbs');bulb.use_nodes=True;p=bulb.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(1,.72,.30,1);p.inputs['Emission Color'].default_value=(1,.54,.16,1);p.inputs['Emission Strength'].default_value=2.3
metal=bpy.data.materials['Garden - Champagne fittings']
for side in [-1,1]:
 cu=bpy.data.curves.new('Festoon wire','CURVE');cu.dimensions='3D';cu.bevel_depth=.003;cu.bevel_resolution=2;s=cu.splines.new('POLY');s.points.add(80)
 for k,pt in enumerate(s.points):
  x=-3.5+7*k/80;z=2.53-.10*abs(sin((x+3.5)*pi/3.5));pt.co=(*list(origin+Vector((x,side*1.2,z))),1)
 o=bpy.data.objects.new('Pergola - Festoon cable %s'%side,cu);col.objects.link(o);cu.materials.append(metal)
 for k in range(15):
  x=-3.5+k*.5;z=2.48-.10*abs(sin((x+3.5)*pi/3.5));bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=.025,location=origin+Vector((x,side*1.2,z)))
  o=bpy.context.object;o.name='Pergola - Warm bulb %s %02d'%(side,k)
  for c in list(o.users_collection):c.objects.unlink(o)
  col.objects.link(o);o.data.materials.append(bulb)
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=(-8.05,-3.3,18.8);r.view_rotation=Vector((-.25,-1,1.5)).to_track_quat('Z','Y');r.view_distance=2.8;r.view_perspective='ORTHO';area.tag_redraw()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Edible Wedding Garden.blend')
