import bpy,json
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
chair=bpy.data.objects['Deck Chair.002']
assert not chair.users_collection
chair.name='Sun Deck - White Plastic Patio Chair'
bpy.data.collections['04 - Scale Reference'].objects.link(chair)
chair.hide_viewport=False;chair.hide_render=False;chair.hide_set(False)
chair.data=chair.data.copy()
chair.data.name='Restored Patio Chair Mesh'
mat=bpy.data.materials.new('Patio Chair - White Molded Plastic');mat.use_nodes=True
mat.diffuse_color=(.88,.88,.865,1)
nodes=mat.node_tree.nodes;links=mat.node_tree.links
bs=nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.88,.88,.865,1)
bs.inputs['Metallic'].default_value=0
bs.inputs['Roughness'].default_value=.32
bs.inputs['IOR'].default_value=1.46
coord=nodes.new('ShaderNodeTexCoord');coord.location=(-650,-160)
noise=nodes.new('ShaderNodeTexNoise');noise.location=(-450,-160)
noise.inputs['Scale'].default_value=700
noise.inputs['Detail'].default_value=2
bump=nodes.new('ShaderNodeBump');bump.location=(-170,-160)
bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00015
links.new(coord.outputs['Object'],noise.inputs['Vector'])
links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
chair.data.materials.clear();chair.data.materials.append(mat)
for p in chair.data.polygons:p.material_index=0
chair['restored_from']='air ship 30-11-24.blend : Deck Chair.002'
chair['finish']='White molded outdoor plastic, procedural micrograin'
# Remove only temporary, unlinked candidates imported by this recovery pass.
for name in ['Deck Chair','Deck Chair.001','Deck Aya']:
    o=bpy.data.objects.get(name)
    assert o is not None and not o.users_collection
    bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            r=a.spaces.active.region_3d
            r.view_location=(-9.20,-3.53,18.60)
            r.view_rotation=Vector((1,-1.8,.95)).to_track_quat('Z','Y')
            r.view_distance=3.5;r.view_perspective='ORTHO'
            a.spaces.active.shading.type='MATERIAL'
            a.spaces.active.clip_start=.01
pts=[chair.matrix_world@Vector(c) for c in chair.bound_box]
with open(ROOT+'/recovery_review/restored_chair.json','w') as f:
    json.dump({'name':chair.name,'dimensions':list(chair.dimensions),'bounds':[[min(v[i] for v in pts),max(v[i] for v in pts)] for i in range(3)],'material':mat.name},f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Sun Deck Patio Chair.blend')
