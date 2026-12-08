"""Restore Aya's original color map, preserving geometry and placement."""
import bpy
import json
from pathlib import Path
from mathutils import Vector
root = Path('/media/rhy/data/OpenAirShipsBlender')
obj = bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']
mat = bpy.data.materials['091_W_Aya_2K_01']
node = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
img = node.image
assert img and obj.data.uv_layers.get('UVMap')
before = (len(obj.data.vertices), len(obj.data.polygons), tuple(v for row in obj.matrix_world for v in row))
img.filepath = str(root / 'textures/aya/091_W_Aya_2K_01.jpg')
img.reload()
assert tuple(img.size) == (2048, 2048), tuple(img.size)
img.colorspace_settings.name = 'sRGB'
shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
if not any(l.from_node == node and l.to_socket == shader.inputs['Base Color'] for l in mat.node_tree.links):
    mat.node_tree.links.new(node.outputs['Color'], shader.inputs['Base Color'])
img.filepath = '//textures/aya/091_W_Aya_2K_01.jpg'
img.pack()
assert img.packed_file
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'
            r = area.spaces.active.region_3d
            r.view_location = (-9.20, -3.53, 18.60)
            r.view_rotation = Vector((1, -1.8, .95)).to_track_quat('Z', 'Y')
            r.view_distance = 3.5
            r.view_perspective = 'ORTHO'
            area.tag_redraw()
after = (len(obj.data.vertices), len(obj.data.polygons), tuple(v for row in obj.matrix_world for v in row))
assert before == after
target = root / 'AirShip - Restored Aya Textures.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(target))
report = {'object': obj.name, 'image': img.name, 'size': list(img.size), 'packed': bool(img.packed_file), 'geometry_and_transform_unchanged': before == after, 'saved': str(target)}
(root / 'recovery_review/aya_restoration.json').write_text(json.dumps(report, indent=2))
