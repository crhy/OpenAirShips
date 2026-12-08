import bpy,json,collections
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Before Stair Textures.blend')
wood=bpy.data.materials.new('Stair Treads - Polished Warm Oak');wood.use_nodes=True
wood.diffuse_color=(.32,.145,.048,1)
n=wood.node_tree.nodes;l=wood.node_tree.links;b=n.get('Principled BSDF')
b.inputs['Roughness'].default_value=.25
b.inputs['Coat Weight'].default_value=.28;b.inputs['Coat Roughness'].default_value=.20
uv=n.new('ShaderNodeUVMap');uv.uv_map='Stair Wood Grain';uv.location=(-800,0)
mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(2.5,100,1);mapping.location=(-620,0)
l.new(uv.outputs['UV'],mapping.inputs[0])
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=3;noise.inputs['Roughness'].default_value=.65;noise.location=(-440,0)
l.new(mapping.outputs['Vector'],noise.inputs['Vector'])
ramp=n.new('ShaderNodeValToRGB');ramp.location=(-200,80)
ramp.color_ramp.elements[0].position=.20;ramp.color_ramp.elements[0].color=(.12,.045,.012,1)
ramp.color_ramp.elements[1].position=.80;ramp.color_ramp.elements[1].color=(.48,.255,.095,1)
l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],b.inputs['Base Color'])
bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00012;bump.location=(0,-160)
l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],b.inputs['Normal'])
steel=bpy.data.materials.new('Banisters - Satin Polished Stainless Steel');steel.use_nodes=True
steel.diffuse_color=(.62,.65,.68,1)
s=steel.node_tree.nodes.get('Principled BSDF');s.inputs['Base Color'].default_value=(.62,.65,.68,1);s.inputs['Metallic'].default_value=1;s.inputs['Roughness'].default_value=.30
report=[]
for o in bpy.context.scene.objects:
    if not o.name.startswith('Central Staircase'):continue
    mesh=o.data;before=(len(mesh.vertices),len(mesh.polygons))
    parent=list(range(len(mesh.vertices)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for e in mesh.edges:
        a,c=map(root,e.vertices);parent[a]=c
    groups=collections.defaultdict(list)
    for p in mesh.polygons:groups[root(p.vertices[0])].append(p)
    treads=[ps for ps in groups.values() if len(ps)==6 and all(p.material_index==1 for p in ps)]
    assert len(treads)==(191 if 'Main Spiral' in o.name else 24)
    mesh.materials.clear();mesh.materials.append(steel);mesh.materials.append(wood)
    for p in mesh.polygons:p.material_index=0
    layer=mesh.uv_layers.get('Stair Wood Grain') or mesh.uv_layers.new(name='Stair Wood Grain')
    for index,ps in enumerate(treads):
        top=max(ps,key=lambda p:p.center.z)
        coords=[o.matrix_world@mesh.vertices[v].co for v in top.vertices]
        edges=[coords[(i+1)%len(coords)]-v for i,v in enumerate(coords)]
        axis=max(edges,key=lambda e:e.x*e.x+e.y*e.y);axis.z=0;axis.normalize()
        cross=Vector((-axis.y,axis.x,0));origin=coords[0]
        for p in ps:
            p.material_index=1
            for li in p.loop_indices:
                pt=o.matrix_world@mesh.vertices[mesh.loops[li].vertex_index].co-origin
                layer.data[li].uv=(pt.dot(axis)+index*2.37,pt.dot(cross)+pt.z+index*.731)
    assert before==(len(mesh.vertices),len(mesh.polygons))
    report.append({'object':o.name,'wooden_treads':len(treads),'wood_faces':sum(p.material_index==1 for p in mesh.polygons),'steel_faces':sum(p.material_index==0 for p in mesh.polygons)})
with open(ROOT+'/recovery_review/stair_texture_report.json','w') as f:json.dump(report,f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Wood and Stainless Stairs.blend')
