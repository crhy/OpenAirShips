import bpy
import math
import os
from mathutils import Vector


BLEND_PATH = "/media/rhy/data/OpenAirShipsBlender/AirShip - Recovered Clean.blend"
OUTPUT_DIR = "/media/rhy/data/OpenAirShipsBlender/recovery_review"


def world_bounds(objects):
    points = []
    for obj in objects:
        if obj.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT"}:
            continue
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    low = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    high = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return low, high


def render_group(filename, names, direction=(1.0, -1.0, 0.65)):
    selected = [bpy.data.objects[name] for name in names if name in bpy.data.objects]
    for obj in bpy.context.scene.objects:
        obj.hide_render = obj not in selected

    low, high = world_bounds(selected)
    center = (low + high) * 0.5
    size = high - low
    span = max(size.x, size.y, size.z)

    camera_data = bpy.data.cameras.new("Scale Review Camera")
    camera = bpy.data.objects.new("Scale Review Camera", camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = span * 1.35
    direction = Vector(direction).normalized()
    camera.location = center + direction * span * 2.5
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(OUTPUT_DIR, filename)
    bpy.ops.render.render(write_still=True)

    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)


os.makedirs(OUTPUT_DIR, exist_ok=True)
render_group(
    "scale_sun_deck.png",
    [
        "Character - Sophia (Sun Deck)",
        "Character - Aya (Sun Deck)",
        "Deck Chair 01",
        "Deck Chair 02",
        "Deck Chair 03",
    ],
    (1.0, -1.0, 0.8),
)
render_group(
    "scale_bedroom.png",
    [
        "Character - Mei (Statue)",
        "Character - Sophia (Bedroom)",
        "Character - Aya (Bedroom)",
        "Character - Nathan (On Bed)",
        "Gothic Bed",
        "Sofa",
        "Coffee Table",
        "Treasure Chest",
    ],
    (1.0, -1.0, 0.7),
)
render_group(
    "scale_character_options.png",
    [
        "Character - Mei (Statue)",
        "Character - Sophia (Bedroom)",
        "Character - Aya (Bedroom)",
        "Character - Nathan (On Bed)",
    ],
    (1.0, -1.0, 0.35),
)
print("SCALE_REVIEW", OUTPUT_DIR)
