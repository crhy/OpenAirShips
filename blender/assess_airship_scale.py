import bpy
from collections import defaultdict
from mathutils import Vector


def dimensions(name):
    obj = bpy.data.objects[name]
    return tuple(round(value, 3) for value in obj.dimensions)


print("SCALE units", bpy.context.scene.unit_settings.system, bpy.context.scene.unit_settings.scale_length)
for name in (
    "Airship - Complete Exterior",
    "Central Staircase - Main Spiral",
    "Central Staircase - Curved Segment A",
    "Central Staircase - Curved Segment B",
    "Deck Chair 01",
    "Gothic Bed",
    "Sofa",
    "Character - Mei (Statue)",
    "Character - Sophia (Bedroom)",
    "Character - Sophia (Sun Deck)",
    "Character - Aya (Sun Deck)",
    "Character - Aya (Bedroom)",
    "Character - Nathan (On Bed)",
):
    print("SCALE dimensions", name, dimensions(name))


def tread_levels(name):
    obj = bpy.data.objects[name]
    normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
    levels = defaultdict(float)
    for polygon in obj.data.polygons:
        normal = (normal_matrix @ polygon.normal).normalized()
        if normal.z > 0.98:
            z = (obj.matrix_world @ polygon.center).z
            levels[round(z, 3)] += polygon.area
    useful = sorted(z for z, area in levels.items() if area > 0.025)
    gaps = [round(b - a, 3) for a, b in zip(useful, useful[1:]) if 0.08 <= b - a <= 0.4]
    print("SCALE tread_levels", name, len(useful), useful[:5], useful[-5:])
    if gaps:
        print("SCALE likely_risers", name, len(gaps), round(sum(gaps) / len(gaps), 3), min(gaps), max(gaps))


for name in (
    "Central Staircase - Main Spiral",
    "Central Staircase - Curved Segment A",
    "Central Staircase - Curved Segment B",
):
    tread_levels(name)
