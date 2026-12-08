"""One-shot refinement: ground every edible planting and upgrade all grass."""
import bpy, json, math, random
from mathutils import Vector

ROOT='/media/rhy/data/OpenAirShipsBlender'
Z=18.0170498
C=Vector((.923723,.925320,Z))
random.seed(20260915)
assert not bpy.data.objects.get('Meadow - Organic tree and vine planting beds')

bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Grass Refinement.blend')
col=bpy.data.collections['09 - Meadow Garden and Water Feature']
grass=bpy.data.materials['Meadow - Layered fine lawn']
blademat=bpy.data.materials['Meadow - Fresh grass blades']


def input_if(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value=value


# Build a true multi-scale lawn shader. Object coordinates keep the texture scale
# consistent across the large meadow and every smaller planting bed.
nt=grass.node_tree
nt.nodes.clear()
out=nt.nodes.new('ShaderNodeOutputMaterial')
bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
tex=nt.nodes.new('ShaderNodeTexCoord')
macro=nt.nodes.new('ShaderNodeTexNoise')
macro.noise_dimensions='3D'
macro.inputs['Scale'].default_value=1.7
macro.inputs['Detail'].default_value=6.0
macro.inputs['Roughness'].default_value=.72
macro.inputs['Distortion'].default_value=.16
macro_ramp=nt.nodes.new('ShaderNodeValToRGB')
macro_ramp.color_ramp.elements[0].position=.18
macro_ramp.color_ramp.elements[0].color=(.012,.055,.004,1)
macro_ramp.color_ramp.elements[1].position=.82
macro_ramp.color_ramp.elements[1].color=(.19,.42,.028,1)
fine=nt.nodes.new('ShaderNodeTexNoise')
fine.noise_dimensions='3D'
fine.inputs['Scale'].default_value=37.0
fine.inputs['Detail'].default_value=3.6
fine.inputs['Roughness'].default_value=.76
fine_ramp=nt.nodes.new('ShaderNodeValToRGB')
fine_ramp.color_ramp.elements[0].color=(.32,.50,.12,1)
fine_ramp.color_ramp.elements[1].color=(.82,1.0,.47,1)
mix=nt.nodes.new('ShaderNodeMixRGB')
mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.32
micro=nt.nodes.new('ShaderNodeTexNoise')
micro.noise_dimensions='3D'
micro.inputs['Scale'].default_value=115.0
micro.inputs['Detail'].default_value=2.5
micro.inputs['Roughness'].default_value=.82
wave=nt.nodes.new('ShaderNodeTexWave')
wave.wave_type='BANDS';wave.bands_direction='X'
wave.inputs['Scale'].default_value=68.0
wave.inputs['Distortion'].default_value=7.5
wave.inputs['Detail'].default_value=5.0
bumpmix=nt.nodes.new('ShaderNodeMixRGB')
bumpmix.blend_type='MULTIPLY';bumpmix.inputs[0].default_value=.55
bump=nt.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.34
bump.inputs['Distance'].default_value=.018
input_if(bs,'Roughness',.88)
input_if(bs,'Sheen Weight',.10)
nt.links.new(tex.outputs['Object'],macro.inputs['Vector'])
nt.links.new(tex.outputs['Object'],fine.inputs['Vector'])
nt.links.new(tex.outputs['Object'],micro.inputs['Vector'])
nt.links.new(tex.outputs['Object'],wave.inputs['Vector'])
nt.links.new(macro.outputs['Fac'],macro_ramp.inputs['Fac'])
nt.links.new(fine.outputs['Fac'],fine_ramp.inputs['Fac'])
nt.links.new(macro_ramp.outputs['Color'],mix.inputs[1])
nt.links.new(fine_ramp.outputs['Color'],mix.inputs[2])
nt.links.new(mix.outputs['Color'],bs.inputs['Base Color'])
nt.links.new(micro.outputs['Fac'],bumpmix.inputs[1])
nt.links.new(wave.outputs['Color'],bumpmix.inputs[2])
nt.links.new(bumpmix.outputs['Color'],bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])

# Give the dimensional blades a related, but slightly fresher, fine-scale color.
bn=blademat.node_tree
bn.nodes.clear()
bout=bn.nodes.new('ShaderNodeOutputMaterial')
bbs=bn.nodes.new('ShaderNodeBsdfPrincipled')
btex=bn.nodes.new('ShaderNodeTexCoord')
bnoise=bn.nodes.new('ShaderNodeTexNoise')
bnoise.inputs['Scale'].default_value=14.0
bnoise.inputs['Detail'].default_value=3.0
bramp=bn.nodes.new('ShaderNodeValToRGB')
bramp.color_ramp.elements[0].color=(.018,.105,.006,1)
bramp.color_ramp.elements[1].color=(.20,.50,.035,1)
input_if(bbs,'Roughness',.82)
input_if(bbs,'Sheen Weight',.12)
bn.links.new(btex.outputs['Object'],bnoise.inputs['Vector'])
bn.links.new(bnoise.outputs['Fac'],bramp.inputs['Fac'])
bn.links.new(bramp.outputs['Color'],bbs.inputs['Base Color'])
bn.links.new(bbs.outputs['BSDF'],bout.inputs['Surface'])


manifest=json.load(open(ROOT+'/recovery_review/wedding_garden_manifest.json'))
bases=[]
for item in manifest['trees']:
    p=Vector(item['position'])
    radius=.66 if item['kind']=='Date palm' else .54
    bases.append((Vector((p.x,p.y)),radius,item['kind']))

# Grape vines and strawberries were planted beside the pergola in the source scene.
origin=C+Vector((0,11.75,0))
for x in (-3.5,0,3.5):
    for y in (-1.6,1.6):
        p=origin+Vector((x,y,0));bases.append((Vector((p.x,p.y)),.38,'Grape vine'))
for x in (-4.25,4.25):
    for y in (-1.3,1.3):
        p=origin+Vector((x,y,0));bases.append((Vector((p.x,p.y)),.48,'Strawberries'))


# Individual, subtly irregular grass wells integrate trees that coincide with a
# bend in the tile path. They are deliberately low and mountable at walking edges.
verts=[];faces=[]
for idx,(p,radius,kind) in enumerate(bases):
    sides=28
    start=len(verts)
    center_h=.105 if kind=='Date palm' else .085
    verts.append((p.x,p.y,Z+center_h))
    phase=random.random()*math.tau
    for j in range(sides):
        a=math.tau*j/sides
        rr=radius*(1+.055*math.sin(3*a+phase)+.035*math.sin(7*a-phase))
        verts.append((p.x+rr*math.cos(a),p.y+rr*math.sin(a),Z+.028))
    for j in range(sides):
        faces.append((start,start+j+1,start+(j+1)%sides+1))
me=bpy.data.meshes.new('Organic grass planting beds mesh')
me.from_pydata(verts,[],faces);me.materials.append(grass);me.update()
beds=bpy.data.objects.new('Meadow - Organic tree and vine planting beds',me)
col.objects.link(beds)
bev=beds.modifiers.new('Soft living bed edges','BEVEL');bev.width=.026;bev.segments=3
solid=beds.modifiers.new('Planting soil depth','SOLIDIFY');solid.thickness=.032;solid.offset=-1


# Rebuild the sparse single triangles as denser crossed blades with restrained height.
old=bpy.data.objects.get('Meadow - Fine grass blade clusters')
if old:bpy.data.objects.remove(old,do_unlink=True)

def polar(angle_deg,radius):
    a=math.radians(angle_deg);return Vector((C.x+radius*math.cos(a),C.y+radius*math.sin(a)))
route=[polar(-62,9.20),polar(-84,10.25),polar(-116,10.95),polar(-151,10.20),
       polar(-179,11.05),polar(151,10.75),polar(121,11.05),polar(93,10.65),
       polar(63,11.50),polar(34,10.95),polar(4,11.35),polar(-27,11.05),
       polar(-49,9.90),polar(-62,9.20)]
def segdist(p,a,b):
    ab=b-a;t=max(0,min(1,(p-a).dot(ab)/max(ab.length_squared,1e-8)))
    return (p-(a+ab*t)).length
def routedist(p):return min(segdist(p,route[i],route[i+1]) for i in range(len(route)-1))
patio=Vector((-8.05,-3.00))
pond=Vector((C.x+10.50,C.y+4.40))
pang=math.atan2(4.40,10.50)+math.pi/2;pca,psa=math.cos(pang),math.sin(pang)
def open_ground(p,r,a):
    if routedist(p)<.82 or (p-patio).length<2.18:return True
    rel=p-Vector((C.x,C.y))
    if abs(rel.x)<4.25 and 9.75<rel.y<13.75:return True
    if -81.5<a<-46 and r<9.85:return True
    d=p-pond;q=Vector((d.x*pca+d.y*psa,-d.x*psa+d.y*pca))
    return (q.x/2.05)**2+(q.y/1.23)**2<1

bv=[];bf=[]
def blade_at(p,zbase):
    h=random.uniform(.045,.105);half=random.uniform(.007,.014)
    theta=random.random()*math.pi
    for angle in (theta,theta+math.pi/2):
        side=Vector((math.cos(angle)*half,math.sin(angle)*half))
        lean=Vector((random.uniform(-.018,.018),random.uniform(-.018,.018)))
        i=len(bv)
        bv.extend([(p.x-side.x,p.y-side.y,zbase),(p.x+side.x,p.y+side.y,zbase),
                   (p.x+lean.x,p.y+lean.y,zbase+h)])
        bf.append((i,i+1,i+2))

r0,r1=8.48,14.80
for _ in range(11200):
    a=random.uniform(-math.pi,math.pi);r=math.sqrt(random.uniform(r0*r0,r1*r1))
    p=Vector((C.x+r*math.cos(a),C.y+r*math.sin(a)))
    if not open_ground(p,r,math.degrees(a)):
        d=routedist(p);z=Z+.052+.085*max(0,min(1,(d-.82)/1.25))
        blade_at(p,z)
# Every isolated planting bed gets its own dense collar of short grass.
for p,radius,kind in bases:
    for _ in range(22):
        a=random.random()*math.tau;r=radius*math.sqrt(random.random())*.92
        q=p+Vector((r*math.cos(a),r*math.sin(a)))
        z=Z+.04+(.055 if kind=='Date palm' else .04)*(1-r/radius)
        blade_at(q,z)
bme=bpy.data.meshes.new('Dense crossed grass blades mesh')
bme.from_pydata(bv,[],bf);bme.materials.append(blademat);bme.update()
bob=bpy.data.objects.new('Meadow - Dense fine grass blade clusters',bme);col.objects.link(bob)

report={'planting_beds':len(bases),'tree_and_palm_beds':len(manifest['trees']),
        'grape_beds':6,'strawberry_beds':4,'blade_cards':len(bf),
        'grass_shader':'two-scale color noise plus blade-scale directional micro-bump',
        'output':ROOT+'/AirShip - Meadow Wedding Garden.blend',
        'checkpoint':ROOT+'/AirShip - Before Grass Refinement.blend'}
with open(ROOT+'/recovery_review/grass_refinement_report.json','w') as f:json.dump(report,f,indent=2)
bpy.context.scene['grass_refinement_v1']=True
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Meadow Wedding Garden.blend')

# Frame a representative tile bend where several planted trees meet the meadow.
focus=Vector((-6.3,-6.1,Z+.5))
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   rv=area.spaces.active.region_3d
   rv.view_location=focus
   rv.view_rotation=Vector((-.9,-1.0,.85)).to_track_quat('Z','Y')
   rv.view_distance=11.5;rv.view_perspective='PERSP'
   area.spaces.active.shading.type='MATERIAL';area.tag_redraw()
print('GRASS_REFINEMENT_COMPLETE',json.dumps(report))
