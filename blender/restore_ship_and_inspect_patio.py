import bpy, json, math
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
hull = bpy.data.objects.get('Airship - Complete Exterior')
if hull:
    hull.hide_viewport = False
    hull.hide_render = False
    hull.hide_set(False)

names = [
    'Airship - Complete Exterior',
    'Scale Reference - Aya (Seated, Sun Deck)',
    'Sun Deck - White Plastic Patio Chair',
    'Patio - Second White Plastic Chair',
]
report = {}
for name in names:
    obj = bpy.data.objects.get(name)
    if obj:
        report[name] = {
            'location': list(obj.matrix_world.translation),
            'rotation_z_deg': math.degrees(obj.matrix_world.to_euler('XYZ').z),
            'hide_viewport': obj.hide_viewport,
            'hide_render': obj.hide_render,
            'hidden': obj.hide_get(),
            'matrix': [list(row) for row in obj.matrix_world],
        }
bpy.context.view_layer.update()
with open(ROOT + '/recovery_review/patio_current_state.json', 'w') as f:
    json.dump(report, f, indent=2)

# Restore a recognizable whole-craft view immediately.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            r = area.spaces.active.region_3d
            r.view_location = (0.9, 0.9, 10.0)
            r.view_rotation = Vector((1.0, -1.45, 0.75)).to_track_quat('Z', 'Y')
            r.view_distance = 47.0
            r.view_perspective = 'PERSP'
            area.tag_redraw()
