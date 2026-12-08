import bpy, json, math
from mathutils import Vector
ROOT='/media/rhy/data/OpenAirShipsBlender'
o=bpy.data.objects['Airship - Complete Exterior']
mesh=o.data
assert not o.get('sundeck_tile_applied'), 'Tile already applied'
verts=[o.matrix_world@v.co for v in mesh.vertices]
faces=[p for p in mesh.polygons if all(abs(verts[i].z-18.01705)<.00015 for i in p.vertices)]
area=sum(p.area*6.25 for p in faces)
assert 479<area<481, area
# Separate UV channel leaves all existing material mapping intact.
uv=mesh.uv_layers.new(name='Sun Deck Tile UV')
for p in faces:
    for li in p.loop_indices:
        v=verts[mesh.loops[li].vertex_index]
        uv.data[li].uv=((v.x-.923723)/3.2,(v.y-.925320)/3.2)
mat=bpy.data.materials.new('Sun Deck - Matte Natural Stone Tile')
mat.use_nodes=True
mat.diffuse_color=(.19,.21,.18,1)
nodes=mat.node_tree.nodes; links=mat.node_tree.links
nodes.clear()
out=nodes.new('ShaderNodeOutputMaterial'); out.location=(720,80)
bs=nodes.new('ShaderNodeBsdfPrincipled');bs.location=(420,80)
bs.inputs['Roughness'].default_value=.8
links.new(bs.outputs['BSDF'],out.inputs['Surface'])
coord=nodes.new('ShaderNodeUVMap');coord.uv_map=uv.name;coord.location=(-750,0)
images=[]
for kind,y in [('diff',320),('rough',40),('nor_gl',-250)]:
    img=bpy.data.images.load(ROOT+'/textures/stone_tiles/stone_tiles_'+kind+'_2k.jpg',check_existing=True)
    img.colorspace_settings.name='sRGB' if kind=='diff' else 'Non-Color'
    img.pack();images.append(img.name)
    tex=nodes.new('ShaderNodeTexImage');tex.image=img;tex.location=(-500,y)
    links.new(coord.outputs['UV'],tex.inputs['Vector'])
    if kind=='diff':links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    elif kind=='rough':
        r=nodes.new('ShaderNodeMapRange');r.location=(-100,40)
        r.inputs['To Min'].default_value=.65;r.inputs['To Max'].default_value=.95
        links.new(tex.outputs['Color'],r.inputs['Value']);links.new(r.outputs['Result'],bs.inputs['Roughness'])
    else:
        n=nodes.new('ShaderNodeNormalMap');n.uv_map=uv.name;n.location=(-100,-230)
        n.inputs['Strength'].default_value=.45
        links.new(tex.outputs['Color'],n.inputs['Color']);links.new(n.outputs['Normal'],bs.inputs['Normal'])
if not mesh.materials:
    neutral=bpy.data.materials.new('Exterior - Original Neutral Finish')
    neutral.diffuse_color=(.8,.8,.8,1)
    neutral.use_nodes=True
    neutral.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.8,.8,.8,1)
    mesh.materials.append(neutral)
slot=len(mesh.materials);mesh.materials.append(mat)
for p in faces:p.material_index=slot
mat['source']='https://polyhaven.com/a/stone_tiles'
mat['license']='CC0';mat['texture_repeat_m']=3.2
o['sundeck_tile_applied']=True
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            s=a.spaces.active;s.shading.type='MATERIAL'
            s.shading.use_scene_world=False;s.shading.use_scene_lights=False
            s.overlay.show_overlays=False
            r=s.region_3d;r.view_location=(.923723,.92532,18.0)
            r.view_rotation=Vector((.45,-.8,1.2)).to_track_quat('Z','Y')
            r.view_distance=44;r.view_perspective='ORTHO'
mesh.update()
with open(ROOT+'/recovery_review/sundeck_texture_report.json','w') as f:
    json.dump({'faces':len(faces),'area_m2':area,'height_m':18.01705,'repeat_m':3.2,'packed_images':images,'material':mat.name},f,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Sun Deck Tile.blend')
