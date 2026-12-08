import bpy, json
from mathutils import Vector

ROOT = '/media/rhy/data/OpenAirShipsBlender'
CENTER = Vector((0.923723, 0.925320))
aya = bpy.data.objects['Scale Reference - Aya (Seated, Sun Deck)']
empty = bpy.data.objects['Patio - Second White Plastic Chair']
occupied = bpy.data.objects['Sun Deck - White Plastic Patio Chair']
hull = bpy.data.objects['Airship - Complete Exterior']
a = Vector(aya.matrix_world.translation.xy)
radial = (a - CENTER).normalized()
tangent = Vector((-radial.y, radial.x))

def offsets(obj):
    d = Vector(obj.matrix_world.translation.xy) - a
    return {'radial_m': d.dot(radial), 'tangential_m': d.dot(tangent), 'distance_m': d.length}

result = {
    'file': bpy.data.filepath,
    'hull_exists': hull is not None,
    'hull_visible_in_viewport': not hull.hide_get() and not hull.hide_viewport,
    'hull_visible_in_render': not hull.hide_render,
    'empty_chair': offsets(empty),
    'occupied_chair': offsets(occupied),
    'chairs_on_opposite_sides_of_aya': offsets(empty)['tangential_m'] * offsets(occupied)['tangential_m'] < 0,
    'empty_chair_move_marker': bool(empty.get('moved_to_opposite_side_of_aya')),
}
with open(ROOT + '/recovery_review/chair_and_ship_validation.json', 'w') as f:
    json.dump(result, f, indent=2)
