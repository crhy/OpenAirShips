import bpy
from mathutils import Vector
from pathlib import Path

OUT = Path("/media/rhy/data/OpenAirShipsBlender/recovery_review")


def world_bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    low = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    high = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    return low, high


def render_group(filename, object_names, view=(1.0, -1.0, 0.7)):
    scene = bpy.context.scene
    objects = [bpy.data.objects[name] for name in object_names]
    for obj in scene.objects:
        obj.hide_render = obj not in objects

    low, high = world_bounds(objects)
    center = (low + high) * 0.5
    extent = high - low
    radius = max(extent.length * 0.55, 1.0)

    cam_data = bpy.data.cameras.new("Recovery Review Camera")
    camera = bpy.data.objects.new("Recovery Review Camera", cam_data)
    scene.collection.objects.link(camera)
    direction = Vector(view).normalized()
    camera.location = center + direction * radius * 3.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(extent.x, extent.y, extent.z) * 1.35
    scene.camera = camera

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.render.filepath = str(OUT / filename)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(cam_data)


render_group("01_complete_airship.png", ["Cylinder"])
render_group("02_center_components.png", ["Cylinder.008", "Cylinder.009", "Cylinder.010"])
render_group("03_remote_arrays.png", ["Circle.006", "Circle.008"])
render_group("04_center_tower.png", ["Cylinder.009"])
render_group("05_center_stair_segment_a.png", ["Cylinder.008"])
render_group("06_center_stair_segment_b.png", ["Cylinder.010"])
