import bpy, json, math, os
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CENTER = Vector((0.923723, 0.925320))
aya = bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']
chair = bpy.data.objects['Patio - Second White Plastic Chair']
hull = bpy.data.objects['Airship - Complete Exterior']

# This is a one-shot scene edit; the marker prevents a file-watcher replay.
if not chair.get('moved_to_opposite_side_of_aya'):
    original_file = bpy.data.filepath
    checkpoint = ROOT + '/AirShip - Before Empty Chair Opposite Aya.blend'
    bpy.ops.wm.save_as_mainfile(filepath=checkpoint, copy=True)

    a = Vector((aya.matrix_world.translation.x, aya.matrix_world.translation.y))
    p = Vector((chair.matrix_world.translation.x, chair.matrix_world.translation.y))
    radial = (a - CENTER).normalized()
    tangent = Vector((-radial.y, radial.x))
    delta = p - a
    radial_offset = delta.dot(radial)
    tangent_offset = delta.dot(tangent)

    # Preserve the chair's wall clearance and mirror only its side around Aya.
    target_xy = a + radial * radial_offset - tangent * tangent_offset
    before = list(chair.matrix_world.translation)
    chair.location.x += target_xy.x - p.x
    chair.location.y += target_xy.y - p.y
    chair['moved_to_opposite_side_of_aya'] = True
    chair['placement_note'] = 'Opposite side of Aya; original radial wall clearance preserved'

    hull.hide_viewport = False
    hull.hide_render = False
    hull.hide_set(False)
    bpy.context.view_layer.update()

    after_p = Vector((chair.matrix_world.translation.x, chair.matrix_world.translation.y))
    after_delta = after_p - a
    report = {
        'saved_file': original_file,
        'checkpoint': checkpoint,
        'chair_before': before,
        'chair_after': list(chair.matrix_world.translation),
        'aya': list(aya.matrix_world.translation),
        'tangential_offset_before_m': tangent_offset,
        'tangential_offset_after_m': after_delta.dot(tangent),
        'radial_offset_before_m': radial_offset,
        'radial_offset_after_m': after_delta.dot(radial),
        'distance_from_aya_m': after_delta.length,
        'hull_visible_in_viewport': not hull.hide_get() and not hull.hide_viewport,
        'hull_visible_in_render': not hull.hide_render,
    }
    with open(ROOT + '/recovery_review/empty_chair_move_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=original_file)

# Always restore the ship if the watcher evaluates this again.
hull.hide_viewport = False
hull.hide_render = False
hull.hide_set(False)
bpy.context.view_layer.update()
