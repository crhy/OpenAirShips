"""Original molded-plastic side table and iced tea, dimensions in metres."""
import bpy, math, json
from mathutils import Vector, Matrix
ROOT='/media/rhy/data/OpenAirShipsBlender'
assert not bpy.data.objects.get('Patio Table - Round Molded Top'), 'Table already exists'
col=bpy.data.collections.new('06 - Patio Table and Iced Drink')
bpy.context.scene.collection.children.link(col)
plastic=bpy.data.materials['Patio Chair - White Molded Plastic']
chair=bpy.data.objects['Sun Deck - White Plastic Patio Chair']
R=Matrix.Rotation(math.radians(-20),3,'Z')
base=chair.matrix_world.translation+R@Vector((-.64,-.20,0))
base.z=18.01705
def finish(o,name,mat,bevel=0,smooth=True):
 o.name=name
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o)
 o.data.materials.append(mat)
 if bevel:
  m=o.modifiers.new('Soft molded edges','BEVEL');m.width=bevel;m.segments=3
 if smooth:
  for p in o.data.polygons:p.use_smooth=True
  m=o.modifiers.new('Weighted surface normals','WEIGHTED_NORMAL')
 return o
def cylinder(name,pos,radius,depth,mat,bevel=.002):
 bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=depth,location=pos)
 return finish(bpy.context.object,name,mat,bevel)
def cube(name,pos,dims,mat,bevel=.003):
 bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
 o=bpy.context.object;o.scale=dims
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,name,mat,bevel)
def material(name,color,roughness,transmission=0,ior=1.45):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1)
 p.inputs['Roughness'].default_value=roughness;p.inputs['Transmission Weight'].default_value=transmission;p.inputs['IOR'].default_value=ior
 return m
# 52 cm diameter, 48 cm high; rolled edge, underslung apron and four splayed legs.
top=cylinder('Patio Table - Round Molded Top',base+Vector((0,0,.465)),.26,.03,plastic,.008)
top['design']='Original custom white molded-plastic outdoor side table; no external asset'
top['diameter_m']=.52;top['height_m']=.48
cylinder('Patio Table - Underside Apron',base+Vector((0,0,.433)),.235,.045,plastic,.006)
for i in range(4):
 a=math.radians(45+90*i-20)
 lower=base+Vector((.21*math.cos(a),.21*math.sin(a),.018))
 upper=base+Vector((.166*math.cos(a),.166*math.sin(a),.437))
 o=cube('Patio Table - Splayed Leg %02d'%(i+1),(lower+upper)/2,(.041,.041,(upper-lower).length+.036),plastic,.007)
 o.rotation_mode='QUATERNION';o.rotation_quaternion=(upper-lower).to_track_quat('Z','Y')
# Coaster and a properly hollow tumbler with a solid base and a rounded lip.
coaster=material('Drink - Warm Cork Coaster',(.22,.105,.035),.8)
glass=material('Drink - Clear Tumbler Glass',(.98,.99,1),.055,1,1.46)
tea=material('Drink - Amber Iced Tea',(.48,.17,.027),.14,.72,1.333)
ice=material('Drink - Frosted Clear Ice',(.85,.95,1),.15,.82,1.31)
straw=material('Drink - Cream Paper Straw',(.88,.80,.60),.5)
drink=base+Vector((.035,-.025,.48))
cylinder('Drink - Cork Coaster',drink+Vector((0,0,.003)),.056,.006,coaster,.001)
g=drink+Vector((0,0,.006))
profile=[(0,0),(.031,0),(.034,.006),(.042,.142),(.0417,.145),(.0392,.145),(.039,.141),(.031,.009),(0,.009)]
verts=[];faces=[];n=96
for r,z in profile:
 for i in range(n):
  a=2*math.pi*i/n;verts.append(tuple(g+Vector((r*math.cos(a),r*math.sin(a),z))))
for j in range(len(profile)-1):
 for i in range(n):
  k=(i+1)%n;faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
mesh=bpy.data.meshes.new('Hollow Tumbler Profile');mesh.from_pydata(verts,[],faces);mesh.update()
o=bpy.data.objects.new('Drink - Hollow Glass Tumbler',mesh);col.objects.link(o);o.data.materials.append(glass)
for p in mesh.polygons:p.use_smooth=True
bpy.ops.mesh.primitive_cone_add(vertices=96,radius1=.0305,radius2=.0375,depth=.101,location=g+Vector((0,0,.061)))
finish(bpy.context.object,'Drink - Iced Tea',tea,.001)
for i,(x,y,z) in enumerate([(-.015,-.009,.114),(.014,-.01,.118),(0,.016,.119),(-.004,-.002,.092)]):
 o=cube('Drink - Ice Cube %02d'%(i+1),g+Vector((x,y,z)),(.023,.022,.022),ice,.004)
 o.rotation_euler=(.12*i,.18*i,.53*i)
start=g+Vector((.02,.012,.015));end=g+Vector((.037,.022,.198))
o=cylinder('Drink - Paper Straw',(start+end)/2,.0028,(end-start).length,straw,.0004)
o.rotation_mode='QUATERNION';o.rotation_quaternion=(end-start).to_track_quat('Z','Y')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.update()
# Conservative bounding-box wall and floor clearances, audited for both seats.
checks={}
for o in [chair,bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)'],top]:
 pts=[o.matrix_world@Vector(v) for v in o.bound_box]
 checks[o.name]={'min_radius':min(math.hypot(v.x-.923723,v.y-.92532) for v in pts),'min_z':min(v.z for v in pts)}
assert all(v['min_radius']>8.4 for v in checks.values()),checks
with open(ROOT+'/recovery_review/patio_table_report.json','w') as f:json.dump({'table_center':list(base),'table_height':.48,'table_diameter':.52,'objects':[o.name for o in col.objects],'clearances':checks},f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Sun Deck Patio Setting.blend')
