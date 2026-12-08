import bpy,json
ROOT='/media/rhy/data/OpenAirShipsBlender'
o=bpy.data.objects['Airship - Complete Exterior'];mesh=o.data
assert len(mesh.materials)==1
neutral=bpy.data.materials.new('Exterior - Original Neutral Finish')
neutral.diffuse_color=(.8,.8,.8,1)
neutral.use_nodes=True
neutral.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.8,.8,.8,1)
mesh.materials.append(neutral)
verts=[o.matrix_world@v.co for v in mesh.vertices]
count=0
for p in mesh.polygons:
    is_deck=all(abs(verts[i].z-18.01705)<.00015 for i in p.vertices)
    p.material_index=0 if is_deck else 1
    count+=is_deck
assert count==789
mesh.update()
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/AirShip - Sun Deck Tile.blend')
with open(ROOT+'/recovery_review/tile_scope_verified.json','w') as f:
    json.dump({'tile_faces':count,'neutral_faces':len(mesh.polygons)-count,'packed':all(bpy.data.images[n].packed_file is not None for n in ['stone_tiles_diff_2k.jpg','stone_tiles_rough_2k.jpg','stone_tiles_nor_gl_2k.jpg'])},f)
