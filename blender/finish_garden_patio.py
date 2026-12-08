import bpy,math,json
from mathutils import Vector,Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender'
assert not bpy.data.objects.get('Patio - Second White Plastic Chair')
# Freeze only the newly imported model at her relaxed first-frame pose.
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
col=bpy.data.collections['08 - Sophia - Renderpeople'];src=next(o for o in col.objects if o.type=='MESH')
deps=bpy.context.evaluated_depsgraph_get();ev=src.evaluated_get(deps)
me=bpy.data.meshes.new_from_object(ev,depsgraph=deps);me.transform(src.matrix_world)
mins=Vector([min(v.co[i] for v in me.vertices) for i in range(3)]);maxs=Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
if (maxs-mins).y>(maxs-mins).z:me.transform(Matrix.Rotation(math.pi/2,4,'X'))
mins=Vector([min(v.co[i] for v in me.vertices) for i in range(3)]);maxs=Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
scale=1.70/(maxs.z-mins.z);me.transform(Matrix.Scale(scale,4));mins*=scale;maxs*=scale
me.transform(Matrix.Translation(Vector((-(mins.x+maxs.x)/2,-(mins.y+maxs.y)/2,-mins.z))))
o=bpy.data.objects.new('Sophia - Standing friend - Renderpeople',me);col.objects.link(o)
o.location=(-7.95,-4.15,18.01705);o.rotation_euler.z=math.radians(165)
o['source']='https://renderpeople.com/free-3d-people/';o['asset']='rp_sophia_animated_003_idling';o['height_m']=1.70
for old in list(col.objects):
 if old!=o:old.hide_set(True);old.hide_render=True
for p in me.polygons:p.use_smooth=True
mat=bpy.data.materials.new('Sophia - Restored Renderpeople textures');mat.use_nodes=True;ns=mat.node_tree.nodes;links=mat.node_tree.links;p=ns.get('Principled BSDF');p.inputs['Roughness'].default_value=.55
for suffix in ['dif','norm','gloss']:
 im=bpy.data.images.load(ROOT+'/assets/sophia/tex/rp_sophia_animated_003_'+suffix+'.jpg',check_existing=True);im.pack();t=ns.new('ShaderNodeTexImage');t.image=im
 if suffix=='dif':links.new(t.outputs['Color'],p.inputs['Base Color'])
 else:
  im.colorspace_settings.name='Non-Color'
  if suffix=='norm':
   n=ns.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=.65;links.new(t.outputs['Color'],n.inputs['Color']);links.new(n.outputs[0],p.inputs['Normal'])
  else:
   n=ns.new('ShaderNodeMapRange');n.inputs['To Min'].default_value=.85;n.inputs['To Max'].default_value=.3;links.new(t.outputs['Color'],n.inputs['Value']);links.new(n.outputs[0],p.inputs['Roughness'])
me.materials.clear();me.materials.append(mat)
chair=bpy.data.objects['Sun Deck - White Plastic Patio Chair'];new=chair.copy();new.data=chair.data;chair.users_collection[0].objects.link(new);new.name='Patio - Second White Plastic Chair';new.matrix_world=chair.matrix_world.copy();new.location+=Vector((-1.45,.22,0))
new.matrix_world=Matrix.Translation(new.location)@Matrix.Rotation(math.radians(20),4,'Z')@Matrix.Translation(-new.location)@new.matrix_world
# Arrange the two complete glasses on opposite sides of the table.
offset=Vector((-.135,-.055,0));second=Vector((.235,0,0))
for obj in list(bpy.context.scene.objects):
 if obj.name.startswith('Drink - '):
  obj.matrix_world=Matrix.Translation(offset)@obj.matrix_world
  dup=obj.copy();dup.data=obj.data;obj.users_collection[0].objects.link(dup);dup.name=obj.name.replace('Drink - ','Second Drink - ');dup.matrix_world=Matrix.Translation(second)@obj.matrix_world
# Reuse the original mesh helper to make a thick-walled pitcher and handle.
exec(compile(open(ROOT+'/build_wedding_garden.py').read().split('species=')[0].replace("assert not bpy.data.collections.get('07 - Edible Wedding Garden')",'').replace("col=bpy.data.collections.new('07 - Edible Wedding Garden');bpy.context.scene.collection.children.link(col)","col=bpy.data.collections['06 - Patio Table and Iced Drink']"),'garden_geometry_helpers','exec'))
# Helper material list extended with existing drink materials.
mats.extend([bpy.data.materials['Drink - Clear Tumbler Glass'],bpy.data.materials['Drink - Amber Iced Tea'],bpy.data.materials['Drink - Frosted Clear Ice']])
glassidx=len(mats)-3;teaidx=len(mats)-2;iceidx=len(mats)-1
p=Vector((-8.162413597,-2.572113276,18.497049789))+Vector((0,.095,.001))
m=Mesh();profile=[(0,0),(.058,0),(.068,.008),(.072,.08),(.064,.205),(.067,.245),(.064,.252),(.059,.25),(.058,.237),(.057,.204),(.065,.08),(.06,.014),(0,.014)]
m.lathe(p,profile,glassidx,64)
# Pouring spout: modest outward deformation of both lip surfaces on the left.
for v in m.v:
 if v.z>p.z+.225:
  dx=v.x-p.x;dy=v.y-p.y;factor=max(0,(-dx/.06-.7)/.3)*max(0,1-abs(dy)/.04)
  v.x-=.021*factor;v.z+=.008*factor
prev=p+Vector((.06,0,.205))
for k in range(1,33):
 t=k*pi/32;q=p+Vector((.06+.055*sin(t),0,.13+.075*cos(t)));m.tube(prev,q,.009,.009,glassidx,12);prev=q
m.done('Patio Pitcher - Clear glass with handle and pouring spout')
m=Mesh();m.lathe(p,[(0,.015),(.060,.015),(.064,.075),(.059,.181),(0,.181)],teaidx,64)
for k in range(7):m.ball(p+Vector((.033*cos(k*2.4),.033*sin(k*2.4),.177+(.008 if k%2 else 0))),(.015,.018,.013),iceidx,10,7)
m.done('Patio Pitcher - Iced tea and floating ice')
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Edible Wedding Garden.blend')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=(-8,-3.3,18.9);r.view_rotation=Vector((-.4,-1,.65)).to_track_quat('Z','Y');r.view_distance=5.3;r.view_perspective='ORTHO';area.tag_redraw()
