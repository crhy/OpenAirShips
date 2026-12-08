"""A subtle, reversible color adjustment for Aya only."""
import bpy
import json
from pathlib import Path

root = Path('/media/rhy/data/OpenAirShipsBlender')
mat = bpy.data.materials['091_W_Aya_2K_01']
nodes = mat.node_tree.nodes
links = mat.node_tree.links
tex = next(n for n in nodes if n.type == 'TEX_IMAGE')
shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
assert tex.image and tex.image.packed_file
sat = nodes.get('Aya - Subtle Saturation') or nodes.new('ShaderNodeHueSaturation')
sat.name = 'Aya - Subtle Saturation'
sat.label = 'Gentle saturation +10%'
sat.inputs['Saturation'].default_value = 1.10
sat.inputs['Value'].default_value = 1.0
sat.inputs['Fac'].default_value = 1.0
sat.location = (tex.location.x + 240, tex.location.y)
contrast = nodes.get('Aya - Subtle Contrast') or nodes.new('ShaderNodeBrightContrast')
contrast.name = 'Aya - Subtle Contrast'
contrast.label = 'Gentle contrast +0.08'
contrast.inputs['Bright'].default_value = 0.0
contrast.inputs['Contrast'].default_value = 0.08
contrast.location = (sat.location.x + 220, sat.location.y)
links.new(tex.outputs['Color'], sat.inputs['Color'])
links.new(sat.outputs['Color'], contrast.inputs['Color'])
links.new(contrast.outputs['Color'], shader.inputs['Base Color'])
mat.update_tag()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.tag_redraw()
target = root / 'AirShip - Aya Color Enhanced.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(target))
(root / 'recovery_review/aya_color_enhancement.json').write_text(json.dumps({
    'material': mat.name, 'saturation': 1.10, 'contrast': 0.08,
    'original_image_unchanged': True, 'image_packed': bool(tex.image.packed_file),
    'saved': str(target)
}, indent=2))
