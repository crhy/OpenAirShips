import bpy
import os
from mathutils import Vector


OUTPUT_DIR = "/media/rhy/data/OpenAirShipsBlender/recovery_review/glazing"
os.makedirs(OUTPUT_DIR, exist_ok=True)

hull = bpy.data.objects["Airship - Complete Exterior"]
glazing = bpy.data.collections["03 - Aerodynamic Glazing"]
visible = {hull, *glazing.all_objects}
for obj in bpy.context.scene.objects:
    obj.hide_render = obj not in visible

hull.color = (0.36, 0.42, 0.48, 1.0)
for obj in glazing.all_objects:
    obj.color = (0.015, 0.28, 0.48, 1.0)


def render(name, center, direction, ortho_scale):
    camera_data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = ortho_scale
    direction = Vector(direction).normalized()
    center = Vector(center)
    camera.location = center + direction * 150.0
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.curvature_ridge_factor = 2.0
    scene.display.shading.curvature_valley_factor = 2.0
    scene.display.shading.color_type = "OBJECT"
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = os.path.join(OUTPUT_DIR, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)


render("side_window_bands", (0.925, 0.901, -10.5), (1, 0, 0), 48)
render("oblique_window_bands", (0.925, 0.901, -10.5), (1, -1, 0.16), 52)
render("lower_oblique", (0.925, 0.901, -11.5), (-1, -0.65, -0.10), 54)
print("GLAZING_VIEWS", OUTPUT_DIR)
